#!/usr/bin/env python3
# TRENT.KZ: idempotent, backup-first in-place contact update of existing production HTML.
# No external packages, no Docker/Caddy restart, no touching any other site.
import argparse
import html as htmlmod
import json
import os
import re
import shutil
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

PHONE = "+7 771 081 35 53"
TEL = "tel:+77710813553"
INSTA = "https://www.instagram.com/toogrouppaco/"
LEGAL = "Казахстан, Северо-Казахстанская область, г. Петропавловск, ул. М. Жумабаева, 109"
PLACE = "Петропавловск, ул. М. Жумабаева, 109"
COUNTER = "114693011"

def wa(subject="аренда спецтехники"):
    text = "Здравствуйте! Интересует " + subject + ". Подскажите стоимость и условия аренды в Петропавловске и СКО."
    return "https://wa.me/77710813553?text=" + quote(text)

def link(cls, url, label):
    return '<a class="' + cls + '" href="' + htmlmod.escape(url, quote=True) + '"' + (' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else "") + '>' + label + '</a>'

def ld_patch(page):
    def rewrite(match):
        obj = json.loads(match.group(1))
        target = obj if obj.get("@type") == "Organization" else obj.get("provider") if obj.get("@type") == "Service" else None
        if isinstance(target, dict):
            target["legalName"] = "ТОО «Группа СО»"
            target["telephone"] = "+77710813553"
            target["address"] = {
                "@type": "PostalAddress",
                "streetAddress": "ул. М. Жумабаева, 109",
                "addressLocality": "Петропавловск",
                "addressRegion": "Северо-Казахстанская область",
                "postalCode": "150000",
                "addressCountry": "KZ"
            }
            target["sameAs"] = [INSTA]
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + '</script>'
    return re.sub(r'<script type="application/ld\+json">([\s\S]*?)</script>', rewrite, page)

def contact_section_home():
    return ('<section class="section cta trent-contact-section" id="contact">'
        '<div class="wrap ctagrid"><div>'
        '<span class="overline">ТОО «Группа СО» · Контакты</span>'
        '<h2>Нужна спецтехника? Свяжитесь напрямую</h2>'
        '<p>Наличие, стоимость и условия подачи в Петропавловске и СКО уточняйте сразу у менеджера.</p>'
        '<a class="trent-contact-number" href="' + TEL + '">' + PHONE + '</a>'
        '<p class="trent-address"><strong>Юридический адрес:</strong> ' + LEGAL + '</p>'
        '</div><div class="trent-contact-actions">'
        + link("button trent-contact-whatsapp", wa(), "Написать в WhatsApp ↗")
        + link("button trent-contact-call", TEL, "Позвонить ↗")
        + link("button trent-contact-instagram", INSTA, "Instagram @toogrouppaco ↗")
        + '</div></div></section>')

def footer_contacts(subject):
    return ('<div class="trent-direct-details">'
            + link("trent-foot-phone", TEL, PHONE)
            + link("trent-foot-wa", wa(subject), "WhatsApp ↗")
            + link("trent-foot-ig", INSTA, "Instagram @toogrouppaco ↗")
            + '<span>Юридический адрес ТОО «Группа СО»: ' + PLACE + '</span></div>')

HOME_STYLE = """
<style>
/* TRENT business contacts; keeps approved hero image, text and design intact */
.trent-contact-section{background:#191f1c!important;color:#fff!important}
.trent-contact-section h2{color:#fff!important}
.trent-contact-section .trent-address{font-size:13px!important;line-height:1.65!important;color:#e3e8de!important;margin:16px 0!important}
.trent-contact-section .trent-address strong{color:#ffbf21!important}
.trent-contact-section .trent-contact-number{display:inline-block;font-size:clamp(28px,3vw,42px);font-weight:800;color:#ffc223;text-decoration:none}
.trent-contact-actions{display:grid;gap:12px}
.trent-contact-actions>a{display:flex;justify-content:center;align-items:center;padding:15px 14px;min-height:51px;text-align:center;border-radius:9px;text-decoration:none}
.trent-contact-whatsapp{background:#ffbd18!important;color:#131914!important}
.trent-contact-call{background:#f7f7f2!important;color:#121714!important}
.trent-contact-instagram{background:#313834!important;color:#fff!important;border:1px solid #737e74!important}
.trent-bottom-contacts{display:grid!important;grid-template-columns:repeat(3,1fr);gap:9px}
.trent-bottom-contacts a{display:flex;align-items:center;justify-content:center}
.trent-bottom-wa{background:#ffc21c!important;color:#171815!important}
.trent-bottom-phone{background:#2c3430!important;color:white!important}
.trent-bottom-ig{background:#343c37!important;color:white!important}
.trent-direct-details{display:flex;gap:12px;flex-wrap:wrap;align-items:center;max-width:1280px;margin:16px auto 0;width:calc(100% - 48px);font-size:12px}
.trent-direct-details a{color:#ffd159;font-weight:800}
.trent-direct-details span{flex-basis:100%;color:#c4cfc4}
.trent-header-contacts{display:flex;align-items:center;gap:12px;flex-shrink:0}
.trent-header-phone{font-size:12px;font-weight:800;color:#fff;white-space:nowrap}
.trent-header-wa{background:#ffbe18;color:#121712;padding:10px 13px;border-radius:9px;font-weight:800;font-size:12px}
.trent-header-instagram{font-size:12px;color:#fff;font-weight:800}
@media(max-width:1450px){.trent-header-phone,.trent-header-instagram{display:none}}
@media(max-width:850px){.trent-header-contacts{margin-left:auto}}
@media(max-width:520px){
 .trent-header-wa{font-size:10px;padding:8px}
 .trent-bottom-contacts{gap:6px}
 .trent-bottom-contacts .button{font-size:11px!important;padding:10px 3px!important;min-height:43px!important}
 .trent-contact-section .trent-address{font-size:12px!important}
}
</style>
"""

def patch_home(page):
    if not re.search(r'<form\b', page) and 'trent-contact-section' in page and 'toogrouppaco' in page:
        return ld_patch(page)
    if re.search(r'<form\b', page) is None:
        raise RuntimeError("Homepage has no form but contact configuration is unknown; refuse unsafe replacement")
    # Convert the 15 per-model buttons directly to contextual WhatsApp deep links.
    model = re.compile(r'<button class="cardlink" type="button" data-machine="([^"]+)">[\s\S]*?</button>')
    found = model.findall(page)
    if len(found) != 15:
        raise RuntimeError("Expected 15 model request buttons; got " + str(len(found)))
    page = model.sub(lambda m: link("cardlink", wa("аренда " + htmlmod.unescape(m.group(1))), "Уточнить стоимость в WhatsApp ↗"), page)
    page = re.sub(r'<button\b(?=[^>]*\bdata-open\b)[^>]*>[\s\S]*?</button>',
                  lambda m: link((re.search(r'class="([^"]+)"', m.group(0)) or [None,"button"])[1], wa("аренда спецтехники"), "Написать в WhatsApp ↗"), page)
    # Replace only the contact section, not the hero or machinery/catalog blocks.
    pattern = r'<section class="section cta(?: trent-contact-section)?" id="contact">[\s\S]*?</section>'
    if len(re.findall(pattern, page)) != 1:
        raise RuntimeError("Cannot locate exactly one homepage contact section")
    page = re.sub(pattern, lambda _: contact_section_home(), page, count=1)
    page = re.sub(r'<div class="bottomBar(?: trent-bottom-contacts)?"[^>]*>[\s\S]*?</div>',
                  lambda _: '<div class="bottomBar trent-bottom-contacts">'
                  + link("button trent-bottom-phone", TEL, "Позвонить")
                  + link("button trent-bottom-wa", wa(), "WhatsApp")
                  + link("button trent-bottom-ig", INSTA, "Instagram") + '</div>', page, count=1)
    # Completely remove the form/modal markup.
    pat_modal = r'<div class="modal" id="modal"[\s\S]*?</form></div></div>\s*(?=<script>)'
    if len(re.findall(pat_modal, page)) != 1:
        raise RuntimeError("Cannot locate exactly one lead modal")
    page = re.sub(pat_modal, "", page, count=1)
    # Preserve search and equipment filters, remove modal/form JavaScript.
    start = page.find("const menu=document.querySelector(")
    cards = page.find("const cards=Array.from(document.querySelectorAll('.fleet'))", start)
    request = page.find("document.querySelector('#request').addEventListener", cards)
    end = page.find("</script>", start)
    if min(start, cards, request, end) < 0 or not (start < cards < request < end):
        raise RuntimeError("Could not identify safe JS boundaries")
    menu = """const menu=document.querySelector('.menu'),hamb=document.querySelector('.hamb');
if(menu&&hamb){hamb.addEventListener('click',()=>{const active=menu.classList.toggle('isopen');hamb.setAttribute('aria-expanded',active?'true':'false')});menu.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{menu.classList.remove('isopen');hamb.setAttribute('aria-expanded','false')}));}
"""
    page = page[:start] + menu + page[cards:request] + "\n" + page[end:]
    # Keep original header layout but provide visible direct channels.
    if "trent-header-contacts" not in page:
        header = ('<div class="trent-header-contacts">'
                  + link("trent-header-phone", TEL, PHONE)
                  + link("trent-header-wa", wa(), "WhatsApp ↗")
                  + link("trent-header-instagram", INSTA, "Instagram ↗")
                  + '</div>')
        page, n = re.subn(r'(?=<button class="hamb")', lambda _: header, page, count=1)
        if n != 1:
            # Header may have a different mobile menu markup. Main CTA is already direct.
            pass
    if 'class="trent-direct-details"' not in page:
        page = page.replace("</footer>", footer_contacts("аренда спецтехники") + "</footer>", 1)
    if "TRENT business contacts;" not in page:
        page = page.replace("</head>", HOME_STYLE + "</head>", 1)
    page = ld_patch(page)
    if re.search(r'<form\b|data-open\b|data-machine=|id="modal"|querySelector\(.#request.', page):
        raise RuntimeError("A lead form or modal reference survived homepage conversion")
    if page.count("https://wa.me/77710813553?text=") < 15:
        raise RuntimeError("Missing contextual WhatsApp model links")
    return page

def direct_landing(page):
    if "trent-direct-contacts" in page:
        return ld_patch(page)  # repeat-safe
    # Convert the old calculator-style links to direct prefilled WhatsApp.
    def direct_query(m):
        href = htmlmod.unescape(m.group(1))
        params = parse_qs(urlsplit(href).query)
        machine = params.get("equipment", ["аренда спецтехники"])[0]
        return 'href="' + htmlmod.escape(wa(machine), quote=True) + '" target="_blank" rel="noopener noreferrer"'
    page = re.sub(r'href="([^"]*\?equipment=[^"]+)"', direct_query, page)
    # Sitewide top commercial CTA.
    page = re.sub(r'<a class="navcta" href="[^"]*#contact">[\s\S]*?</a>',
                  lambda _: link("navcta", wa(), "WhatsApp ↗"), page)
    page = re.sub(r'<a href="[^"]*#contact">Запросить расчёт</a>',
                  lambda _: link("", wa(), "WhatsApp ↗"), page)
    h1 = re.search(r"<h1>([\s\S]*?)</h1>", page)
    subject = htmlmod.unescape(re.sub(r"<[^>]+>", "", h1.group(1))) if h1 else "аренда спецтехники"
    section = ('<section class="section trent-direct-contacts" id="contact"><div class="shell">'
       '<span class="trent-eyebrow">ТОО «Группа СО» · Контакты</span>'
       '<h2>Нужна спецтехника? Свяжитесь напрямую</h2>'
       '<p>Стоимость, наличие и условия подачи уточняйте в WhatsApp или по телефону.</p>'
       '<a class="trent-direct-phone" href="' + TEL + '">' + PHONE + '</a>'
       '<p class="trent-legal-address"><strong>Юридический адрес:</strong> ' + LEGAL + '</p>'
       '<div class="trent-direct-buttons">'
       + link("trent-button-wa", wa(subject), "WhatsApp — узнать стоимость ↗")
       + link("trent-button-call", TEL, "Позвонить ↗")
       + link("trent-button-ig", INSTA, "Instagram @toogrouppaco ↗")
       + '</div></div></section>')
    if page.count("</main>") != 1 or page.count("</footer>") != 1:
        raise RuntimeError("Unexpected main/footer structure")
    page = page.replace("</main>", section + "</main>", 1)
    page = page.replace("</footer>", footer_contacts(subject) + "</footer>", 1)
    page = ld_patch(page)
    return page

GLOBAL_STYLE = """
/* TRENT direct business contacts for every commercial landing page */
.trent-direct-contacts{background:#171e19;color:#f7f8f4;border-top:4px solid #ffbf18}
.trent-direct-contacts .trent-eyebrow{display:block;color:#ffca24;font-size:12px;font-weight:800;letter-spacing:.1em;margin-bottom:14px}
.trent-direct-contacts h2{font-size:clamp(26px,3vw,40px);color:#fff;max-width:900px}
.trent-direct-contacts p{color:#d2dad0}
.trent-direct-phone{display:inline-block;margin:12px 0;color:#ffca25;font-size:clamp(29px,3.8vw,46px);font-weight:800;letter-spacing:-.04em;line-height:1.15}
.trent-direct-contacts .trent-legal-address{margin:16px 0;color:#dde3dc;font-size:13px;max-width:950px}
.trent-direct-contacts .trent-legal-address strong{color:#ffc325}
.trent-direct-buttons{display:flex;flex-wrap:wrap;gap:12px;margin-top:25px}
.trent-direct-buttons a{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:13px 22px;border-radius:9px;font-size:13px;font-weight:800;text-align:center}
.trent-button-wa{background:#ffc21d;color:#131712}.trent-button-call{border:1px solid #c0c9bb;color:#fff;background:#2a342c}
.trent-button-ig{background:#30393a;border:1px solid #828b83;color:#fff}
.trent-direct-details{display:flex;gap:13px;flex-wrap:wrap;margin:12px auto 0;max-width:1280px;width:calc(100% - 48px);font-size:12px;color:#d4dbd1;align-items:center}
.trent-direct-details a{font-weight:800;color:#ffd14a}.trent-direct-details span{flex-basis:100%;color:#bfcabe}
@media(max-width:600px){.trent-direct-contacts .shell{width:calc(100% - 30px)}.trent-direct-buttons{display:grid;grid-template-columns:1fr;gap:9px}.trent-direct-buttons a{width:100%}.trent-direct-details{width:calc(100% - 30px)}}
"""

def atomic_write(path, value):
    fd, temp = tempfile.mkstemp(prefix=".trent-direct-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(value)
        os.chmod(temp, stat.S_IMODE(path.stat().st_mode))
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="/home/ubuntu/trent-deploy/www")
    parser.add_argument("--apply", action="store_true", help="Back up and apply changes")
    a = parser.parse_args()
    root = Path(a.root).resolve()
    if not root.is_dir() or not (root / "index.html").is_file():
        raise SystemExit("TRENT webroot not found: " + str(root))
    pages = sorted(root.rglob("index.html"))
    if len(pages) != 36:
        raise SystemExit("Expected 36 HTML pages; got " + str(len(pages)) + ". No changes made.")
    originals = {}
    updates = {}
    for path in pages:
        before = path.read_text(encoding="utf-8")
        original_photo = re.search(r'<div class="heroPhoto">[\s\S]*?</div>', before) if path == root / "index.html" else None
        after = patch_home(before) if path == root / "index.html" else direct_landing(before)
        if original_photo and original_photo.group(0) not in after:
            raise SystemExit("Approved hero image changed unexpectedly. Aborted.")
        if path == root / "index.html" and re.search(r'<form\b|id="modal"|data-open\b', after):
            raise SystemExit("Homepage still contains a lead form or form trigger. Aborted.")
        if path != root / "index.html" and not "trent-direct-contacts" in after:
            raise SystemExit("Missing contacts on landing page: " + str(path))
        if PHONE not in after or INSTA not in after or "Жумабаева, 109" not in after:
            raise SystemExit("Incomplete contact data: " + str(path))
        if before != after:
            originals[path] = before
            updates[path] = after
    css = root / "seo.css"
    if not css.is_file():
        raise SystemExit("Missing production seo.css; no changes made.")
    existing_css = css.read_text(encoding="utf-8")
    if "TRENT direct business contacts for every commercial landing page" not in existing_css:
        originals[css] = existing_css
        updates[css] = existing_css + "\n" + GLOBAL_STYLE
    print("Pages checked:", len(pages), "Files to change:", len(updates))
    print("Telephone:", PHONE, "| Instagram: @toogrouppaco | Address:", PLACE)
    if not a.apply:
        print("DRY RUN OK. Run again with --apply to publish.")
        return
    if not updates:
        print("Everything is already updated; no changes necessary.")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + str(os.getpid())
    backup = root.parent / "backups" / ("direct-contacts-" + stamp)
    for path in originals:
        location = backup / path.relative_to(root)
        location.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, location)
    for path, value in updates.items():
        atomic_write(path, value)
    print("SUCCESS. Updated", len(updates), "files. Backup:", backup)
    print("No web server restart is needed for static HTML/CSS changes.")
    print("Verify live: curl -fsSL https://trent.kz/ | grep -E 'toogrouppaco|wa.me/77710813553|Жумабаева'")

if __name__ == "__main__":
    main()
