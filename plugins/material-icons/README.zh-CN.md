# Material File Icons for Winc

适用于 Winc 0.4.0 及以上版本。内置 585 个 SVG 文件图标，按 1,389 种扩展名和 2,082 个完整文件名匹配。插件只声明文件图标，不运行代码，不依赖外部工具，也不申请权限。

## 1. 安装与使用

在 Winc 设置中开启插件模块。上架后可在商店搜索并启用 **Material File Icons for Winc**（`m-kepler.material-icons`），也可安装用 `winc plugin pack` 打包的 ZIP。若其他图标包匹配同一文件，建议只启用其中一个。

打开包含 `main.go` 和 `go.mod` 的项目，可以在文件树里看到两种不同的图标。

## 2. 适配范围

完整文件名优先于扩展名。插件补充了 `README.md`、`Dockerfile` 等常见大小写写法。有浅色版本的图标固定使用浅色版本，不随主题切换。不包含文件夹图标、按路径或语言 ID 匹配的规则及 VS Code 扩展设置。

## 3. 来源与许可

图标来自 Material Extensions 的 [Material Icon Theme 5.41.0](https://github.com/material-extensions/vscode-material-icon-theme/tree/v5.41.0)，按 [MIT 许可证](LICENSE) 分发。为符合 Winc 的单个图标大小限制，Grunt 和 Travis 图标降低了路径坐标精度。本插件是社区移植版，并非 Material Extensions 或 Winc 官方出品。
