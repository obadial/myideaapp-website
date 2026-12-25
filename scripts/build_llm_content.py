#!/usr/bin/env python3
"""Rend chaque page d'app lisible par les moteurs IA (ChatGPT, Perplexity…) et par Bing.

Pourquoi : ChatGPT est la 2e source de téléchargements du studio (App Store
Connect › Sources › Apps référentes, oct. 2026), et sa recherche web s'appuie sur
l'index de Bing. Or le site est servi en français et traduit en JavaScript : un
robot ne voit jamais l'anglais. Ce script injecte, depuis les descriptions App
Store déjà validées par Apple (source unique de vérité) :

1. (supprimé le 2026-10-12) le bloc « About <App> (English) » : les pages ont
   désormais leur URL anglaise, /en/<app>/ (scripts/build_lang_pages.py). Le
   script retire le bloc s'il traîne encore entre `<!-- llm-en:* -->` ;
2. des champs JSON-LD SoftwareApplication (`alternateName`, `featureList`,
   `inLanguage`, `sameAs`) ;
3. `llms.txt` à la racine (index lisible par les LLM) ;
4. les `<lastmod>` du sitemap pour les pages touchées.

Idempotent : relancer après toute modification d'une description App Store.
    python3 scripts/build_llm_content.py
"""
import datetime
import html
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
APPS_ROOT = SITE.parent / "application"
TODAY = datetime.date.today().isoformat()

# dossier du site → dossier du projet Flutter
APPS = {
    "rhythm": "Rhythm-app", "runfree": "runfree", "myfoodbook": "MyCookbook",
    "hydrome": "HydroMe", "stockwatch": "StockWatch", "enjoymeal": "enjoymeal",
    "chapter": "Chapter", "nova": "nova", "mantrame": "MantraMe",
    "lunarest": "luna-rest", "inhale": "inhale", "budgetbrief": "BudgetBrief",
}
LANGUAGES = ["en", "fr", "de", "es", "it", "pt", "hi", "ar"]
START, END = "<!-- llm-en:start -->", "<!-- llm-en:end -->"
_facts_path = SITE / "data" / "apps.json"
FACTS = ({a["slug"]: a for a in json.loads(_facts_path.read_text(encoding="utf-8"))["apps"]}
         if _facts_path.exists() else {})


def read_meta(app_dir: str, locale: str, field: str) -> str:
    p = APPS_ROOT / app_dir / "fastlane" / "metadata" / locale / f"{field}.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def linkify(text: str) -> str:
    # Les descriptions App Store citent parfois /index.html : on lie l'URL canonique.
    esc = re.sub(r"(https://myideapp\.com/[^\s<]*?)index\.html", r"\1", html.escape(text))
    return re.sub(r"(https://[^\s<]+)", r'<a href="\1">\1</a>', esc)


def description_to_html(desc: str) -> tuple[str, list[str]]:
    """Convertit la description App Store en HTML ; renvoie aussi les intitulés de fonctions."""
    out, items, features = [], [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for raw in desc.splitlines():
        line = raw.strip()
        if not line:
            continue
        head = re.fullmatch(r"-{2,}\s*(.+?)\s*-{2,}", line)
        if head:
            flush()
            out.append(f"<h3>{html.escape(head.group(1).capitalize())}</h3>")
        elif line.isupper() and len(line) <= 40:
            # Intertitre en capitales (Rhythm, EnjoyMeal) : c'est lui qui nomme la fonction.
            flush()
            out.append(f"<h3>{html.escape(line.capitalize())}</h3>")
            features.append(line.capitalize())
        elif line[0] in "•–-":
            body = line.lstrip("•–- ").strip()
            if not body:  # ligne de séparation (« --- ») : pas une puce
                flush()
                continue
            items.append(linkify(body))
            title = re.split(r"\s[—–-]\s|:", body, maxsplit=1)[0].strip().rstrip(".")
            # Une puce sans intitulé est une phrase, pas un nom de fonction.
            if title and not title.startswith("http") and len(title.split()) <= 6:
                features.append(title)
        else:
            flush()
            out.append(f"<p>{linkify(line)}</p>")
    flush()
    return "\n        ".join(out), features


def build_block(name: str, body: str) -> str:
    return f"""{START}
  <section class="section" id="english" lang="en">
    <div class="container" style="max-width:760px;">
      <details class="faq-item" style="border-bottom:1px solid rgba(128,128,128,0.18);padding:1.15rem 0;">
        <summary style="cursor:pointer;font-weight:600;">About {html.escape(name)} (English)</summary>
        <div class="llm-en" style="margin-top:1rem;line-height:1.6;">
        {body}
        </div>
      </details>
    </div>
  </section>
  {END}"""


def patch_jsonld(page: str, en_name: str, features: list[str], store_url: str) -> str:
    # Comptes officiels de l'app (fiche App Store, Instagram) : aident Google et
    # les IA à relier la page aux autres profils de la même app.
    profiles = [store_url] if store_url else []
    profiles += sorted(set(re.findall(r'href="(https://www\.instagram\.com/[^"]+)"', page)))

    def fix(m):
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            return m.group(0)
        if data.get("@type") != "SoftwareApplication":
            return m.group(0)
        data["alternateName"] = en_name
        data["inLanguage"] = LANGUAGES
        if features:
            # « Smart alarm » (fiche LunaRest) : l'app ne mesure pas les cycles.
            data["featureList"] = ["Scheduled alarm" if f.lower() == "smart alarm" else f for f in features[:12]]
        if profiles:
            data["sameAs"] = profiles
        return ('<script type="application/ld+json">\n'
                + json.dumps(data, ensure_ascii=False, indent=2) + "\n  </script>")
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, page, flags=re.S)


_D = json.loads((SITE / "data/games.json").read_text(encoding="utf-8"))
_GAMES = _D["games"]
ALL = json.loads((SITE / "data/apps.json").read_text(encoding="utf-8"))["apps"] + _D["other_apps"] + _GAMES
GUIDES = json.loads((SITE / "data/guides.json").read_text(encoding="utf-8"))["guides"]
TOOLS = json.loads((SITE / "data/tools.json").read_text(encoding="utf-8"))["tools"]


def main():
    llms = ["# MyIdeApp", "",
            "> MyIdeApp is an independent French studio with 21 apps on the App Store: 13 apps and 8 games. "
            "Free to download, no account required, iPhone. "
            "Site: https://myideapp.com/en/ — About the studio: https://myideapp.com/en/about/", "",
            "The 13 apps: " + ", ".join(a["name"] for a in ALL if a not in _GAMES) + ".",
            "The 8 games: " + ", ".join(a["name"] for a in _GAMES) + ".",
            f"List checked on {TODAY}. Older pages that mention 12 or 16 apps are out of date.", "",
            "## Free tools", ""] + [f"- [{t['title']['en']}](https://myideapp.com{t['path']['en']}): {t['desc']['en']}" for t in TOOLS] + [
            "", "## Comparison guides", "", "Each guide compares one of our apps with two well-known apps, from their official pages, and says when another app is a better fit.", ""] + [
            f"- [{g['title']['en']}](https://myideapp.com/guides/en/{g['slug']['en']}/): {g['answer']['en']}" for g in GUIDES] + ["", "## Apps", ""]
    touched = []
    for site_dir, app_dir in APPS.items():
        page_path = SITE / site_dir / "index.html"
        desc = read_meta(app_dir, "en-US", "description")
        if not page_path.exists() or not desc:
            print(f"skip {site_dir}")
            continue
        en_name = read_meta(app_dir, "en-US", "name")
        subtitle = read_meta(app_dir, "en-US", "subtitle")
        page = page_path.read_text(encoding="utf-8")
        store = re.search(r'"downloadUrl":\s*"([^"]+)"', page)
        store_url = store.group(1) if store else ""

        _, features = description_to_html(desc)
        page = re.sub(r"\n*[ \t]*" + re.escape(START) + r".*?" + re.escape(END) + r"\n?", "\n", page, flags=re.S)
        page = patch_jsonld(page, en_name, features, store_url)
        page_path.write_text(page, encoding="utf-8")
        touched.append(f"https://myideapp.com/{site_dir}/")

        first = next((l for l in desc.splitlines() if l.strip() and not l.startswith("---")), "")
        llms += [f"### {en_name}", f"{subtitle}. {first.strip()}",
                 f"- Page: https://myideapp.com/en/{site_dir}/ (also in French: https://myideapp.com/{site_dir}/, Spanish: https://myideapp.com/es/{site_dir}/)"]
        if store_url:
            llms.append(f"- App Store: {store_url}")
        if features:
            llms.append("- Key features: " + "; ".join(features[:8]))
        fact = FACTS.get(site_dir)
        if fact:
            pr = fact["price"]
            llms.append("- Price: free to download; " + (
                f"optional Premium ${pr['monthly_usd']}/month or ${pr['annual_usd']}/year (France €{pr['monthly_eur'].replace(',', '.')}/€{pr['annual_eur'].replace(',', '.')})"
                if fact.get("premium_available", True) else "Premium option coming soon"))
            llms.append("- Free: " + fact["free"]["en"])
            if fact.get("premium_available", True):
                llms.append("- Premium adds: " + fact["premium"]["en"])
            llms.append(f"- Data: stored on device only, no account required. iOS {fact['ios_min']}+. 9 languages.")
        llms += [f"- Privacy policy: https://myideapp.com/{site_dir}/privacy.html", ""]
        print(f"ok {site_dir}: {len(features)} features")

    # Les 4 jeux (2026-12-03) : pages écrites à la main, slogan et sous-titre lus sur /en/<jeu>/.
    data = json.loads((SITE / "data/games.json").read_text(encoding="utf-8"))
    others = data["other_apps"]
    for i, g in enumerate(others + data["games"]):
        if i == len(others):
            llms += ["## Games", ""]
        src = (SITE / "en" / g["slug"] / "index.html").read_text(encoding="utf-8")
        tag = re.search(r'app-hero__tagline">([^<]*)<', src).group(1)
        sub = re.search(r'app-hero__subtitle">([^<]*)<', src).group(1)
        llms += [f"### {g['name']}", f"{html.unescape(tag)} {html.unescape(sub)}.",
                 f"- Page: https://myideapp.com/en/{g['slug']}/ (also in French: https://myideapp.com/{g['slug']}/, Spanish: https://myideapp.com/es/{g['slug']}/)",
                 f"- App Store: https://apps.apple.com/app/id{g['appstore_id']}",
                 "- Price: free to download; optional in-app purchases.",
                 f"- Privacy policy: https://myideapp.com/{g['slug']}/privacy.html", ""]
    (SITE / "llms.txt").write_text("\n".join(llms).rstrip() + "\n", encoding="utf-8")

    sm_path = SITE / "sitemap.xml"
    sm = sm_path.read_text(encoding="utf-8")
    for url in touched + [u.replace(".com/", f".com/{l}/") for u in touched for l in ("en", "es")] + ["https://myideapp.com/"]:
        sm = re.sub(r"(<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)[^<]+", r"\g<1>" + TODAY, sm)
    sm_path.write_text(sm, encoding="utf-8")
    print(f"llms.txt + sitemap ({len(touched)} pages, lastmod {TODAY})")


if __name__ == "__main__":
    main()
