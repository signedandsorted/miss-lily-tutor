#!/bin/bash
# Builds the Amazon Appstore packaged web app (HTML5) for Miss Lily Tutor.
# Output: amazon/miss-lily-tutor-webapp.zip
# Packaged web apps need a root index.html; webapp.json controls orientation.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=amazon/miss-lily-tutor-webapp.zip
mkdir -p amazon
rm -f "$OUT"
python3 - <<'ZEOF'
import zipfile
with zipfile.ZipFile('amazon/miss-lily-tutor-webapp.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    z.write('index.html')
    z.write('teacher.jpg')
    z.write('amazon/webapp.json', 'webapp.json')
ZEOF
echo "Built $OUT ($(du -h "$OUT" | cut -f1)) — upload in the Amazon Appstore console as a packaged web app."
