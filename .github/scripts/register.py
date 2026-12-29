"""核对 Winc 官方注册记录，通过独立 fork 提交单文件版本更新。"""

import argparse
import base64
import json
import os
import re
import subprocess
import tomllib

from sync_icons import PLUGIN, semver

OWNER = "M-Kepler"
SOURCE = f"{OWNER}/winc-material-icons"
REGISTRY = "DEEIX-AI/winc-registry"
FORK = f"{OWNER}/winc-registry"
PLUGIN_ID = "m-kepler.material-icons"
FILE = f"plugins/{PLUGIN_ID}.toml"
PREFIX = "feat/M-Kepler/material-icons-"


def api(repository, endpoint, method="GET", **fields):
    """用 gh 调用 GitHub API，非成功响应直接终止。"""
    command = ["gh", "api", f"repos/{repository}/{endpoint}", "--method", method]
    for name, value in fields.items():
        command.extend(["-f", f"{name}={value}"])
    return json.loads(subprocess.check_output(command))


def registration(version, commit):
    """固定官方 main 的基线，只更新本插件的版本和源提交。"""
    base = api(REGISTRY, "commits/main")["sha"]
    file = api(REGISTRY, f"contents/{FILE}?ref={base}")
    text = base64.b64decode(file["content"]).decode()
    record = tomllib.loads(text)
    if (
        record["repository"] != SOURCE
        or record["path"] != PLUGIN.as_posix()
        or record.get("status", "active") != "active"
    ):
        raise ValueError("Unexpected registry owner, plugin path or status")
    previous = record["version"]
    print(f"Registry: {previous} -> {version}, plugin commit: {commit}")
    if version == previous:
        if record["commit"] != commit:
            raise ValueError("Published version points at a different plugin commit")
        return None
    if semver(version) < semver(previous):
        raise ValueError("Refusing a registry downgrade")
    updated = re.sub(
        r'^version = "[^"]+"$', f'version = "{version}"', text, flags=re.MULTILINE
    )
    updated = re.sub(
        r'^commit = "[0-9a-f]{40}"$',
        f'commit = "{commit}"',
        updated,
        flags=re.MULTILINE,
    )
    if tomllib.loads(updated) != dict(record, version=version, commit=commit):
        raise ValueError("Unexpected registration format")
    return previous, base, file["sha"], updated


def prepare_branch(branch, version, base, blob, updated):
    """重用因中断而留下的分支，但不覆盖其他提交。"""
    ref = f"refs/heads/{branch}"
    refs = api(FORK, f"git/matching-refs/heads/{branch}")
    head = next((item["object"]["sha"] for item in refs if item["ref"] == ref), None)
    if not head:
        api(FORK, "git/refs", "POST", ref=ref, sha=base)
    elif head != base:
        diff = api(REGISTRY, f"compare/{base}...{OWNER}:{branch}")
        paths = [item["filename"] for item in diff["files"]]
        actual = api(FORK, f"contents/{FILE}?ref={head}")
        if paths != [FILE] or base64.b64decode(actual["content"]).decode() != updated:
            raise ValueError(f"Review existing branch {branch} before retrying")
        return
    api(
        FORK,
        f"contents/{FILE}",
        "PUT",
        branch=branch,
        sha=blob,
        message=f"chore(registry): 更新 Material File Icons 到 {version}",
        content=base64.b64encode(updated.encode()).decode(),
    )


def main():
    """上架流程可独立重试；同一版本不重复提交，不自动重开已关闭的 PR。"""
    parser = argparse.ArgumentParser(
        description="提交 Winc 注册表更新", allow_abbrev=False
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="只检查注册差异，不创建分支或 PR"
    )
    args = parser.parse_args()
    manifest = json.loads((PLUGIN / "plugin.json").read_bytes())
    if (
        manifest["id"] != PLUGIN_ID
        or manifest["type"] != "declarative"
        or manifest.get("permissions")
        or set(manifest["contributes"]) != {"fileIcons"}
    ):
        raise ValueError("Review plugin identity or permissions before publishing")
    version = manifest["version"]
    semver(version)
    commit = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", str(PLUGIN)], text=True
    ).strip()
    if args.dry_run and subprocess.check_output(
        ["git", "diff", "HEAD", "--name-only", "--", str(PLUGIN)]
    ):
        print("Dry run: the registry will pin the new plugin commit after publication")
        commit = "0" * 40
    change = registration(version, commit)
    if change is None:
        print("Registry is up to date")
        return
    previous, base, blob, updated = change
    branch = PREFIX + version
    pulls = api(REGISTRY, f"pulls?state=all&head={OWNER}:{branch}")
    if pulls:
        print("Already submitted:", pulls[0]["html_url"])
        if pulls[0]["state"] == "closed" and not pulls[0]["merged_at"]:
            raise ValueError(
                "Registration PR was closed without merging; review it manually"
            )
        return
    pending = api(REGISTRY, "pulls?state=open&per_page=100")
    for pull in pending:
        if pull["head"]["label"].startswith(f"{OWNER}:{PREFIX}"):
            print("Waiting for previous PR:", pull["html_url"])
            return
    if args.dry_run:
        print("Dry run: would submit", updated)
        return
    if not os.environ.get("WINC_REGISTRY_TOKEN"):
        raise RuntimeError(
            "Set WINC_REGISTRY_TOKEN in Actions secrets to submit the registry PR"
        )
    os.environ["GH_TOKEN"] = os.environ.pop("WINC_REGISTRY_TOKEN")
    prepare_branch(branch, version, base, blob, updated)
    link = f"https://github.com/{SOURCE}/commit/{commit}"
    body = f"""## Summary

Update the community port of Material Icon Theme.

| Plugin | Before | After | Upstream commit |
| :--- | :--- | :--- | :--- |
| {PLUGIN_ID} | {previous} | {version} | [{commit[:7]}]({link}) |

**Review**

Declarative file icons only. No commands, permission requests, executable code or external tools.

**Checks**

Winc plugin check and pack passed on the source plugin.
"""
    result = api(
        REGISTRY,
        "pulls",
        "POST",
        title=f"Update {PLUGIN_ID} to {version}",
        head=f"{OWNER}:{branch}",
        base="main",
        body=body,
    )
    print("Submitted:", result["html_url"])


if __name__ == "__main__":
    main()
