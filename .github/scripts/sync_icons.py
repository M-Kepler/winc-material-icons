"""从官方 VSIX 读取静态映射和 SVG，不安装或运行上游扩展。"""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

UPSTREAM = "material-extensions/vscode-material-icon-theme"
PLUGIN = Path("plugins/material-icons")
VERSION = Path("upstream-version.txt")
VARIANTS = [
    "Dockerfile",
    "Containerfile",
    "Makefile",
    "GNUmakefile",
    "CMakeLists.txt",
    "Jenkinsfile",
    "Vagrantfile",
    "Procfile",
    "Taskfile",
    "Justfile",
    "Pipfile",
    "Gemfile",
    "Rakefile",
    "Fastfile",
    "Appfile",
    "Brewfile",
    "Caddyfile",
    "LICENSE",
    "COPYING",
    "AUTHORS",
    "README",
    "CHANGELOG",
    "CONTRIBUTING",
    "SECURITY",
    "CODE_OF_CONDUCT",
    "TODO",
    "INSTALL",
    "AGENTS",
    "CLAUDE",
    "GEMINI",
    "License",
    "Readme",
    "Changelog",
    "Contributing",
    "Security",
    "Authors",
]


def semver(value):
    """将稳定版号转换为可比较的数字元组。"""
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise ValueError(f"Expected stable version: {value}")
    return tuple(map(int, value.split(".")))


def mappings(theme):
    """合并浅色变体和常用大小写别名，按 Winc 的每组 128 项限制拆分。"""
    extensions = {}
    names = {
        key: icon
        for key, icon in (theme["fileNames"] | theme["light"]["fileNames"]).items()
        if "/" not in key
    }
    for key, icon in (
        theme["fileExtensions"] | theme["light"]["fileExtensions"]
    ).items():
        if key.startswith("."):
            names.setdefault(key, icon)
        else:
            extensions[key.lower()] = icon
    for name, icon in list(names.items()):
        names.setdefault(name.lower(), icon)
        for prefix in VARIANTS:
            if name.lower() == prefix.lower() or name.lower().startswith(
                prefix.lower() + "."
            ):
                names.setdefault(prefix + name[len(prefix) :], icon)
    groups = {}
    for field, table in [("extensions", extensions), ("fileNames", names)]:
        for key, icon in table.items():
            if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", icon):
                raise ValueError(f"Invalid icon ID: {icon!r}")
            groups.setdefault(icon, {}).setdefault(field, []).append(key)
    if len(groups) != len({key.lower() for key in groups}):
        raise ValueError("Case-insensitive icon path collision")
    for icon, group in groups.items():
        for start in range(0, max(map(len, group.values())), 128):
            yield {
                "icon": f"icons/{icon}.svg",
                **{
                    field: keys[start : start + 128]
                    for field, keys in group.items()
                    if start < len(keys)
                },
            }


def icon_bytes(bundle, path):
    """只接受图标目录内的静态 SVG，压缩超出 Winc 限制的路径坐标。"""
    if not re.fullmatch(r"\./\.\./icons/[a-zA-Z0-9_.-]+\.svg", path):
        raise ValueError(f"Unexpected asset path: {path!r}")
    member = bundle.getinfo("extension/icons/" + Path(path).name)
    if member.file_size > 128 * 1024:
        raise ValueError(f"Oversized asset: {path}")
    data = bundle.read(member)
    if len(data) > 16384:
        data = (
            re.sub(
                rb' d="[^"]+"',
                lambda match: re.sub(
                    rb"\.\d{2,}", lambda number: number[0][:2], match[0]
                ),
                data,
            ).strip()
            + b"\n"
        )
    if len(data) > 16384 or b"<!" in data:
        raise ValueError(f"Invalid or oversized SVG: {path}")
    for node in ET.fromstring(data).iter():
        if node.tag.split("}")[-1] not in {
            "svg",
            "path",
            "g",
            "circle",
            "rect",
            "ellipse",
            "line",
            "polygon",
            "polyline",
            "defs",
            "linearGradient",
            "radialGradient",
            "stop",
            "clipPath",
            "mask",
        }:
            raise ValueError(f"Unsupported element in {path}: {node.tag}")
        for key, value in node.attrib.items():
            attr = key.split("}")[-1].lower()
            if (
                attr.startswith("on")
                or (attr in {"href", "src"} and not value.startswith("#"))
                or re.search(r"javascript:|@import|url\((?!#)", value, re.IGNORECASE)
            ):
                raise ValueError(f"Unsafe attribute in {path}: {key}")
    return data


def convert(bundle, version):
    """根据 VSIX 的主题定义返回文件映射和经过检查的 SVG 内容。"""
    package = json.loads(bundle.read("extension/package.json"))
    if (
        package["publisher"],
        package["name"],
        package["version"],
        package["license"],
    ) != ("PKief", "material-icon-theme", version, "MIT"):
        raise ValueError("Upstream package identity or license changed")
    if (
        bundle.read("extension/LICENSE.txt").decode().strip()
        != (PLUGIN / "LICENSE").read_text(encoding="utf8").strip()
    ):
        raise ValueError("Review changed upstream license before updating")
    theme = json.loads(bundle.read("extension/dist/material-icons.json"))
    entries = list(mappings(theme))
    files = {item["icon"] for item in entries}
    assets = {
        path: icon_bytes(bundle, theme["iconDefinitions"][Path(path).stem]["iconPath"])
        for path in files
    }
    return entries, assets


def update(entries, assets, previous, latest):
    """比较当前插件，仅在图标或映射变化时递增补丁版本并更新来源说明。"""
    path = PLUGIN / "plugin.json"
    manifest = json.loads(path.read_bytes())
    current = manifest["contributes"]["fileIcons"]
    old = {
        item.relative_to(PLUGIN).as_posix(): item.read_bytes()
        for item in (PLUGIN / "icons").glob("*.svg")
    }
    counts = (
        len(assets),
        *(
            sum(len(row.get(field, [])) for row in entries)
            for field in ("extensions", "fileNames")
        ),
    )
    print(f"Icons, extensions, filenames: {counts}")
    if current == entries and old == assets:
        print("No file icon changes")
        if previous != latest:
            VERSION.write_text(latest + "\n", encoding="utf8")
        return
    if previous == latest:
        raise ValueError(
            "Current upstream release does not reproduce the published plugin"
        )
    if len(assets) < len(old) * 0.9 or len(entries) < len(current) * 0.9:
        raise ValueError("Unexpected drop in icon coverage")
    major, minor, patch = semver(manifest["version"])
    manifest["version"] = f"{major}.{minor}.{patch + 1}"
    manifest["contributes"]["fileIcons"] = entries
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    for name in old.keys() - assets.keys():
        (PLUGIN / name).unlink()
    for name, data in assets.items():
        if old.get(name) != data:
            (PLUGIN / name).write_bytes(data)
    for doc in [Path("README.md"), PLUGIN / "README.md", PLUGIN / "README.zh-CN.md"]:
        text = re.sub(
            r"(Material Icon Theme |vscode-material-icon-theme/tree/v)\d+\.\d+\.\d+",
            lambda match: match[1] + latest,
            doc.read_text(encoding="utf8"),
        )
        if doc.parent == PLUGIN:
            for count, label in zip(
                counts,
                ("SVG", "extensions", "exact file names")
                if doc.name == "README.md"
                else ("个 SVG", "种扩展名", "个完整文件名"),
                strict=True,
            ):
                text = re.sub(r"[\d,]+ " + label, f"{count:,} {label}", text, count=1)
        doc.write_text(text, encoding="utf8")
    VERSION.write_text(latest + "\n", encoding="utf8")
    print(f"Prepared Winc plugin {manifest['version']}")


def main():
    """下载并核对稳定发行包，手动演练时也重建同版本插件。"""
    parser = argparse.ArgumentParser(
        description="同步 Material Icon Theme 稳定版", allow_abbrev=False
    )
    parser.add_argument("--verify", action="store_true", help="同版本也重建并校验")
    args = parser.parse_args()
    release = json.loads(
        subprocess.check_output(["gh", "api", f"repos/{UPSTREAM}/releases/latest"])
    )
    latest = release["tag_name"].removeprefix("v")
    previous = VERSION.read_text(encoding="utf8").strip()
    print(f"Material Icon Theme: {previous} -> {latest}")
    if release["draft"] or release["prerelease"] or semver(latest) < semver(previous):
        raise ValueError("Refusing a draft, prerelease or downgrade")
    if latest == previous and not args.verify:
        return
    filename = f"material-icon-theme-{latest}.vsix"
    asset = next(item for item in release["assets"] if item["name"] == filename)
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / filename
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                release["tag_name"],
                "-R",
                UPSTREAM,
                "-p",
                filename,
                "-D",
                directory,
            ],
            check=True,
        )
        if (
            "sha256:" + hashlib.sha256(target.read_bytes()).hexdigest()
            != asset["digest"]
        ):
            raise ValueError("VSIX digest mismatch")
        with ZipFile(target) as bundle:
            entries, assets = convert(bundle, latest)
        update(entries, assets, previous, latest)


if __name__ == "__main__":
    main()
