#!/usr/bin/env python3
"""Ajoute une empreinte de version (?v=…) aux liens CSS et JS de toutes les pages.

Pourquoi (2026-10-12) : après une mise à jour, des visiteurs (et Lucas) voyaient
encore l'ancien menu « Apps / À propos » : le navigateur gardait l'ancien
js/i18n.js en cache. L'empreinte dépend du contenu du fichier : dès qu'il change,
l'adresse change et le navigateur télécharge la nouvelle version.

À lancer en dernier, après tous les autres scripts. Idempotent.
    python3 scripts/stamp_assets.py
"""
import hashlib
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
ASSETS = ["css/style.css", "css/fonts.css", "js/i18n.js", "js/main.js", "js/tools.js", "assets/favicon.svg"]


def og(path, _memo={}):
    if path not in _memo:
        _memo[path] = hashlib.sha1((SITE / path).read_bytes()).hexdigest()[:8]
    return _memo[path]


def main():
    stamps = {a: hashlib.sha1((SITE / a).read_bytes()).hexdigest()[:8] for a in ASSETS}
    pattern = re.compile(r'((?:href|src)="(?:\.\./|/)*(' + "|".join(re.escape(a) for a in ASSETS) + r'))(?:\?v=[0-9a-f]+)?"')
    changed = 0
    for page in SITE.rglob("*.html"):
        if {"scripts", "docs", ".git", "data"} & set(page.relative_to(SITE).parts):
            continue
        s = page.read_text(encoding="utf-8")
        t = pattern.sub(lambda m: f'{m.group(1)}?v={stamps[m.group(2)]}"', s)
        # Google n'accepte pas toujours le SVG : PNG 96 px et icône d'écran d'accueil en plus.
        if "favicon-96.png" not in t:
            t = re.sub(r'([ \t]*)(<link rel="icon" type="image/svg\+xml"[^>]*>)',
                       r'\1\2\n\1<link rel="icon" type="image/png" sizes="96x96" href="/assets/favicon-96.png">\n\1<link rel="apple-touch-icon" href="/apple-touch-icon.png">', t, count=1)
        # Aperçus de partage : l'empreinte force WhatsApp, iMessage… à reprendre la nouvelle image.
        t = re.sub(r'(https://myideapp\.com/(assets/og/[a-z0-9-]+\.jpg))(?:\?v=[0-9a-f]+)?"', lambda m: f'{m.group(1)}?v={og(m.group(2))}"', t)
        if t != s:
            page.write_text(t, encoding="utf-8")
            changed += 1
    print(f"empreintes posées ({', '.join(f'{a}={h}' for a, h in stamps.items())}) sur {changed} pages modifiées")


if __name__ == "__main__":
    main()
