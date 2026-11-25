# Where each app on the reference unit comes from

Read on the reference AYN Odin 2 Portal on 2026-11-24. The aim is one source
per app, the one stock Omarchy uses: pacman packages for desktop apps and mise
for agent CLIs and `gh`. This page records what does not follow that yet.
The work is backlog item G12.

## pacman

No package is pinned: `IgnorePkg` is unset. The last full reviewed update ran
on 2026-11-22. `checkupdates` listed 34 pending updates on 2026-11-24. Three
groups in it need the reviewed transaction in
[native/portal-update/README.md](../native/portal-update/README.md):
`omarchy-dev` with `omarchy-settings-dev`, `mesa` with `vulkan-freedreno`, and
`qtengine`. `git` 2.56.1 is the repository's current release.

The `btsouth` repository supplies only `omakade` 1.17.0. The installed 1.19.0
comes from `omarchy`, so `btsouth` is redundant. `moarchy` supplies
`moarchy-keyboard`.

## Unpacked by hand on 2026-10-13

These sit in `~/.local/share/odin-apps/<name>/<version>/`, each started by a
wrapper in `~/.local/bin`. They total 9.5 GB. No installer in this repository
produced them and nothing updates them.

| App | Installed | Package on 2026-11-24 |
| --- | --- | --- |
| 1Password | 8.12.40 | `1password` 8.12.48 |
| 1Password CLI | 2.41.0 | `1password-cli` 2.42.0 |
| Aether | 4.32.0 | `aether` 4.33.0 |
| Bitwarden | 2026.9.1 | `bitwarden` 2026.10.4 |
| Bitwarden CLI | 2026.9.1 | `bitwarden-cli` 2026.2.0, older |
| Brave | 1.97.56 | `brave-bin` 1.100.59 |
| cliamp | 2.3.0 | `cliamp` 2.4.1 |
| VS Code | 1.141.1 | `visual-studio-code-bin` 1.147.0 |
| Cursor | 3.24.12 | `cursor-bin` 3.31.15 |
| Herdr | 0.9.1 | `herdr` 0.9.5 |
| LocalSend | 1.18.2 | `localsend` 1.19.0 |
| Obsidian | 1.14.4 | `obsidian` 1.15.1 |
| Ollama | 0.40.3 | `ollama` 0.35.0, older |
| OpenClaw | 2026.10.2 | `openclaw` 2026.11.7 |
| Sublime Text | 4215 | `sublime-text-4` 4.4215, same |
| Tensaku | 0.29.0 | `tensaku` 0.29.0, same |
| Zed | 1.23.3 | `zed` 1.29.3 |
| Zen | 1.23.2b | `zen-browser-bin` 1.24.3b |
| LM Studio | 0.4.26-4 | none |

All packages named are in the `omarchy` repository for aarch64, except
`bitwarden-cli` in `extra`.

Also copied by hand into `~/.local/bin`: `mise` 2026.10.9 (the `omarchy`
repository has `mise-bin` 2026.11.13), `yay` 13.0.1 (`yay` 13.1.0), `bc` and
`ninja`.

## Agent CLIs and gh

Stock Omarchy declares these in `/etc/mise/conf.d/omarchy-tools.toml` at
`latest`, installed on first use and updated by mise.

| Tool | State on 2026-11-24 |
| --- | --- |
| Claude Code | mise 2.1.332, installed 2026-11-24. The earlier native 2.1.292 link remains in `~/.local/bin`, behind mise on a login `PATH` |
| Codex | mise 0.172.0, installed 2026-11-24. The earlier standalone 0.163.0 link remains in `~/.local/bin`, behind mise |
| gh | mise 2.105.0, upgraded from 2.102.0 on 2026-11-24 |
| Grok | Self-updating 1.0.92 in `~/.grok/bin`. An unused 1.0.60 is in `~/.local/share/odin-harnesses/grok` |
| OpenCode | Fixed 1.19.0 in `odin-harnesses` with update checks off, and 2.4.1 in mise |
| Pi | Fixed 0.73.1 in `odin-harnesses` in offline mode, and 1.6.0 in mise |
| Node | pacman 26.13.1 and mise 26.12.0 |

## Order of work

1. Run a reviewed update. It refreshes the sync databases, which every
   package install below needs.
2. Install `mise-bin` and `yay` as packages and remove the copied binaries.
3. Move each packaged app to its package, one at a time: install, check that
   it starts and keeps its profile, then remove its `odin-apps` directory,
   wrapper and launcher entry. Browsers and password managers go last.
4. Keep Ollama, the Bitwarden CLI and LM Studio by hand until a package is
   current, with an installer and a version file in `native/`.
5. Keep one copy of each agent CLI, the mise one, and remove the fixed copies.
6. Remove the `btsouth` repository, duplicate launcher entries and orphans.
