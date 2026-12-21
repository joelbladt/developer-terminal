#!/usr/bin/env bash
# Destructive setup: use only a newly installed, disposable WSL distribution.
set -euo pipefail

if [[ $# != 2 || $1 != --disposable || $EUID != 0 ]]; then
    echo 'Usage (root, disposable WSL2 only): wsl-integration.sh --disposable SOURCE.tar' >&2
    exit 2
fi
kernel=$(uname -r)
if [[ ${kernel,,} != *microsoft-standard-wsl2* ]] ||
    ! grep -qx 'ID=ubuntu' /etc/os-release ||
    ! grep -qx 'VERSION_ID="24.04"' /etc/os-release; then
    echo 'A fresh Ubuntu 24.04 WSL2 distribution is required.' >&2
    exit 3
fi
if getent passwd dt-test >/dev/null ||
    [[ -e /home/dt-test || -L /home/dt-test || -e /etc/sudoers.d/dt-test || -L /etc/sudoers.d/dt-test ]]; then
    echo 'Refusing to reuse an existing acceptance account or configuration.' >&2
    exit 3
fi
[[ -f $2 && -r $2 ]] || { echo 'Source archive missing.' >&2; exit 3; }
printf 'WSL2 kernel: %s\n' "$kernel"
cat /etc/os-release
uname -m
# Only prerequisites for running the existing test harness, not product CLI tools.
if ! command -v sudo >/dev/null || ! command -v python3 >/dev/null; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y sudo python3
fi
python3 --version
useradd --create-home --shell /bin/bash dt-test
printf 'dt-test ALL=(ALL) NOPASSWD:ALL\n' > /etc/sudoers.d/dt-test
chmod 0440 /etc/sudoers.d/dt-test
visudo -cf /etc/sudoers.d/dt-test
install -d -o dt-test -g dt-test /home/dt-test/repository
sudo -H -u dt-test tar --extract --file "$2" --directory /home/dt-test/repository --no-same-owner
# Do not inherit host PATH, Git configuration, Windows credentials or Python settings.
sudo -H -u dt-test env -i \
    HOME=/home/dt-test USER=dt-test LOGNAME=dt-test SHELL=/bin/bash \
    LANG=C.UTF-8 DT_TEST_PROVISION=1 \
    PATH=/home/dt-test/.local/bin:/usr/local/bin:/usr/bin:/bin \
    XDG_CONFIG_HOME=/home/dt-test/.config \
    XDG_CACHE_HOME=/home/dt-test/.cache \
    XDG_DATA_HOME=/home/dt-test/.local/share \
    PIPX_HOME=/home/dt-test/.local/share/pipx \
    PIPX_BIN_DIR=/home/dt-test/.local/bin \
    BAT_CONFIG_PATH=/home/dt-test/.config/bat/config \
    BAT_CACHE_PATH=/home/dt-test/.cache/bat \
    python3 /home/dt-test/repository/tests/integration.py --disposable
printf 'PASS: fresh Ubuntu 24.04 WSL2 installer lifecycle\n'
