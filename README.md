# Material File Icons for Winc

An unofficial, declarative port of [Material Icon Theme](https://github.com/material-extensions/vscode-material-icon-theme/tree/v5.42.0) for Winc 0.4.0 and later.

See the [plugin guide](plugins/material-icons/README.md) or [中文说明](plugins/material-icons/README.zh-CN.md) for installation, coverage and limitations.

To validate or package the plugin from the repository root:

```sh
winc plugin check plugins/material-icons
winc plugin pack plugins/material-icons -o material-icons.zip
```

The icons are by Material Extensions. The [MIT license](plugins/material-icons/LICENSE) is included in the plugin directory.

## Automated updates

[Sync Material Icons](https://github.com/M-Kepler/winc-material-icons/actions/workflows/sync.yml) runs daily at 02:27 UTC. Use **Run workflow** on `main` with **dry_run** checked to rebuild the current stable VSIX without pushing or opening a PR.

The workflow verifies the upstream release digest and license, reads static files only, and runs Winc 0.4.0 checks and packaging. It records the latest processed release in `upstream-version.txt`. Only changes to icons or file associations bump the plugin patch version. Checked updates are pushed to `main` before the registry PR is opened.

Set the Actions repository secret `WINC_REGISTRY_TOKEN` to a dedicated, expiring GitHub token that can push to the `M-Kepler/winc-registry` fork and open PRs against `DEEIX-AI/winc-registry` (a classic PAT with `public_repo` supports this). Do not put the token in the repository. The built-in token is used for the plugin repository.

If the registry step fails, fix the cause and rerun the workflow with **dry_run** unchecked. It retries registration even without a new release, waits for pending update PRs, and does not reopen rejected versions. Only Winc maintainers can approve publication.
