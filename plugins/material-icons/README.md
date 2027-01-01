# Material File Icons for Winc

This community plugin adds 590 SVG file icons to Winc 0.4.0 or newer. It matches 1,394 extensions and 2,087 exact file names, including `go.mod`, `Dockerfile`, `README.md` and `AGENTS.md`. It has no executable code, external tools or permission requests.

## Installation

Enable the plugin module in Winc settings. Install and enable **Material File Icons for Winc** (`m-kepler.material-icons`) from the registry once listed, or install a ZIP built with `winc plugin pack`. Disable other file icon packs if their mappings overlap.

Open a project containing files such as `main.go` and `go.mod` to see the different icons in the file tree.

## Coverage

Winc matches exact file names before extensions. This port includes common capitalization variants and uses the light variant where available. It does not switch icons with the color theme. Folder icons, path-dependent rules, language-ID mappings and VS Code extension settings are not included.

## Credits

Unofficial adaptation of [Material Icon Theme 5.42.0](https://github.com/material-extensions/vscode-material-icon-theme/tree/v5.42.0) by Material Extensions, distributed under the [MIT license](LICENSE). The Grunt and Travis SVG paths use reduced coordinate precision to fit Winc's icon size limit. This plugin is not affiliated with or endorsed by Material Extensions or Winc.
