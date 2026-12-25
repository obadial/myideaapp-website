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
    "mantrame": ("#FFC7DC", "#C93A16", "#143A2B"), "lunarest": ("#0D4344", "#FF9D5C", "#FFF8EF"),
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


def shot(slug, lang):
    """Première capture de l'app, dans la langue de l'aperçu quand elle existe."""
    d = SITE / "assets" / slug / "screenshots"
    for name in ({"fr": "fr-FR", "en": "en-US", "es": "es-ES"}[lang], lang, "en-US", "en"):
        files = sorted((d / name).glob("*.png"))
        if files:
            return files[0]
    raise SystemExit(f"{slug} : pas de capture")


def card(app, lang, sub):
    """Aperçu d'une app : icône, nom, ce qu'elle fait, et un vrai écran (2026-12-25)."""
    bg, primary, text = PALETTE[app["slug"]]
    glow = "#FFFFFF" if app["slug"] == "budgetbrief" else primary
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{(SITE / 'css/fonts.css').as_uri()}">
<style>
  html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
  body{{font-family:Inter,system-ui,sans-serif;background:{bg};color:{text};position:relative}}
  .glow{{position:absolute;inset:0;background:radial-gradient(circle at 80% 45%,{glow}66,transparent 46%)}}
  .left{{position:absolute;left:76px;top:70px;width:650px}}
  .icon{{width:148px;height:148px;border-radius:34px;box-shadow:0 18px 44px rgba(0,0,0,.28);display:block}}
  h1{{font-size:88px;line-height:1;margin:34px 0 20px;font-weight:800;letter-spacing:-.035em}}
  p{{font-size:42px;line-height:1.2;margin:0;font-weight:600;letter-spacing:-.01em}}
  .foot{{position:absolute;left:76px;bottom:48px;font-size:26px;font-weight:600;opacity:.75}}
  .phone{{position:absolute;right:92px;top:62px;width:310px;padding:11px;border-radius:52px;background:#0B0B0D;transform:rotate(6deg);box-shadow:0 34px 80px rgba(0,0,0,.42),0 0 0 2px #ffffff2b}}
  .phone img{{width:100%;display:block;border-radius:42px}}
</style></head><body><div class="glow"></div>
<div class="phone"><img src="{shot(app['slug'], lang).as_uri()}"></div>
<div class="left"><img class="icon" src="{icon(app['slug']).as_uri()}"><h1>{html.escape(app['name'])}</h1><p>{html.escape(sub)}</p></div>
<div class="foot">{html.escape(FOOT[lang])}</div></body></html>"""


KIND = {"guide": {"fr": "Comparatif", "en": "Comparison", "es": "Comparativa"},
        "tool": {"fr": "Outil gratuit, sans inscription", "en": "Free tool, no sign-up", "es": "Herramienta gratis, sin registro"}}


def page_card(kind, app, lang, title):
    """Aperçu d'un guide ou d'un outil : sa question en grand, aux couleurs du studio."""
    logo = (SITE / "assets/favicon.svg").read_text(encoding="utf-8")
    size = 76 if len(title) < 38 else 64 if len(title) < 62 else 54
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{(SITE / 'css/fonts.css').as_uri()}">
<style>
  html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
  body{{font-family:Raleway,system-ui,sans-serif;background:#0F4D3F;color:#F6F0E2;position:relative;font-feature-settings:"lnum"}}
  .kind{{position:absolute;left:76px;top:66px;font-size:28px;font-weight:700;background:#FF8A3D;color:#12261F;border-radius:99px;padding:10px 26px}}
  h1{{position:absolute;left:76px;top:0;bottom:0;width:690px;display:flex;align-items:center;margin:0;font-size:{size}px;line-height:1.1;font-weight:800;letter-spacing:-.02em}}
  .icon{{position:absolute;right:92px;top:165px;width:260px;height:260px;border-radius:60px;box-shadow:0 26px 70px rgba(0,0,0,.4);transform:rotate(6deg)}}
  .brand{{position:absolute;left:76px;bottom:44px;display:flex;align-items:center;gap:16px;font-size:30px;font-weight:800}}
  .brand svg{{width:52px;height:52px}}
</style></head><body><div class="kind">{html.escape(KIND[kind][lang])}</div><h1><span>{html.escape(title)}</span></h1>
<img class="icon" src="{icon(app).as_uri()}"><div class="brand">{logo}<span>MyIdeApp</span></div></body></html>"""


def studio_card(lang):
    l1, l2, foot = STUDIO[lang]
    logo = (SITE / "assets/favicon.svg").read_text(encoding="utf-8")
    icons = "".join(f'<img src="{icon(a["slug"]).as_uri()}">' for a in APPS + OTHERS + GAMES)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{(SITE / 'css/fonts.css').as_uri()}">
<style>
  html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
  body{{font-family:Raleway,system-ui,sans-serif;background:#F6F0E2;color:#0F4D3F;position:relative}}
  .glow{{position:absolute;inset:0;background:radial-gradient(circle at 88% 45%,#FF8A3D33,transparent 48%)}}
  .left{{position:absolute;left:80px;top:72px;width:500px}}
  .brand{{display:flex;align-items:center;gap:18px;font-size:40px;font-weight:800;letter-spacing:-.01em}}
  .brand svg{{width:68px;height:68px;border-radius:17px}}
  h1{{font-size:62px;line-height:1.06;margin:52px 0 0;font-weight:800;letter-spacing:-.02em}}
  h1 span{{color:#B4480B}}
  .foot{{position:absolute;left:80px;bottom:64px;font-size:26px;font-weight:700;color:#40564D}}
  .url{{position:absolute;left:80px;bottom:28px;font-size:22px;font-weight:600;color:#5F7268}}
  .grid{{position:absolute;right:56px;top:50%;transform:translateY(-50%) rotate(-5deg);display:grid;
        grid-template-columns:repeat(5,92px);gap:18px}}
  .grid img{{width:92px;height:92px;border-radius:21px;box-shadow:0 10px 26px rgba(31,27,46,.18);background:#fff}}
  .grid img:last-child{{display:none}}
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
    """Sous-titre des pages écrites à la main : la fin de leur <title> (« Nom : ce que c'est »)."""
    import re
    out = {}
    for g in OTHERS + GAMES:
        for lang in LANGS:
            f = SITE / ("" if lang == "fr" else lang) / g["slug"] / "index.html"
            t = html.unescape(re.search(r"<title>([^<]*)<", f.read_text(encoding="utf-8")).group(1))
            sub = re.split(r"\s*:\s*", t.replace(" | MyIdeApp", ""), maxsplit=1)[1]
            out[(g["slug"], lang)] = sub[0].upper() + sub[1:]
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
                shoot(card(app, lang, sub), f"{app['slug']}-{lang}", tmp)
        guides = json.loads((SITE / "data/guides.json").read_text(encoding="utf-8"))["guides"]
        tools = json.loads((SITE / "data/tools.json").read_text(encoding="utf-8"))["tools"]
        for lang in LANGS:
            for g in guides:
                shoot(page_card("guide", g["app"], lang, g["title"][lang]), f"guide-{g['app']}-{lang}", tmp)
            for t in tools:
                shoot(page_card("tool", t["app"], lang, t["title"][lang]), f"tool-{t['id']}-{lang}", tmp)
    print(f"{len(list(OUT.glob('*.jpg')))} images dans {OUT.relative_to(SITE)}/")


if __name__ == "__main__":
    main()
