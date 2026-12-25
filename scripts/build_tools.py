#!/usr/bin/env python3
"""Outils gratuits (/outils/, /en/tools/, /es/herramientas/), 2026-12-25.

Pourquoi : les pages d'app ne répondent qu'à ceux qui connaissent déjà le nom de
l'app. Ces pages répondent à de vraies recherches (budget par jour, cohérence
cardiaque, allure de course, message de soutien) et servent tout de suite.
Sources : data/tools.json, data/messages.json (phrases de MantraMe). Calculs : js/tools.js.
Met aussi à jour le bloc `tools` du sitemap. Idempotent.
    python3 scripts/build_tools.py
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_guides as G  # noqa: E402
import site_shell  # noqa: E402

SITE, BASE, LANGS, e = G.SITE, G.BASE, G.LANGS, G.e
D = json.loads((SITE / "data/tools.json").read_text(encoding="utf-8"))
MESSAGES = json.loads((SITE / "data/messages.json").read_text(encoding="utf-8"))
UI = D["ui"]

L = {
    "left": {"fr": "Ce qu'il te reste", "en": "Money you have left", "es": "Lo que te queda"},
    "bills": {"fr": "Factures à venir", "en": "Bills still to come", "es": "Facturas pendientes"},
    "date": {"fr": "Date de ta paie", "en": "Next payday", "es": "Próximo día de cobro"},
    "dist": {"fr": "Distance", "en": "Distance", "es": "Distancia"}, "unit": {"fr": "Unité", "en": "Unit", "es": "Unidad"},
    "h": {"fr": "Heures", "en": "Hours", "es": "Horas"}, "m": {"fr": "Minutes", "en": "Minutes", "es": "Minutos"},
    "s": {"fr": "Secondes", "en": "Seconds", "es": "Segundos"},
    "same": {"fr": "À la même allure", "en": "At the same pace", "es": "Al mismo ritmo"},
    "time": {"fr": "Temps", "en": "Time", "es": "Tiempo"},
    "pace": {"fr": "Rythme", "en": "Pace", "es": "Ritmo"}, "min": {"fr": "Durée", "en": "Length", "es": "Duración"},
    "sec": {"fr": "secondes", "en": "seconds", "es": "segundos"},
}
MSG = {
    "budget": {
        "fr": {"fill": "Remplis ce qu'il te reste et la date de ta paie.", "date": "Choisis une date après aujourd'hui.", "short": "Tes factures dépassent ce qu'il te reste avant ta paie.", "ok": "par jour pendant {d} jours. Il te reste {r} une fois les factures payées.", "one": "pour aujourd'hui : ta paie arrive demain."},
        "en": {"fill": "Fill in what you have left and your payday.", "date": "Pick a date after today.", "short": "Your bills are higher than what you have left before payday.", "ok": "a day for {d} days. You have {r} left once the bills are paid.", "one": "for today: payday is tomorrow."},
        "es": {"fill": "Escribe lo que te queda y tu día de cobro.", "date": "Elige una fecha posterior a hoy.", "short": "Tus facturas superan lo que te queda antes de cobrar.", "ok": "al día durante {d} días. Te quedan {r} una vez pagadas las facturas.", "one": "para hoy: mañana cobras."}},
    "pace": {
        "fr": {"fill": "Entre une distance et un temps.", "half": "Semi-marathon", "full": "Marathon"},
        "en": {"fill": "Enter a distance and a time.", "half": "Half marathon", "full": "Marathon"},
        "es": {"fill": "Escribe una distancia y un tiempo.", "half": "Media maratón", "full": "Maratón"}},
    "breath": {
        "fr": {"start": "Commencer", "stop": "Arrêter", "in": "Inspire", "out": "Expire", "ready": "Prêt ?", "done": "C'est fini"},
        "en": {"start": "Start", "stop": "Stop", "in": "Breathe in", "out": "Breathe out", "ready": "Ready?", "done": "All done"},
        "es": {"start": "Empezar", "stop": "Parar", "in": "Inspira", "out": "Espira", "ready": "¿Listo?", "done": "Ya está"}},
    "words": {
        "fr": {"copy": "Copier", "copied": "Copié", "fail": "Sélectionne le texte pour le copier"},
        "en": {"copy": "Copy", "copied": "Copied", "fail": "Select the text to copy it"},
        "es": {"copy": "Copiar", "copied": "Copiado", "fail": "Selecciona el texto para copiarlo"}},
}
OUT = '        <p class="tool__out" id="tool-out" aria-live="polite"></p>'


def field(fid, label, value, extra='type="text" inputmode="decimal"'):
    return f'          <label for="{fid}">{e(label)}<input id="{fid}" {extra} value="{value}" autocomplete="off"></label>'


def select(fid, label, options):
    opts = "".join(f'<option value="{v}">{e(t)}</option>' for v, t in options)
    return f'          <label for="{fid}">{e(label)}<select id="{fid}">{opts}</select></label>'


def widget(tid, l):
    if tid == "words":
        return "\n".join(
            f'      <h2>{e(g["title"][l])}</h2>\n      <ul class="words">\n' + "\n".join(
                f'        <li><span>{e(m[l])}</span><button type="button">{e(MSG["words"][l]["copy"])}</button></li>' for m in g["items"])
            + "\n      </ul>" for g in MESSAGES)
    if tid == "budget":
        body = [field("b-left", L["left"][l], "600"), field("b-bills", L["bills"][l], "150"), field("b-date", L["date"][l], "", 'type="date"')]
        return '        <div class="tool__grid">\n' + "\n".join(body) + "\n        </div>\n" + OUT
    if tid == "pace":
        units = [("mi", "mi"), ("km", "km")] if l == "en" else [("km", "km"), ("mi", "mi")]
        body = [field("p-dist", L["dist"][l], "3.1" if l == "en" else "5"), select("p-unit", L["unit"][l], units),
                field("p-h", L["h"][l], "0"), field("p-m", L["m"][l], "30"), field("p-s", L["s"][l], "0")]
        return ('        <div class="tool__grid">\n' + "\n".join(body) + "\n        </div>\n" + OUT
                + f'\n        <table class="guide-table" style="min-width:0"><thead><tr><th scope="col">{e(L["same"][l])}</th><th scope="col">{e(L["time"][l])}</th></tr></thead><tbody id="p-rows"></tbody></table>')
    m = MSG["breath"][l]
    return (f'''        <div class="breath">
          <div class="breath__box"><div class="breath__ball" id="br-ball"></div><span class="breath__word" id="br-word">{e(m["ready"])}</span></div>
          <button type="button" id="br-go">{e(m["start"])}</button>
        </div>
        <div class="tool__grid" style="margin-top:1.25rem">
''' + select("br-pace", L["pace"][l], [("5-5", f"5 + 5 {L['sec'][l]}"), ("4-6", f"4 + 6 {L['sec'][l]}")]) + "\n"
            + select("br-min", L["min"][l], [(3, "3 min"), (1, "1 min"), (5, "5 min")]) + "\n        </div>")


def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(items, 1)]}


def finish(page):
    return page.replace('<meta property="og:type" content="article">', '<meta property="og:type" content="website">', 1)


def tool_page(t, l):
    app = G.APPS[t["app"]]
    urls = {x: BASE + t["path"][x] for x in LANGS}
    hub = site_shell.TOOLS_PAGE[l]
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": t["title"][l], "description": t["desc"][l], "url": urls[l],
           "inLanguage": l, "isAccessibleForFree": True, "publisher": {"@id": BASE + "/#organization"}},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": f["q"][l], "acceptedAnswer": {"@type": "Answer", "text": f["a"][l]}} for f in t["faq"]]},
          crumbs_ld([("MyIdeApp", BASE + site_shell.HOME[l]), (D["hub"]["title"][l], BASE + hub), (t["title"][l], urls[l])])]
    how = "\n".join(f"          <li>{e(x)}</li>" for x in t["how"][l])
    faq = "\n".join(f'        <details class="faq-item"><summary>{e(f["q"][l])}</summary><p>{e(f["a"][l])}</p></details>' for f in t["faq"])
    more = "\n".join(f'          <a class="guide-card" href="{o["path"][l]}"><span class="guide-card__title">{e(o["title"][l])}</span></a>' for o in D["tools"] if o is not t)
    cls = "" if t["id"] == "words" else ' class="tool"'
    msg = e(json.dumps(MSG[t["id"]][l], ensure_ascii=False))
    head = finish(G.head(l, t["seo"][l], t["desc"][l], urls[l], urls, "studio", ld)).replace(f"/assets/og/studio-{l}.jpg", f"/assets/og/tool-{t['id']}-{l}.jpg")
    return head + "\n" + G.nav(l, urls, None) + f"""
  <main class="guide">
    <div class="container guide__container">
      <nav class="guide__crumbs" aria-label="breadcrumb"><a href="{site_shell.HOME[l]}">MyIdeApp</a> › <a href="{hub}">{e(D['hub']['title'][l])}</a></nav>
      <h1 class="guide__title">{e(t['title'][l])}</h1>
      <p class="guide__by">{e(t['desc'][l])}</p>

      <section{cls} data-tool="{t['id']}" data-msg="{msg}">
{widget(t['id'], l)}
      </section>

      <section>
        <h2>{e(UI['how'][l])}</h2>
        <ul class="guide__list">
{how}
        </ul>
      </section>

      <section class="guide__answer">
        <h2>{e(UI['app'][l])}</h2>
        <p>{e(t['pitch'][l])}</p>
        <p class="guide__cta">
          <a class="btn-store" href="{G.store_url(t['app'])}">{e(G.UI['cta'][l].format(app=app['name']))}</a>
          <a class="guide__more" href="{G.app_path(t['app'], l)}">{e(G.UI['more'][l].format(app=app['name']))} →</a>
        </p>
      </section>

      <section class="faq">
        <h2>{e(UI['faq'][l])}</h2>
{faq}
      </section>

      <section>
        <h2>{e(D['hub']['title'][l])}</h2>
        <div class="guide-grid">
{more}
        </div>
      </section>
    </div>
  </main>
""" + G.footer(l).replace("</body>", '  <script src="/js/tools.js"></script>\n</body>')


def hub_page(l):
    urls = {x: BASE + site_shell.TOOLS_PAGE[x] for x in LANGS}
    h = D["hub"]
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": h["title"][l], "url": urls[l], "inLanguage": l},
          crumbs_ld([("MyIdeApp", BASE + site_shell.HOME[l]), (h["title"][l], urls[l])])]
    cards = "\n".join(f'          <a class="guide-card" href="{t["path"][l]}"><span class="guide-card__title">{e(t["title"][l])}</span>'
                      f'<span class="guide-card__desc">{e(t["desc"][l])}</span></a>' for t in D["tools"])
    return finish(G.head(l, h["title"][l], h["intro"][l], urls[l], urls, "studio", ld)) + "\n" + G.nav(l, urls, None) + f"""
  <main class="guide">
    <div class="container guide__container">
      <h1 class="guide__title">{e(h['title'][l])}</h1>
      <p class="guide__by">{e(h['intro'][l])}</p>
      <div class="guide-grid">
{cards}
      </div>
    </div>
  </main>
""" + G.footer(l)


def sitemap(urls):
    p = SITE / "sitemap.xml"
    sm = re.sub(r"\n?  <!-- tools:start -->.*?<!-- tools:end -->\n?", "\n", p.read_text(encoding="utf-8"), flags=re.S)
    today = datetime.date.today().isoformat()
    rows = "\n".join(f"  <url>\n    <loc>{BASE}{u}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>" for u in urls)
    p.write_text(sm.replace("</urlset>", f"  <!-- tools:start -->\n{rows}\n  <!-- tools:end -->\n</urlset>"), encoding="utf-8")


def main():
    urls = []
    for l in LANGS:
        for path, content in [(site_shell.TOOLS_PAGE[l], hub_page(l))] + [(t["path"][l], tool_page(t, l)) for t in D["tools"]]:
            out = SITE / path.strip("/") / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(content, encoding="utf-8")
            urls.append(path)
    sitemap(urls)
    print(f"{len(urls)} pages d'outils")


if __name__ == "__main__":
    main()
