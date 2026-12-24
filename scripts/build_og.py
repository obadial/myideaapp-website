#!/usr/bin/env python3
"""Images de partage (og:image) : une par app et par langue, 1200×630.

Jusqu'au 2026-10-12, les 64 pages partageaient assets/og-studio.png : un lien
vers Rhythm envoyé dans une messagerie ou cité par une IA montrait le logo du
studio. Ce script compose, pour chaque app et chaque langue, une image avec
l'icône, le nom et le sous-titre traduit (clé `<slug>_subtitle` de js/i18n.js),
la rend avec Chrome sans interface puis la convertit en JPEG (sips).

Sortie : assets/og/<slug>-<lang>.jpg. Les pages y sont branchées par
scripts/build_lang_pages.py.
    python3 scripts/build_og.py
"""
import html
import json
import subprocess
import tempfile
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
APPS = json.loads((SITE / "data/apps.json").read_text(encoding="utf-8"))["apps"]
GAMES = json.loads((SITE / "data/games.json").read_text(encoding="utf-8"))["games"]
LANGS = ("fr", "en", "es")


def icon(slug):
    big = SITE / "assets" / slug / "icon.png"
    return big if big.exists() else SITE / "assets" / slug / "icon-192.png"


OUT = SITE / "assets/og"

# fond, couleur principale, texte : reprises des thèmes de style.css
PALETTE = {
    "rhythm": ("#FDFAF8", "#C96B8A", "#2D1B24"), "runfree": ("#0D1117", "#FF6B35", "#F0F4F8"),
    "myfoodbook": ("#FDF6F0", "#BF4E36", "#2B2320"), "hydrome": ("#F7FEFF", "#29B6F6", "#1A3A4A"),
    "stockwatch": ("#0D1117", "#16A34A", "#F0F6FC"), "enjoymeal": ("#FAFAF8", "#FF6B35", "#2D2D2D"),
    "chapter": ("#4F0D2F", "#FF5F45", "#FFFFFF"), "nova": ("#12123A", "#FF8F75", "#FFFFFF"),
    "mantrame": ("#FDFAF5", "#7C9B7C", "#2D3A2D"), "lunarest": ("#0D4344", "#FF9D5C", "#FFF8EF"),
    "inhale": ("#F4F7FC", "#6B8FB8", "#1B2A3F"), "budgetbrief": ("#FFD23F", "#2A1A3E", "#2A1A3E"),
}
OTHERS = json.loads((SITE / "data/games.json").read_text(encoding="utf-8"))["other_apps"]
PALETTE.update({g["slug"]: tuple(g["palette"]) for g in OTHERS + GAMES})

# Image de partage du studio (accueil, catalogue, À propos, guides, pages légales…).
# Refaite le 2026-12-03 : l'ancienne assets/og-studio.png datait de juin (fond sombre,
# police système, 10 apps listées) et ne suivait plus la charte claire du site.
STUDIO = {
    "fr": ("Des apps simples.", "Tes données restent chez toi.", "13 apps · 8 jeux · gratuites sur l'App Store"),
    "en": ("Simple apps.", "Your data stays with you.", "13 apps · 8 games · free on the App Store"),
    "es": ("Apps sencillas.", "Tus datos se quedan contigo.", "13 apps · 8 juegos · gratis en la App Store"),
}
FOOT = {"fr": "Gratuit sur l'App Store · myideapp.com", "en": "Free on the App Store · myideapp.com",
        "es": "Gratis en la App Store · myideapp.com"}


def translations():
    src = (SITE / "js/i18n.js").read_text(encoding="utf-8")
    js = src + "\nprocess.stdout.write(JSON.stringify(TRANSLATIONS));"
    return json.loads(subprocess.check_output(["node", "-e", js], text=True))


def card(app, lang, sub):
    bg, primary, text = PALETTE[app["slug"]]
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{(SITE / 'css/fonts.css').as_uri()}">
<style>
  html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
  body{{font-family:Inter,system-ui,sans-serif;background:{bg};color:{text};position:relative}}
  .glow{{position:absolute;inset:0;background:radial-gradient(circle at 85% 20%,{primary}55,transparent 55%),
        radial-gradient(circle at 10% 100%,{primary}33,transparent 50%)}}
  .wrap{{position:relative;display:flex;align-items:center;gap:64px;height:100%;padding:0 96px;box-sizing:border-box}}
  img{{width:240px;height:240px;border-radius:54px;box-shadow:0 24px 60px rgba(0,0,0,.28);flex:none}}
  h1{{font-size:92px;line-height:1;margin:0 0 22px;font-weight:800;letter-spacing:-.03em}}
  p{{font-size:40px;line-height:1.25;margin:0;font-weight:600;color:{primary}}}
  .foot{{position:absolute;left:96px;bottom:48px;font-size:26px;font-weight:600;opacity:.7}}
</style></head><body><div class="glow"></div>
<div class="wrap"><img src="{icon(app['slug']).as_uri()}">
<div><h1>{html.escape(app['name'])}</h1><p>{html.escape(sub)}</p></div></div>
<div class="foot">{html.escape(FOOT[lang])}</div></body></html>"""


def studio_card(lang):
    l1, l2, foot = STUDIO[lang]
    logo = (SITE / "assets/favicon.svg").read_text(encoding="utf-8")
    icons = "".join(f'<img src="{icon(a["slug"]).as_uri()}">' for a in APPS + OTHERS + GAMES)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{(SITE / 'css/fonts.css').as_uri()}">
<style>
  html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
  body{{font-family:Raleway,system-ui,sans-serif;background:#F6F6FA;color:#1F1B2E;position:relative}}
  .glow{{position:absolute;inset:0;background:radial-gradient(circle at 92% 8%,#C96B8A40,transparent 42%),
        radial-gradient(circle at 70% 105%,#6B8DE340,transparent 45%),radial-gradient(circle at 0% 0%,#9B7FE826,transparent 40%)}}
  .left{{position:absolute;left:80px;top:72px;width:560px}}
  .brand{{display:flex;align-items:center;gap:18px;font-size:40px;font-weight:800;letter-spacing:-.01em}}
  .brand svg{{width:68px;height:68px;border-radius:17px;box-shadow:0 10px 30px rgba(107,91,214,.3)}}
  h1{{font-size:68px;line-height:1.06;margin:58px 0 0;font-weight:800;letter-spacing:-.02em}}
  h1 span{{background:linear-gradient(90deg,#C96B8A,#9B7FE8 55%,#6B8DE3);-webkit-background-clip:text;background-clip:text;color:transparent}}
  .foot{{position:absolute;left:80px;bottom:64px;font-size:26px;font-weight:700;color:#5B5670}}
  .url{{position:absolute;left:80px;bottom:28px;font-size:22px;font-weight:600;color:#8A86A0}}
  .grid{{position:absolute;right:72px;top:50%;transform:translateY(-50%) rotate(-6deg);display:grid;
        grid-template-columns:repeat(5,84px);gap:20px}}
  .grid img{{width:84px;height:84px;border-radius:19px;box-shadow:0 10px 26px rgba(31,27,46,.18);background:#fff}}
</style></head><body><div class="glow"></div>
<div class="left"><div class="brand">{logo}<span>MyIdeApp</span></div>
<h1>{html.escape(l1)}<br><span>{html.escape(l2)}</span></h1></div>
<div class="grid">{icons}</div>
<div class="foot">{html.escape(foot)}</div><div class="url">myideapp.com</div></body></html>"""


def shoot(page_html, name, tmp):
    page = Path(tmp) / f"{name}.html"
    page.write_text(page_html, encoding="utf-8")
    png = Path(tmp) / f"{name}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--allow-file-access-from-files", "--virtual-time-budget=2000",
                    "--window-size=1200,630", f"--screenshot={png}", page.as_uri()],
                   check=True, capture_output=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85",
                    str(png), "--out", str(OUT / f"{name}.jpg")], check=True, capture_output=True)


def game_subtitles():
    """Sous-titre des jeux : le slogan de leur page (FR, /en/, /es/), écrite à la main."""
    import re
    out = {}
    for g in OTHERS + GAMES:
        for lang in LANGS:
            f = SITE / ("" if lang == "fr" else lang) / g["slug"] / "index.html"
            m = re.search(r'app-hero__tagline">([^<]*)<', f.read_text(encoding="utf-8"))
            out[(g["slug"], lang)] = html.unescape(m.group(1)).rstrip(".")
    return out


def main():
    T = translations()
    OUT.mkdir(exist_ok=True)
    GS = game_subtitles()
    with tempfile.TemporaryDirectory() as tmp:
        for lang in LANGS:
            shoot(studio_card(lang), f"studio-{lang}", tmp)
        for g in OTHERS + GAMES:
            for lang in LANGS:
                shoot(card(g, lang, GS[(g["slug"], lang)]), f"{g['slug']}-{lang}", tmp)
        for app in APPS:
            for lang in LANGS:
                sub = T[lang].get(app["slug"] + "_subtitle") or T["en"][app["slug"] + "_subtitle"]
                page = Path(tmp) / f"{app['slug']}-{lang}.html"
                page.write_text(card(app, lang, sub), encoding="utf-8")
                png = Path(tmp) / f"{app['slug']}-{lang}.png"
                subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                                "--allow-file-access-from-files", "--virtual-time-budget=2000",
                                "--window-size=1200,630", f"--screenshot={png}", page.as_uri()],
                               check=True, capture_output=True)
                jpg = OUT / f"{app['slug']}-{lang}.jpg"
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                                str(png), "--out", str(jpg)], check=True, capture_output=True)
    print(f"{(len(APPS) + len(GAMES) + 1) * len(LANGS)} images dans {OUT.relative_to(SITE)}/")


if __name__ == "__main__":
    main()
