#!/usr/bin/env python3
"""TRENT.KZ: safely add approved telephone +7 771 081 35 53 and WhatsApp to live production.
Dry run by default. --apply backs up and patches ONLY 36 HTML files and seo.css.
Does not touch Caddy, Docker, DNS, robots, sitemap or other websites.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import os
import re
import shutil
import stat
import tempfile

PHONE = "+7 771 081 35 53"
WA = "https://wa.me/77710813553"
TEL = "tel:+77710813553"
QUICK = (f'<aside class="rent-quick-contact" aria-label="Контакты TRENT.KZ">'
         f'<div class="shell"><a class="rent-phone" href="{TEL}">{PHONE}</a>'
         f'<div class="rent-quick-actions"><a class="rent-call" href="{TEL}">Позвонить ↗</a>'
         f'<a class="rent-whatsapp" href="{WA}" target="_blank" rel="noopener noreferrer">'
         'Написать в WhatsApp ↗</a></div></div></aside>')
FOOT_OLD = '<p>23 единицы · 15 позиций · 10 категорий</p></div>'
FOOT_NEW = (f'<p>23 единицы · 15 позиций · 10 категорий</p>'
            f'<p><a class="rent-footer-phone" href="{TEL}">{PHONE}</a></p>'
            f'<p><a class="rent-footer-wa" href="{WA}" target="_blank" rel="noopener noreferrer">'
            'Написать в WhatsApp ↗</a></p></div>')
MAIN_CSS = """
/* TRENT approved contact — preserve existing hero and typography */
.trent-header-contacts{display:flex;align-items:center;gap:11px;flex-shrink:0}
.trent-header-phone{font-size:12px;font-weight:800;color:#fff;white-space:nowrap}
.trent-header-wa{background:#ffbe13;color:#121715;font-size:12px;font-weight:800;border-radius:8px;padding:12px 14px;white-space:nowrap}
.trent-contact-section .trent-contact-number{display:inline-block;font-size:clamp(29px,3vw,41px);font-weight:800;letter-spacing:-.04em;color:#ffbc14;margin-top:8px;white-space:nowrap}
.trent-contact-section .trent-contact-region{margin:10px 0 0;font-size:12px;opacity:.8}
.trent-contact-actions{display:grid;gap:12px;min-width:0}
.trent-contact-actions .button{width:100%;text-align:center;min-height:54px}
.trent-contact-section .trent-contact-whatsapp{background:#ffbe13;color:#131715}
.trent-contact-section .trent-contact-call{background:#fff;color:#141815}
.trent-contact-section .trent-contact-request{background:#292e28;color:#fff;border:1px solid #777d71}
.trent-modal-caption{font-size:12px;line-height:1.5;color:#525a50;margin:7px 0 0}
@media(max-width:1520px){.trent-header-phone{display:none}}
@media(max-width:1280px){.trent-header-wa{padding:10px 11px;font-size:11px}}
@media(max-width:900px){.trent-header-contacts{margin-left:auto}}
@media(max-width:520px){
.trent-header-contacts{margin-left:auto}.trent-header-wa{padding:9px;font-size:10px}
.trent-bottom-contacts{display:grid!important;grid-template-columns:1fr 1fr 1fr;gap:7px}
.trent-bottom-contacts .button{min-height:41px;padding:10px 3px;font-size:11px!important;width:100%}
.trent-bottom-phone{background:#293029;color:#fff}
.trent-bottom-wa{background:#ffbf13;color:#121714}
.trent-contact-section .trent-contact-number{font-size:28px}
}
"""
SEO_CSS = """
/* TRENT.KZ phone and WhatsApp for commercial landing pages */
.rent-quick-contact{background:#fff7df;border-bottom:1px solid #e9d391;color:#171d18}
.rent-quick-contact .shell{display:flex;align-items:center;justify-content:space-between;gap:18px;padding-top:13px;padding-bottom:13px;flex-wrap:wrap}
.rent-quick-contact .rent-phone{font-size:21px;font-weight:800;white-space:nowrap}
.rent-quick-contact .rent-quick-actions{display:flex;gap:10px;flex-wrap:wrap}
.rent-quick-contact .rent-whatsapp{background:#ffbd13;color:#111817;padding:9px 17px;border-radius:8px;font-size:13px;font-weight:800}
.rent-quick-contact .rent-call{background:#252b24;color:#fff;padding:9px 17px;border-radius:8px;font-size:13px;font-weight:800}
.rent-footer-phone{font-size:17px;font-weight:800!important;color:#ffbd13}
.rent-footer-wa{font-size:12px;font-weight:800;color:#f7f5e4}
@media(max-width:600px){
.rent-quick-contact .shell{gap:9px;padding-top:10px;padding-bottom:10px}
.rent-quick-contact .rent-phone{font-size:19px}
.rent-quick-contact .rent-quick-actions{width:100%;display:grid;grid-template-columns:1fr 1fr}
.rent-quick-contact .rent-quick-actions>a{justify-content:center}
}
"""

def one(s, old, new, label):
    n = s.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected 1 exact original marker, got {n}; no files touched")
    return s.replace(old, new, 1)

def patch_main(s):
    hero_re = r'<section class="hero hero-approved"[\s\S]*?</section>'
    hero_before = re.search(hero_re, s)
    if not hero_before:
        raise RuntimeError("Approved homepage hero absent; refusing changes")
    hero_before = hero_before.group()
    s = one(s,
      '<button class="button small" type="button" data-open>Запросить расчёт ↗</button>',
      f'<div class="trent-header-contacts"><a class="trent-header-phone" href="{TEL}" aria-label="Позвонить TRENT.KZ: {PHONE}">{PHONE}</a>'
      f'<a class="trent-header-wa" href="{WA}" target="_blank" rel="noopener noreferrer" aria-label="Написать TRENT.KZ в WhatsApp">WhatsApp ↗</a></div>',
      "homepage header")
    pattern = r'<section class="section cta" id="contact">[\s\S]*?</section>'
    match = re.search(pattern, s)
    if not match:
        raise RuntimeError("Homepage contacts section not found")
    new_section = (f'<section class="section cta trent-contact-section" id="contact"><div class="wrap ctagrid">'
     '<div><span class="overline">Контакты TRENT.KZ</span><h2>Нужна спецтехника на объект?</h2>'
     '<p>Позвоните или напишите нам в WhatsApp. Укажите машину, место работ и сроки — рассчитаем условия аренды.</p>'
     f'<a class="trent-contact-number" href="{TEL}">{PHONE}</a>'
     '<p class="trent-contact-region">Петропавловск · Северо-Казахстанская область</p></div>'
     f'<div class="trent-contact-actions"><a class="button trent-contact-whatsapp" href="{WA}" target="_blank" rel="noopener noreferrer">Написать в WhatsApp ↗</a>'
     f'<a class="button trent-contact-call" href="{TEL}">Позвонить ↗</a>'
     '<button class="button trent-contact-request" data-open type="button">Заявка на аренду ↗</button></div></div></section>')
    s = s[:match.start()] + new_section + s[match.end():]
    s = one(s,
      '<div><strong>Подбор техники</strong><small>Выбирайте подходящие машины и уточняйте условия аренды под ваш объект.</small></div>',
      f'<div><strong>Контакты и заявки</strong><small><a href="{TEL}">{PHONE}</a></small>'
      f'<small><a href="{WA}" target="_blank" rel="noopener noreferrer">WhatsApp: написать менеджеру ↗</a></small>'
      '<small>Петропавловск и Северо-Казахстанская область</small></div>',
      "homepage footer")
    s = one(s,
      '<div class="bottomBar"><button class="button" type="button" data-open>Подобрать технику ↗</button></div>',
      f'<div class="bottomBar trent-bottom-contacts"><a class="button trent-bottom-phone" href="{TEL}">Позвонить</a>'
      f'<a class="button trent-bottom-wa" href="{WA}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
      '<button class="button" type="button" data-open>Заявка ↗</button></div>',
      "mobile sticky contact panel")
    s = one(s, "Укажите необходимую технику и место работ, затем скопируйте готовый запрос.",
      "Укажите технику и место работ — подготовим сообщение менеджеру в WhatsApp.", "modal intro")
    s = one(s, '<button type="submit" class="button">Скопировать заявку ↗</button>',
       '<button type="submit" class="button">Отправить в WhatsApp ↗</button>'
       '<p class="trent-modal-caption">Откроется WhatsApp с заполненной заявкой. Для отправки нажмите «Отправить» в WhatsApp.</p>',
       "modal button")
    # Replace only the exact old submit listener ending at its own script close.
    start_marker = "document.querySelector('#request').addEventListener('submit',async e=>"
    i = s.find(start_marker)
    if i < 0:
        raise RuntimeError("Old copy-only submit listener missing; refusing to guess")
    end = s.find("\n</script>", i)
    if end < 0:
        raise RuntimeError("Submit script boundary missing")
    old = s[i:end]
    if "navigator.clipboard.writeText" not in old:
        raise RuntimeError("Submit listener no longer copy-only; refusing overwrite")
    handler = """document.querySelector('#request').addEventListener('submit',e=>{e.preventDefault();const v=id=>document.getElementById(id).value.trim();const request=['Заявка на аренду TRENT.KZ','Техника: '+v('formMachine'),'Место работ: '+v('formPlace'),'Период: '+(v('formPeriod')||'уточнить'),'Задача: '+(v('formTask')||'уточнить'),'Контакт клиента: '+(v('formPhone')||'не указан')].join('\\n');const st=document.querySelector('#formStatus');st.textContent='Открываем WhatsApp с подготовленной заявкой. Нажмите «Отправить» в самом WhatsApp.';const link='https://wa.me/77710813553?text='+encodeURIComponent(request);const tab=window.open(link,'_blank');if(tab){tab.opener=null}else{window.location.assign(link)}});"""
    s = s[:i] + handler + s[end:]
    s = one(s, "</head><body>", "<style>" + MAIN_CSS + "</style></head><body>", "homepage css")
    hero_after = re.search(hero_re, s)
    if not hero_after or hero_after.group() != hero_before:
        raise RuntimeError("Homepage hero changed; aborting")
    return s

def patch_secondary(s):
    s = one(s, "</header>", "</header>" + QUICK, "secondary header")
    s = one(s, FOOT_OLD, FOOT_NEW, "secondary footer")
    return s

def patch_org(s):
    # Add only where a genuine Organization schema already exists, retaining URL/canonical/geo.
    search = '"name":"TRENT.KZ","url":"https://trent.kz/"'
    if s.count(search) > 2 or s.count(search) < 1:
        raise RuntimeError(f"Unexpected production JSON-LD Organization count {s.count(search)}")
    return s.replace(search, '"name":"TRENT.KZ","telephone":"+77710813553","url":"https://trent.kz/"', 1)

def validate_page(s, page, home):
    if TEL not in s or WA not in s or PHONE not in s:
        raise RuntimeError(f"Missing contact links: {page}")
    if home and ("window.open(link,'_blank')" not in s or "Скопировать заявку" in s):
        raise RuntimeError(f"Homepage still copy-only: {page}")
    if not home and 'class="rent-quick-contact"' not in s:
        raise RuntimeError(f"Landing page lacks contact strip: {page}")
    if 'name="robots" content="noindex' in s or "modulnydom.github.io/trent-demo/" in s:
        raise RuntimeError(f"Non-production page detected: {page}")

def write_atomic(page, content):
    fd, tmp = tempfile.mkstemp(prefix=".trent-contact-", dir=page.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.chmod(tmp, stat.S_IMODE(page.stat().st_mode))
        os.replace(tmp, page)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="/home/ubuntu/trent-deploy/www")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    main_file = root / "index.html"
    css_file = root / "seo.css"
    if not main_file.is_file() or not css_file.is_file():
        raise SystemExit(f"TRENT production root or SEO stylesheet not found: {root}")
    pages = sorted(root.rglob("index.html"))
    if len(pages) != 36:
        raise SystemExit(f"Expected 36 production HTML pages, got {len(pages)}; stopped")
    root_html = main_file.read_text(encoding="utf-8")
    if "https://trent.kz/" not in root_html:
        raise SystemExit("Current root is not TRENT.KZ production")
    changes, already = [], 0
    for page in pages:
        original = page.read_text(encoding="utf-8")
        is_home = page == main_file
        if TEL in original:
            validate_page(original, page, is_home)
            already += 1
            continue
        edited = patch_main(original) if is_home else patch_secondary(original)
        edited = patch_org(edited)
        validate_page(edited, page, is_home)
        changes.append((page, edited))
    old_css = css_file.read_text(encoding="utf-8")
    if "TRENT.KZ phone and WhatsApp for commercial landing pages" not in old_css:
        changes.append((css_file, old_css + "\n" + SEO_CSS))
    print(f"Pages in production: {len(pages)}; new HTML edits: {len(changes) - int(any(p == css_file for p, _ in changes))}; already done: {already}")
    if not args.apply:
        print("DRY RUN — files unchanged. Add --apply after reviewing this output.")
        return
    if not changes:
        print("ALREADY DONE: all contacts present, no changes needed")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = root.parent / "backups" / ("trent-contact-" + stamp + "-" + str(os.getpid()))
    for file, _ in changes:
        dest = backup / file.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, dest)
    for file, new_content in changes:
        write_atomic(file, new_content)
    for page in pages:
        validate_page(page.read_text(encoding="utf-8"), page, page == main_file)
    print(f"SUCCESS: phone {PHONE} and WhatsApp linked on 36/36 live production pages")
    print("Backup:", backup)
    print("No Caddy/Docker restart needed. Check public HTTPS and a real WhatsApp draft manually.")

if __name__ == "__main__":
    main()
