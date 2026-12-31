#!/bin/zsh
# Builds dist/Pixel-Crowd.zip. Needs Python 3.14 and Node.
set -eo pipefail
cd "$(dirname "$0")/.."
(cd ui && npm ci && npm run build)
mkdir -p crowd/web
cp ui/dist/crowd.html crowd/web/index.html
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/pyinstaller --noconfirm --log-level WARN tools/PixelCrowd.spec
codesign --verify --deep "dist/Pixel Crowd.app"
ditto -c -k --keepParent "dist/Pixel Crowd.app" dist/Pixel-Crowd.zip
