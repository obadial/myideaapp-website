#!/usr/bin/env python3
"""Aperçu de partage des pages légales et d'aide de chaque app (titre, image).

Ces pages n'avaient pas d'aperçu (jeux, Furwell, support Nova) ou montraient l'image
du studio. Elles prennent l'image de leur app. Ne touche à aucun texte de la page.
À lancer après build_og.py, avant stamp_assets.py. Idempotent.
    python3 scripts/build_share.py
"""
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
BASE = "https://myideapp.com"
_G = json.loads((SITE / "data/games.json").read_text(encoding="utf-8"))
APPS = json.loads((SITE / "data/apps.json").read_text(encoding="utf-8"))["apps"] + _G["other_apps"] + _G["games"]


def main():
    n = 0
    for a in APPS:
        for p in sorted((SITE / a["slug"]).glob("*.html")):
            if p.name == "index.html":
                continue
            s = o = p.read_text(encoding="utf-8")
            img = f"{BASE}/assets/og/{a['slug']}-fr.jpg"
            title = re.search(r"<title[^>]*>([^<]*)</title>", s).group(1)
            tags = [("og:title", title), ("og:type", "website"), ("og:url", f"{BASE}/{a['slug']}/{p.name}"), ("og:image", img),
                    ("og:image:width", "1200"), ("og:image:height", "630")]
            s = re.sub(r'(<meta property="og:image" content=")[^"]*"', lambda m: m.group(1) + img + '"', s)
            add = "".join(f'\n  <meta property="{k}" content="{v}">' for k, v in tags if f'property="{k}"' not in s)
            if "twitter:card" not in s:
                add += '\n  <meta name="twitter:card" content="summary_large_image">'
            s = s.replace("</title>", "</title>" + add, 1)
            if s != o:
                p.write_text(s, encoding="utf-8")
                n += 1
    print(f"aperçus de partage : {n} pages complétées")


if __name__ == "__main__":
    main()
