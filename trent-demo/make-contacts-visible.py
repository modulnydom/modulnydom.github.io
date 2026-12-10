#!/usr/bin/env python3
# TRENT.KZ production: make direct contacts visible immediately below header.
# Safe dry run by default; --apply creates backup and patches HTML/CSS in place.
import argparse
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path
from datetime import datetime, timezone

PHONE = "+7 771 081 35 53"
TEL = "tel:+77710813553"
WA = "https://wa.me/77710813553"
IG = "https://www.instagram.com/toogrouppaco/"
ADDRESS = "Петропавловск, ул. М. Жумабаева, 109"
MARKER = "TRENT_VISIBLE_CONTACTS_V1"

STRIP = (
    '\n<div class="trent-visible-contacts" role="region" aria-label="Контакты ТОО Группа СО">'
    '<div class="trent-visible-inner">'
    '<a class="trent-visible-phone" href="' + TEL + '" aria-label="Позвонить: ' + PHONE + '">'
    '<span class="trent-visible-label">Звоните:</span> ' + PHONE + '</a>'
    '<div class="trent-visible-actions">'
    '<a class="trent-visible-wa" href="' + WA + '" target="_blank" rel="noopener noreferrer">WhatsApp ↗</a>'
    '<a class="trent-visible-ig" href="' + IG + '" target="_blank" rel="noopener noreferrer">Instagram ↗</a>'
    '</div>'
    '<span class="trent-visible-address" title="Юридический адрес ТОО Группа СО">'
    'ТОО «Группа СО» · ' + ADDRESS + '</span>'
    '</div></div>\n'
)
CSS = r"""
/* TRENT_VISIBLE_CONTACTS_V1: easily visible contacts on all pages */
.trent-visible-contacts{
 background:#181e1b!important;color:#fff!important;
 border-bottom:2px solid #ffbf1c!important;z-index:9;position:relative;
 font-family:Manrope,system-ui,sans-serif
}
.trent-visible-inner{
 width:min(1280px,calc(100% - 48px));margin:0 auto;
 display:flex;align-items:center;justify-content:space-between;
 flex-wrap:wrap;gap:12px 22px;padding:12px 0
}
.trent-visible-phone{color:#fff!important;text-decoration:none!important;
 white-space:nowrap;font-size:clamp(17px,1.5vw,22px);font-weight:800;letter-spacing:-.035em}
.trent-visible-label{font-size:12px;color:#ffc329;letter-spacing:0;font-weight:700}
.trent-visible-actions{display:flex;align-items:center;gap:9px}
.trent-visible-actions a{
 display:inline-flex;justify-content:center;align-items:center;
 border-radius:7px;text-decoration:none!important;font-size:12px;
 padding:10px 16px;min-height:42px;font-weight:800;white-space:nowrap
}
.trent-visible-wa{background:#ffc21c!important;color:#181b17!important}
.trent-visible-ig{background:#323b35!important;color:#fff!important;border:1px solid #8b958c}
.trent-visible-address{font-size:11px;color:#d1d8cf;white-space:normal}
@media(max-width:1120px){
 .trent-visible-inner{gap:9px 14px}
 .trent-visible-address{flex-basis:100%;text-align:center}
}
@media(max-width:620px){
 .trent-visible-inner{width:calc(100% - 28px);display:grid;
 grid-template-columns:1fr auto;gap:8px 10px;padding:9px 0}
 .trent-visible-label{display:none}
 .trent-visible-phone{font-size:18px}
 .trent-visible-actions{gap:5px}
 .trent-visible-actions a{padding:8px 9px;min-height:36px;font-size:10px}
 .trent-visible-address{grid-column:1/-1;font-size:10px;text-align:left}
}
@media(max-width:375px){
 .trent-visible-inner{grid-template-columns:1fr}
 .trent-visible-actions{grid-row:2}
 .trent-visible-address{grid-row:3}
}
"""

def write_atomic(path, text):
    fd, tmp = tempfile.mkstemp(prefix=".trent-contacts-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="/home/ubuntu/trent-deploy/www")
    parser.add_argument("--apply", action="store_true")
    opts = parser.parse_args()
    root = Path(opts.root).resolve()
    home = root / "index.html"
    shared_css = root / "seo.css"
    if not home.is_file() or not shared_css.is_file():
        raise SystemExit("TRENT production files absent; no changes made: " + str(root))
    pages = sorted(root.rglob("index.html"))
    if len(pages) != 36:
        raise SystemExit("Expected 36 TRENT pages, found " + str(len(pages)) + ". No changes made.")
    updates = {}
    for page in pages:
        before = page.read_text(encoding="utf-8")
        if before.count("</header>") != 1 or before.count("</head>") != 1:
            raise SystemExit("Unexpected HTML; no changes made: " + str(page))
        if MARKER in before and 'class="trent-visible-contacts"' in before:
            after = before
        elif MARKER in before or 'class="trent-visible-contacts"' in before:
            raise SystemExit("Partially modified HTML; no changes made: " + str(page))
        else:
            after = before.replace("</header>", "</header>" + STRIP, 1)
            if page == home:
                after = after.replace("</head>", "<style>" + CSS + "</style></head>", 1)
            else:
                # Every landing page loads the shared /seo.css.
                if "seo.css" not in before:
                    raise SystemExit("Unexpected landing page stylesheet: " + str(page))
        if (after.count('class="trent-visible-contacts"') != 1
            or PHONE not in after
            or IG not in after
            or ADDRESS not in after):
            raise SystemExit("Contact verification failed; no changes made: " + str(page))
        if page == home:
            m1 = re.search(r'<div class="heroPhoto">[\s\S]*?</div>', before)
            m2 = re.search(r'<div class="heroPhoto">[\s\S]*?</div>', after)
            if m1 is None or m2 is None or m1.group(0) != m2.group(0):
                raise SystemExit("Approved hero changed; no changes made")
        if before != after:
            updates[page] = after
    oldcss = shared_css.read_text(encoding="utf-8")
    if MARKER not in oldcss:
        updates[shared_css] = oldcss + "\n" + CSS
    print("Pages:", len(pages), "Files requiring update:", len(updates))
    print("Top bar:", PHONE, WA, IG, ADDRESS)
    if not opts.apply:
        print("DRY RUN ONLY. Use --apply to install safely.")
        return
    if not updates:
        print("Contacts already visible. No changes.")
        return
    backup = root.parent / "backups" / ("contacts-top-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + str(os.getpid()))
    for p in updates:
        dest = backup / p.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    for p, value in updates.items():
        write_atomic(p, value)
    print("SUCCESS. Updated:", len(updates), "Backup:", backup)
    print("No Caddy/Docker restart needed. Check live https://trent.kz/ and subpages.")

if __name__ == "__main__":
    main()
