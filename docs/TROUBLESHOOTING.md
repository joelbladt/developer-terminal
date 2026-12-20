# Troubleshooting

- Missing pipx/tldr on Windows after installation: run `python -m pipx ensurepath` and close all Terminal windows. Reloading `$PROFILE` does not refresh the process PATH. `python -m pipx --version` works independently of the executable PATH.
- Functions missing: open a fresh PowerShell 7 session or `. $PROFILE`; on Bash use `exec bash`. Check for errors from profile scripts.
- Nerd Font glyphs missing: select the installed JetBrainsMono Nerd Font Mono in Terminal. If less shows `<U+...>`, inspect `LESSCHARSET` and `LESSUTFCHARDEF` in the Windows profile.
- Delta colors: `delta --show-config`; true-color must be always, syntax theme tokyonight_night. `bat cache --build` / `batcat cache --build` after changing themes.
- fzf: Ubuntu 24.04 uses packaged key bindings; modern fzf may use `fzf --bash`. PowerShell needs PSFzf and PSReadLine. Check `Get-PSReadLineKeyHandler -Bound`.
- zoxide: visit a few directories before `zi` or `zoxide query -l`.
- btop: if the packaged theme is absent, select a theme manually in Options. Do not edit the config while btop is open.
- Virtual environments: `mkvenv` only creates `.venv` when no active environment or existing directory is present; `venv` activates an existing one. On Windows check execution policy if activation is blocked; do not globally disable script security.
- Git: `core.autocrlf=input` changes the global default; per-repository `.gitattributes` takes precedence. No renormalization is performed. Inspect `git config --show-origin --get core.autocrlf`.

- Configuration failure: retain the printed backup directory and inspect the manifest state. A prepared manifest may require manual restore. See [backup and restore](CONFIGURATION.md). Do not remove the installation lock while another installer process is active.
