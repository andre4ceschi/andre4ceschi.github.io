#!/usr/bin/env python3
"""Build www.andre4ceschi.com (English at /, Italian at /it/) from content/site.json,
the export of the Notion page "Sito andre4ceschi.com".

Usage: python3 build.py [--out _site] [--today YYYY-MM-DD]
No external dependencies.
"""
import argparse
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOMAIN = "www.andre4ceschi.com"
NAME = "Andrea Ceschi"
LANGS = ("en", "it")
SHORT_TAGLINE = "Professor of Work Psychology at UNIVR"

T = {
    "en": {
        "tagline": "Associate Professor of Work and Organizational Psychology, University of Verona",
        "legal": "Personal website, not an official website of the University of Verona",
        "dept": "Department of Human Sciences, University of Verona",
        "news": "News", "upcoming": "Upcoming", "role": "Role",
        "levels": {"European": "European projects", "National": "National projects", "Regional": "Regional projects"},
        "status": {"Ongoing": "Ongoing", "Completed": "Completed"},
        "months": ["January", "February", "March", "April", "May", "June", "July", "August",
                   "September", "October", "November", "December"],
        "notfound": "Page not found", "gohome": "Go to the home page", "switch": "Italiano",
        "toc": "On this page", "affil": "Affiliations", "explore": "Explore", "profiles": "Profiles",
    },
    "it": {
        "tagline": "Professore associato di Psicologia del lavoro e delle organizzazioni, Università di Verona",
        "legal": "Sito personale, non è un sito ufficiale dell'Università di Verona",
        "dept": "Dipartimento di Scienze Umane, Università di Verona",
        "news": "Novità", "upcoming": "Prossimamente", "role": "Ruolo",
        "levels": {"European": "Progetti europei", "National": "Progetti nazionali", "Regional": "Progetti regionali"},
        "status": {"Ongoing": "In corso", "Completed": "Concluso"},
        "months": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                   "settembre", "ottobre", "novembre", "dicembre"],
        "notfound": "Pagina non trovata", "gohome": "Vai alla home", "switch": "English",
        "toc": "In questa pagina", "affil": "Affiliazioni", "explore": "Esplora", "profiles": "Profili",
    },
}


# ---------- tiny markdown ----------

def _fmt(s):
    s = html.escape(s, quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def inline(text):
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)\s]+)\)", text):
        out.append(_fmt(text[pos:m.start()]))
        url = m.group(2)
        ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
        out.append(f'<a href="{html.escape(url, quote=True)}"{ext}>{_fmt(m.group(1))}</a>')
        pos = m.end()
    out.append(_fmt(text[pos:]))
    return "".join(out)


def slugify(text):
    t = re.sub(r"<[^>]+>", "", text).lower()
    t = re.sub(r"[^a-z0-9\u00c0-\u017f]+", "-", t).strip("-")
    return t or "section"


WHEN = re.compile(r"^((?:\d{4}|dal \d{4}|from \d{4}|since \d{4})[^:]{0,24}):\s+(.+)$", re.I)


def list_html(lines):
    items = [l[2:].strip() for l in lines]
    if len(items) >= 2 and all(WHEN.match(i) for i in items):
        rows = "".join(f'<li><span class="when">{_fmt(WHEN.match(i).group(1))}</span>'
                       f'<span class="what">{inline(WHEN.match(i).group(2))}</span></li>' for i in items)
        return f'<ul class="timeline">{rows}</ul>'
    return "<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"


def markdown(md):
    """Return (h1, lead, body). The first '# ' heading is the page title; the
    first one-line paragraph before any other heading is the lead."""
    blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", md.strip()) if b.strip()]
    h1, lead, parts = None, None, []
    for b in blocks:
        if b.startswith("# ") and h1 is None and not parts:
            h1 = b[2:].strip()
            continue
        if (lead is None and not parts and "\n" not in b and not b.startswith(("#", "- "))):
            lead = inline(b)
            continue
        if b.startswith("## "):
            t = inline(b[3:].strip())
            parts.append(f'<h2 id="{slugify(t)}">{t}</h2>')
        elif b.startswith("### "):
            parts.append(f"<h3>{inline(b[4:].strip())}</h3>")
        elif all(l.startswith("- ") for l in b.splitlines()):
            parts.append(list_html(b.splitlines()))
        else:
            parts.append(f"<p>{inline(b).replace(chr(10), '<br>')}</p>")
    return h1, lead, "\n".join(parts)


# ---------- helpers ----------

def path_for(slug, lang):
    base = "/" if lang == "en" else "/it/"
    return base if slug == "index" else f"{base}{slug}/"


def fmt_date(iso, lang):
    if not iso:
        return ""
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {T[lang]['months'][d.month - 1]} {d.year}"


def visible(rows, today, key="order"):
    keep = [r for r in rows if r.get("active") and not (r.get("expires") and r["expires"][:10] < today)]
    return sorted(keep, key=lambda r: -(r.get(key) or 0))


def loc(row, field, lang):
    return (row.get(f"{field}_it") if lang == "it" else None) or row.get(field) or ""


def a(url, label, cls=""):
    c = f' class="{cls}"' if cls else ""
    ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
    return f'<a{c} href="{html.escape(url, quote=True)}"{ext}>{label}</a>'


# ---------- sections from databases ----------

def publications_html(data, lang, today):
    items = []
    for p in visible(data.get("publications", []), today):
        meta = ", ".join(str(x) for x in (p.get("journal"), p.get("year")) if x)
        items.append("<li>" + a(p["url"], _fmt(p["title"])) +
                     (f'<span class="meta">{_fmt(meta)}</span>' if meta else "") + "</li>")
    return f'<ol class="list">{"".join(items)}</ol>' if items else ""


def projects_html(data, lang, today):
    rows = visible(data.get("projects", []), today)
    out = []
    for level in ("European", "National", "Regional"):
        group = [r for r in rows if r.get("level") == level]
        if not group:
            continue
        out.append(f"<h2 id=\"{slugify(T[lang]['levels'][level])}\">{T[lang]['levels'][level]}</h2><ol class=\"list\">")
        for r in group:
            title = _fmt(r["title"])
            title = a(r["url"], title) if r.get("url") else f"<strong>{title}</strong>"
            meta = " · ".join(x for x in (r.get("program"), str(r["year"]) if r.get("year") else "",
                                          T[lang]["status"].get(r.get("status"), "")) if x)
            role = loc(r, "role", lang)
            desc = loc(r, "description", lang)
            out.append("<li>" + title + f'<span class="meta">{_fmt(meta)}</span>' +
                       (f'<span class="role">{T[lang]["role"]}: {_fmt(role)}</span>' if role else "") +
                       (f"<p>{_fmt(desc)}</p>" if desc else "") + "</li>")
        out.append("</ol>")
    return "".join(out)


def item_li(r, lang, today):
    title = _fmt(loc(r, "title", lang))
    title = a(r["url"], title) if r.get("url") else f"<strong>{title}</strong>"
    date = fmt_date(r.get("date"), lang) or (str(r["year"]) if r.get("year") else "")
    if r.get("date") and r["date"][:10] >= today:
        date = f'<span class="tag">{T[lang]["upcoming"]}</span> {date}'
    meta = " · ".join(x for x in (date, _fmt(r.get("place") or "")) if x)
    text = loc(r, "text", lang)
    return ("<li>" + (f'<span class="date">{meta}</span>' if meta else "") + title +
            (f"<p>{_fmt(text)}</p>" if text else "") + "</li>")


def sort_key(r):
    return r.get("date") or (f"{r['year']}-00-00" if r.get("year") else "0000")


def talks_html(data, lang, today):
    rows = [r for r in data.get("items", []) if r.get("active") and r.get("kind") == "Talk"]
    rows.sort(key=sort_key, reverse=True)
    return f'<ol class="list">{"".join(item_li(r, lang, today) for r in rows)}</ol>' if rows else ""


def news_html(data, lang, today):
    rows = [r for r in data.get("items", []) if r.get("active") and r.get("home")]
    rows.sort(key=lambda r: r.get("date") or "0000", reverse=True)
    rows = rows[:4]
    if not rows:
        return ""
    return (f'<section class="news"><h2 class="section-title">{T[lang]["news"]}</h2><ol class="list">' +
            "".join(item_li(r, lang, today) for r in rows) + "</ol></section>")


PHOTO = "/assets/photo.jpg"


def has_photo():
    return (ROOT / "assets" / "photo.jpg").exists()


HOME_CARDS = {
    "en": [("research", "Research", "Individual differences, decisions, interventions and AI at work"),
           ("projects", "Projects", "European, national and regional funded research"),
           ("publications", "Publications", "Selected recent articles and full lists"),
           ("teaching", "Teaching", "Courses in Verona and Ludwigshafen, Masters in HR"),
           ("cv", "CV", "Positions, roles, associations and awards"),
           ("talks", "Talks", "Invited talks and conference presentations")],
    "it": [("research", "Ricerca", "Differenze individuali, decisioni, interventi e IA nel lavoro"),
           ("projects", "Progetti", "Ricerca finanziata europea, nazionale e regionale"),
           ("publications", "Pubblicazioni", "Articoli recenti in evidenza ed elenchi completi"),
           ("teaching", "Didattica", "Corsi a Verona e Ludwigshafen, Master in ambito HR"),
           ("cv", "CV", "Posizioni, ruoli, associazioni e premi"),
           ("talks", "Interventi", "Interventi su invito e relazioni a convegni")],
}
PROFILES = [("ORCID", "https://orcid.org/0000-0001-9059-9237"),
            ("Scopus", "https://www.scopus.com/authid/detail.uri?authorId=36522629800"),
            ("IRIS UniVR", "https://iris.univr.it/cris/rp/rp01292"),
            ("LinkedIn", "https://www.linkedin.com/in/andre4ceschi"),
            ("APRESO", "https://apreso.org/")]


AFFILIATIONS = {
    "en": [("University of Verona", "Associate Professor, Department of Human Sciences", "https://www.dsu.univr.it/?ent=persona&id=4010&lang=en"),
           ("APRESO Research Center", "Co-founder and Scientific Director, WOP section", "https://apreso.org/"),
           ("Hochschule Ludwigshafen am Rhein", "Adjunct Professor", "")],
    "it": [("Università di Verona", "Professore associato, Dipartimento di Scienze Umane", "https://www.dsu.univr.it/?ent=persona&id=4010"),
           ("Centro di Ricerca APRESO", "Co-fondatore e Direttore Scientifico, sezione WOP", "https://apreso.org/"),
           ("Hochschule Ludwigshafen am Rhein", "Adjunct Professor", "")],
}


def chips():
    return '<p class="chips">' + " ".join(a(u, n, "chip") for n, u in PROFILES) + "</p>"


def affiliations(lang):
    rows = []
    for name, role, url in AFFILIATIONS[lang]:
        n = a(url, name) if url else f"<span>{name}</span>"
        rows.append(f"<li><strong>{n}</strong><span>{role}</span></li>")
    return (f'<aside class="affil"><h2 class="side-title">{T[lang]["affil"]}</h2>'
            f'<ul>{"".join(rows)}</ul></aside>')


def home_cards(lang):
    cards = "".join(f'<a class="card" href="{path_for(s, lang)}"><strong>{t}</strong><span>{d}</span>'
                    f'<i aria-hidden="true">&rarr;</i></a>' for s, t, d in HOME_CARDS[lang])
    return (f'<section class="explore"><h2 class="section-title">{T[lang]["explore"]}</h2>'
            f'<div class="cards">{cards}</div></section>')


INCLUDES = {"publications": publications_html, "projects": projects_html,
            "talks": talks_html, "news": news_html}


# ---------- page templates ----------

def css_version():
    import hashlib
    return hashlib.sha1((ROOT / "assets" / "style.css").read_bytes()).hexdigest()[:8]


def og_image():
    if not has_photo():
        return ""
    url = f"https://{DOMAIN}{PHOTO}"
    return (f'<meta property="og:image" content="{url}">\n'
            '<meta property="og:image:width" content="600">\n'
            '<meta property="og:image:height" content="600">\n'
            '<meta name="twitter:card" content="summary">\n')


def head(title, desc, slug, lang, alternates=True):
    canonical = f"https://{DOMAIN}{path_for(slug, lang) if slug else '/404.html'}"
    alt = ""
    if alternates and slug:
        alt = "".join(f'<link rel="alternate" hreflang="{l}" href="https://{DOMAIN}{path_for(slug, l)}">\n'
                      for l in LANGS)
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
{alt}<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="profile">
<meta property="og:site_name" content="{NAME}">
{og_image()}<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css?v={css_version()}">
</head>
"""


def header(pages, current, lang):
    items = []
    for p in pages:
        if not p.get("in_nav", True):
            continue
        cur = ' aria-current="page"' if p["slug"] == current else ""
        items.append(f'<a href="{path_for(p["slug"], lang)}"{cur}>{html.escape(p["nav"][lang])}</a>')
    other = "it" if lang == "en" else "en"
    switch = (f'<a class="lang" href="{path_for(current or "index", other)}" hreflang="{other}" '
              f'lang="{other}">{T[lang]["switch"]}</a>')
    return f"""<header class="site-header">
  <div class="wrap header-row">
    <a class="wordmark" href="{path_for('index', lang)}">{NAME}</a>
    <nav>{''.join(items)}{switch}</nav>
  </div>
</header>
"""


def footer(data, lang):
    year = dt.date.today().year
    return f"""<footer class="site-footer">
  <div class="wrap footer-row">
    <span>&copy; {year} {NAME} &middot; {T[lang]['dept']}<br><span class="legal">{T[lang]['legal']} &middot; <a href="{path_for('privacy', lang)}">Privacy</a></span></span>
    <span><a href="/link/">Links</a> &middot; <a href="https://www.linkedin.com/in/andre4ceschi" target="_blank" rel="noopener">LinkedIn</a> &middot; <a href="https://orcid.org/0000-0001-9059-9237" target="_blank" rel="noopener">ORCID</a></span>
  </div>
  <!-- synced from Notion: {html.escape(str(data.get('synced')))} -->
</footer>
</body>
</html>
"""


def toc(content, lang):
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', content)
    if len(heads) < 3:
        return ""
    links = "".join(f'<a href="#{i}">{t}</a>' for i, t in heads)
    return f'<aside class="toc"><p class="side-title">{T[lang]["toc"]}</p><nav>{links}</nav></aside>'


def page_html(page, pages, data, lang, today):
    h1, lead, body = markdown(page["markdown"][lang])
    is_home = page["slug"] == "index"
    title_text = h1 or page["nav"][lang]
    doc_title = f"{NAME}, Ph.D." if is_home else f"{page['nav'][lang]} | {NAME}"
    desc = re.sub(r"<[^>]+>", "", lead or body)[:155] or T[lang]["tagline"]
    inc = INCLUDES.get(page.get("include"))
    extra = inc(data, lang, today) if inc else ""
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    if is_home:
        photo = (f'<img class="portrait" src="{PHOTO}" alt="{NAME}" width="200" height="200">'
                 if has_photo() else "")
        hero = (f'<section class="page-hero home"><div class="wrap hero-row">{photo}'
                f'<div class="hero-text"><h1>{_fmt(title_text)}</h1>{lead_html}{chips()}</div></div></section>')
        main = (f'{hero}<main class="wrap">'
                f'<div class="home-split"><article class="prose bio">{body}</article>{affiliations(lang)}</div>'
                f'{home_cards(lang)}{extra}</main>')
    else:
        content = body + extra
        side = toc(content, lang)
        hero = (f'<section class="page-hero"><div class="wrap"><h1>{_fmt(title_text)}</h1>{lead_html}</div></section>')
        main = (f'{hero}<main class="wrap page-grid{" has-toc" if side else ""}">'
                f'<article class="prose">{content}</article>{side}</main>')
    return head(doc_title, desc, page["slug"], lang) + "<body>\n" + header(pages, page["slug"], lang) + main + "\n" + footer(data, lang)


def link_page(data, today):
    buttons = "".join(a(l["url"], _fmt(l["title"]), "btn") for l in visible(data.get("links", []), today))
    return (head(f"{NAME} | Links", SHORT_TAGLINE, "", "en", alternates=False)
            .replace(f"https://{DOMAIN}/404.html", f"https://{DOMAIN}/link/") +
            f"""<body class="linkpage">
<main class="links-wrap">
  {('<img class="avatar" src="' + PHOTO + '" alt="' + NAME + '">') if has_photo() else ''}
  <h1>{NAME} Ph.D.</h1>
  <p class="sub">{SHORT_TAGLINE}</p>
  <nav class="buttons">{buttons}</nav>
  <p class="home-link"><a href="/">andre4ceschi.com</a> &middot; <a href="/privacy/">Privacy</a></p>
</main>
</body>
</html>
""")


def build(out, today):
    data = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
    pages = data["pages"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(ROOT / "assets", out / "assets")
    urls = []
    for lang in LANGS:
        for p in pages:
            rel = path_for(p["slug"], lang).strip("/")
            target = out / rel / "index.html" if rel else out / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page_html(p, pages, data, lang, today), encoding="utf-8")
            urls.append(path_for(p["slug"], lang))
    (out / "link").mkdir(exist_ok=True)
    (out / "link" / "index.html").write_text(link_page(data, today), encoding="utf-8")
    urls.append("/link/")
    (out / "404.html").write_text(
        head(f"{T['en']['notfound']} | {NAME}", T["en"]["tagline"], "", "en") + "<body>\n" +
        header(pages, "", "en") +
        f'<section class="page-hero"><div class="wrap"><h1>{T["en"]["notfound"]}</h1>'
        f'<p class="lead"><a href="/">{T["en"]["gohome"]}</a> &middot; <a href="/it/">{T["it"]["gohome"]}</a></p>'
        "</div></section><main class=\"wrap page-grid\"></main>\n" + footer(data, "en"), encoding="utf-8")
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>https://{DOMAIN}{u}</loc></url>\n" for u in urls) + "</urlset>\n",
        encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: https://{DOMAIN}/sitemap.xml\n",
                                    encoding="utf-8")
    (out / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(urls)} pages into {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_site")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    args = ap.parse_args()
    build(ROOT / args.out, args.today)
