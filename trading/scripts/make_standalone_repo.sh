#!/usr/bin/env bash
# Extract trading/ into a standalone repository.
#
# The package was developed inside the ledgerai repo but has no dependency on
# it. This lifts it out, rewrites the paths that assumed a trading/ prefix, and
# leaves you a clean repo with one commit, ready to push.
#
#   ./trading/scripts/make_standalone_repo.sh ~/code/ledgerai-trader
#
# Then, after creating an EMPTY repo on GitHub (no README, no .gitignore):
#
#   cd ~/code/ledgerai-trader
#   git remote add origin git@github.com:<you>/ledgerai-trader.git
#   git push -u origin main

set -euo pipefail

DEST="${1:-}"
if [[ -z "$DEST" ]]; then
    echo "usage: $0 <destination-directory>" >&2
    exit 1
fi
if [[ -e "$DEST" ]]; then
    echo "error: $DEST already exists; refusing to overwrite" >&2
    exit 1
fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "$DEST"
cp -r "$SRC/ledgerai_trader" "$SRC/tests" "$SRC/config" "$SRC/scripts" "$DEST/"
cp "$SRC/pyproject.toml" "$SRC/.env.example" "$SRC/README.md" "$DEST/"
[[ -f "$SRC/INTEGRATION.md" ]] && cp "$SRC/INTEGRATION.md" "$DEST/"

# Never carry local state or secrets across.
rm -f "$DEST/config/config.yaml"
find "$DEST" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
find "$DEST" -name .pytest_cache -type d -exec rm -rf {} + 2>/dev/null || true

# The package sits at the repo root now, so drop the trading/ prefix everywhere.
grep -rl 'trading/' "$DEST" --include='*.py' --include='*.yaml' --include='*.md' \
    --include='*.example' 2>/dev/null | while read -r f; do
    sed -i.bak \
        -e 's|trading/journal|journal|g' \
        -e 's|trading/state|state|g' \
        -e 's|trading/config|config|g' \
        -e 's|trading/scripts|scripts|g' \
        -e 's|trading/data|data|g' \
        -e 's|trading/\.env|.env|g' \
        -e 's|pip install -e "trading\[dev\]"|pip install -e ".[dev]"|g' \
        -e 's|cd trading && python -m pytest|pytest -q|g' \
        "$f"
    rm -f "$f.bak"
done
sed -i.bak 's|_load(Path(".env"))||' "$DEST/ledgerai_trader/config.py" 2>/dev/null || true
rm -f "$DEST/ledgerai_trader/config.py.bak"

cat > "$DEST/.gitignore" <<'IGNORE'
# Secrets -- never commit these
.env
.env.*
!.env.example

# Local configuration (copy from config/config.example.yaml)
config/config.yaml

# Runtime state and audit trail
journal/
state/
data/

# Python
__pycache__/
*.py[cod]
.venv/
venv/
.pytest_cache/
.mypy_cache/
.ruff_cache/
*.egg-info/
build/
dist/
IGNORE

mkdir -p "$DEST/.github/workflows"
cat > "$DEST/.github/workflows/tests.yml" <<'CI'
name: tests

on:
  push:
    branches: [main]
  pull_request:

jobs:
  pytest:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      - name: Install
        run: pip install -e ".[dev]"
      - name: Run tests
        # No network: every exchange interaction in the suite is faked.
        run: pytest -q
CI

cd "$DEST"
git init -q -b main
git add -A
git commit -q -m "Initial commit: risk-first crypto trading system on CCXT"

echo "Standalone repo created at: $DEST"
echo
echo "Verify it, then push:"
echo "  cd $DEST"
echo "  python3 -m venv .venv && source .venv/bin/activate"
echo "  pip install -e '.[dev]' && pytest -q"
echo "  git remote add origin git@github.com:<you>/ledgerai-trader.git"
echo "  git push -u origin main"
