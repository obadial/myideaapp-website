#!/usr/bin/env python3
"""Accueil : une adresse par langue (/, /en/, /es/), 2026-12-25.

Avant, une seule adresse portait les trois langues (3 titres h1, langue choisie en
JavaScript) : Google ne pouvait pas proposer l'accueil en anglais ou en espagnol.
Le gabarit à trois langues est `data/home_source.html` (rempli par build_home.py et
build_shell.py, clés data-i18n comprises) ; ce script écrit les trois pages.
À lancer après build_shell.py. Idempotent.
    python3 scripts/build_home_pages.py
"""
import datetime
import json
import re
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import build_lang_pages as LP  # noqa: E402
import site_shell  # noqa: E402

SITE, BASE, LANGS, HOME = LP.SITE, LP.BASE, LP.LANGS, site_shell.HOME


def jsonld(lang):
    apps = site_shell.ALL_APPS
    data = {"@context": "https://schema.org", "@graph": [
        site_shell.organization(lang),
        {"@type": "WebSite", "@id": BASE + "/#website", "name": "MyIdeApp", "url": BASE + "/", "inLanguage": list(LANGS),
         "publisher": {"@id": BASE + "/#organization"}},
        {"@type": "ItemList", "name": {"fr": "Les 21 apps de MyIdeApp : 13 apps et 8 jeux", "en": "All 21 MyIdeApp apps: 13 apps and 8 games",
                                       "es": "Las 21 apps de MyIdeApp: 13 apps y 8 juegos"}[lang],
         "numberOfItems": len(apps), "itemListElement": [
             {"@type": "ListItem", "position": i, "name": a["name"], "url": BASE + LP.url(a["slug"], lang)} for i, a in enumerate(apps, 1)]}]}
    return '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=2) + "\n  </script>"


def build(src, lang):
    s = LP.drop_other_blocks(src, lang)
    s = LP.translate(s, "accueil", lang)
    nav = site_shell.nav(lang, HOME)
    s = re.sub(r"<!-- shell:nav:start -->.*?<!-- shell:nav:end -->", lambda _: nav.lstrip("\n"), s, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda _: jsonld(lang), s, count=1, flags=re.S)
    s = re.sub(r'<html lang="[a-z]{2}"', f'<html lang="{lang}" data-lang-static', s, count=1)
    s = re.sub(r'(?:<link rel="canonical" href=")[^"]*">', lambda _: f'<link rel="canonical" href="{BASE}{HOME[lang]}">\n' + "\n".join(
        [f'  <link rel="alternate" hreflang="{l}" href="{BASE}{HOME[l]}">' for l in LANGS]
        + [f'  <link rel="alternate" hreflang="x-default" href="{BASE}{HOME["en"]}">']), s, count=1)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*"', lambda m: m.group(1) + BASE + HOME[lang] + '"', s, count=1)
    s = s.replace("/assets/og/studio-fr.jpg", f"/assets/og/studio-{lang}.jpg")
    if lang != "fr":
        s = re.sub(r'href="/([a-z]+)/" data-app-link="\1"', lambda m: f'href="/{lang}/{m.group(1)}/"', s)
    s = re.sub(r' data-app-link="[^"]*"', "", s)
    s = re.sub(r'\b(href|src)="(?!#|/|[a-z]+:)([^"]*)"', r'\1="/\2"', s)
    return s


def sitemap():
    p = SITE / "sitemap.xml"
    sm = re.sub(r"\n?  <!-- home:start -->.*?<!-- home:end -->\n?", "\n", p.read_text(encoding="utf-8"), flags=re.S)
    today = datetime.date.today().isoformat()
    rows = "\n".join(f"  <url>\n    <loc>{BASE}{HOME[l]}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n  </url>" for l in ("en", "es"))
    p.write_text(sm.replace("</urlset>", f"  <!-- home:start -->\n{rows}\n  <!-- home:end -->\n</urlset>"), encoding="utf-8")


def main():
    src = (SITE / "data/home_source.html").read_text(encoding="utf-8")
    for l in LANGS:
        (SITE / HOME[l].strip("/") / "index.html").write_text(build(src, l), encoding="utf-8")
    sitemap()
    print("accueil : 3 pages (/, /en/, /es/)")


if __name__ == "__main__":
    main()
