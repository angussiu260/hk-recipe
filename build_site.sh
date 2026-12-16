#!/usr/bin/env bash
# Build the install page into site/ for a given public address.
#   ./build_site.sh https://hk-recipe.pages.dev
# Needs: qrencode, zip, python3. The page, the QR code and install.txt all
# carry the address, so run this again if the address changes.
set -euo pipefail
PAGE_URL="${1:-https://hk-recipe.pages.dev}"
PAGE_URL="${PAGE_URL%/}"
cd "$(dirname "$0")"
rm -rf site && mkdir -p site
find hk-recipe -name __pycache__ -type d -prune -exec rm -rf {} +
zip -qr site/hk-recipe.zip hk-recipe -x '*.pyc'
qrencode -t SVG -m 1 -l M -o site/qr.svg "$PAGE_URL"
python3 - "$PAGE_URL" <<'PY'
import html, json, sys
url = sys.argv[1]
built = json.load(open("hk-recipe/data/meta.json", encoding="utf-8"))["built"]
install = open("site-src/install.txt", encoding="utf-8").read().replace("{{PAGE_URL}}", url)
page = open("site-src/index.html", encoding="utf-8").read()
page = (page.replace("{{INSTALL_TEXT}}", html.escape(install.strip()))
            .replace("{{PAGE_URL}}", url).replace("{{BUILT}}", built))
open("site/index.html", "w", encoding="utf-8").write(page)
open("site/install.txt", "w", encoding="utf-8").write(install)
PY
printf '/install.txt\n  Content-Type: text/plain; charset=utf-8\n' > site/_headers
echo "site/ built for $PAGE_URL"
ls -la site
