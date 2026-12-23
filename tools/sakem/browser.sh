#!/bin/bash
# 23.12.2026: התקנת הדפדפן לפעולות של סכם. "install --with-deps" מריץ apt בכל פעם, וביום שהשרת שלו איטי זה לקח 18 דקות לקבלה אחת.
# כל הספריות כבר נמצאות במכונה; apt רץ רק אם הדפדפן באמת אינו עולה.
python -c "import playwright" 2>/dev/null || pip install -q playwright
up() { python -c "from playwright.sync_api import sync_playwright as s
with s() as p: p.chromium.launch().close()" >/dev/null 2>&1; }
up && exit 0
python -m playwright install chromium >/dev/null
up && exit 0
python -m playwright install --with-deps chromium >/dev/null
up || { echo "::error::הדפדפן אינו עולה"; exit 1; }
