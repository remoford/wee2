#!/usr/bin/env bash
# Install Verilator and Icarus Verilog without root, from Debian packages,
# into a prefix (default ~/.local/eda). Re-run after a fresh workspace.
#
#   bash scripts/install_eda.sh [prefix]
#   source ~/.local/eda/env.sh
set -euo pipefail

PREFIX="${1:-$HOME/.local/eda}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

APT=(-o "Dir::State::Lists=$WORK/lists" -o "Dir::Cache=$WORK/cache" -o Debug::NoLocking=1)
mkdir -p "$WORK/lists/partial" "$WORK/cache/archives/partial" "$PREFIX"

apt-get "${APT[@]}" update >/dev/null
(cd "$WORK" && apt-get "${APT[@]}" download verilator iverilog)
for deb in "$WORK"/*.deb; do dpkg-deb -x "$deb" "$PREFIX"; done

IVL="$(ls -d "$PREFIX"/usr/lib/*/ivl)"
cat > "$PREFIX/env.sh" <<EOF
export PATH="$PREFIX/usr/bin:\$PATH"
export VERILATOR_ROOT="$PREFIX/usr/share/verilator"
# Icarus was built for /usr; point it at the prefix.
alias iverilog='iverilog -B$IVL'
alias vvp='vvp -M$IVL'
EOF

# shellcheck disable=SC1091
source "$PREFIX/env.sh"
verilator --version
"$PREFIX/usr/bin/iverilog" -B"$IVL" -V 2>&1 | head -1
echo "Installed. Run: source $PREFIX/env.sh"
