"""Build the Notes (blog) and free Templates pages, the RSS feed and the sitemap from content/.

    python3 tools/build_pages.py              production: published posts dated today or earlier only
    python3 tools/build_pages.py --preview    also drafts and future posts, each marked "Draft" and kept out of search

Content lives in content/notes/*.md and content/templates/*.md (front matter, then Markdown).
A post goes live when its status is "published" and its date has come: rebuild and deploy on that day.
Needs the markdown package (pip install markdown). Writes plain static HTML; the site has no build step on Vercel.
"""
import datetime, html, json, os, re, sys
from email.utils import format_datetime

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://vaultclerk.com"
PREVIEW = "--preview" in sys.argv
TODAY = datetime.date.today()
SYD = datetime.timezone(datetime.timedelta(hours=11))
BETA_LINE = "Vault Clerk is in beta, and testers get a free licence at launch."
NOT_ADVICE = "Starting points, not legal, tax or financial advice. Have a lawyer check before you sign. Written with Australian and US paperwork in mind."


def read(kind):
    out = []
    folder = os.path.join(ROOT, "content", kind)
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
        meta = {}
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] == '"':
                v = v[1:-1]
            meta[k.strip()] = v
        meta["slug"] = name[:-3]
        meta["body"] = markdown.markdown(m.group(2), extensions=["sane_lists"])
        out.append(meta)
    return out


def esc(t):
    return html.escape(t, quote=True)


def nice_date(d):
    return f"{d.day} {d.strftime('%B %Y')}"


STYLE = open(os.path.join(ROOT, "tools", "pages.css"), encoding="utf-8").read()
WHEEL = ('<svg class="wheel" width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="13" fill="none" '
         'stroke="currentColor" stroke-width="2.2"/><circle class="hub" cx="16" cy="16" r="3.4"/><path d="M16 5.6v6.6M16 19.8v6.6M5.6 16h6.6M19.8 16h6.6" '
         'stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>')
THEME = ("<script>(function(){var h=document.documentElement,v={};try{v=JSON.parse(localStorage.getItem('vc-view2')||'{}')||{}}catch(e){}\n"
         "var t=v.theme||(window.matchMedia&&matchMedia('(prefers-contrast: more)').matches?'contrast':(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));\n"
         "if(t!=='light')h.setAttribute('data-theme',t);if(v.calm)h.setAttribute('data-calm','');if(v.dys)h.setAttribute('data-dys','');})();</script>")


def page(path, title, description, body, ld=None, og_type="website", noindex=False):
    url = SITE + path
    robots = "noindex, nofollow" if noindex else "index, follow, max-image-preview:large"
    ld_block = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n' if ld else ""
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{THEME}
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{robots}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Vault Clerk Notes" href="/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Vault Clerk">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og-indigo.png">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@VaultClerkApp">
{ld_block}<style>
{STYLE}</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
 <a class="brand" href="/" aria-label="Vault Clerk home">{WHEEL}<span class="wm">VAULT CLERK</span></a>
 <nav class="nav" aria-label="Main"><a href="/notes">Notes</a><a href="/templates">Free templates</a><a href="/#features">The app</a></nav>
 <a class="btn sm" href="/#beta">Join the beta</a>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
 <span>© {TODAY.year} <a href="https://cravingsofa.com/">Craving Sofa Entertainment</a> · Vault Clerk. Not legal, tax or financial advice. No cookies, no tracking.</span>
 <nav aria-label="Footer"><a href="/notes">Notes</a><a href="/templates">Free templates</a><a href="/feed.xml">RSS</a><a href="/privacy">Privacy</a><a href="mailto:hello@vaultclerk.com">hello@vaultclerk.com</a><a href="https://x.com/VaultClerkApp" rel="me">X @VaultClerkApp</a><a href="https://www.instagram.com/vaultclerk/" rel="me">Instagram @VaultClerk</a></nav>
</div></footer>
</body>
</html>
"""


def is_live(p):
    return p["status"] == "published" and p["date"] <= TODAY


def beta_box():
    return (f'<aside class="beta"><p><strong>{BETA_LINE}</strong> It files your paperwork, fills these templates with your details '
            'and answers briefs, on your own computer.</p><a class="btn" href="/#beta">Join the beta</a></aside>')


def file_buttons(t):
    out = []
    for item in t["files"].split(","):
        f, label = item.strip().rsplit(" ", 1)
        size = os.path.getsize(os.path.join(ROOT, "downloads", f)) // 1024
        out.append(f'<a class="btn{" ghost" if out else ""}" href="/downloads/{f}" download>Download ({label}, {size} KB)</a>')
    return "".join(out)


def main():
    posts = read("notes")
    for p in posts:
        p["date"] = datetime.date.fromisoformat(p["date"])
    templates = sorted(read("templates"), key=lambda t: int(t.get("order", 99)))
    tmap = {t["slug"]: t for t in templates}
    shown = sorted([p for p in posts if PREVIEW or is_live(p)], key=lambda p: p["date"], reverse=True)
    written = []

    def write(rel, text):
        full = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
        written.append(rel)

    # each post
    for p in posts:
        rel = f"notes/{p['slug']}.html"
        if p not in shown:
            if os.path.exists(os.path.join(ROOT, rel)):
                os.remove(os.path.join(ROOT, rel))
            continue
        draft = not is_live(p)
        t = tmap.get(p.get("template", ""))
        tcard = ""
        if t:
            tcard = (f'<aside class="tcard"><img src="/templates/previews/{t["preview"]}" alt="The first page of the {esc(t["title"])} template" '
                     f'width="300"><div><p class="kicker">Free template</p><h2>{esc(t["title"])}</h2><p>{esc(t["description"])}</p>'
                     f'<p><a href="/templates/{t["slug"]}">See what\'s on it and download it →</a></p></div></aside>')
        banner = '<p class="draft">Draft: not published yet. Only people with this link can see it.</p>' if draft else ""
        body = (f'<article class="post">{banner}<p class="kicker">{esc(p["kind"])} · <time datetime="{p["date"].isoformat()}">{nice_date(p["date"])}</time></p>'
                f'<h1>{esc(p["title"])}</h1><p class="lead">{esc(p["description"])}</p>{p["body"]}{tcard}{beta_box()}'
                f'<p class="fine">{NOT_ADVICE}</p><p class="back"><a href="/notes">← All notes</a></p></article>')
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["description"],
              "datePublished": p["date"].isoformat(), "inLanguage": "en-AU", "url": f"{SITE}/notes/{p['slug']}",
              "author": {"@type": "Organization", "name": "Vault Clerk"},
              "publisher": {"@type": "Organization", "@id": "https://cravingsofa.com/#org", "name": "Craving Sofa Entertainment"},
              "isPartOf": {"@type": "Blog", "@id": f"{SITE}/notes#blog", "name": "Vault Clerk Notes"}}
        write(rel, page(f"/notes/{p['slug']}", f"{p['title']} | Vault Clerk", p["description"], body, ld, "article", noindex=draft))

    # notes index
    items = "".join(
        f'<li class="item"><p class="kicker">{esc(p["kind"])} · <time datetime="{p["date"].isoformat()}">{nice_date(p["date"])}</time>'
        f'{" · Draft" if not is_live(p) else ""}</p><h2><a href="/notes/{p["slug"]}">{esc(p.get("short") or p["title"])}</a></h2><p>{esc(p["description"])}</p></li>'
        for p in shown) or '<li class="item"><p>The first notes arrive in January 2027: a problem independent musicians face and how to fix it every Tuesday, and the Business desk every Friday.</p></li>'
    body = (f'<section class="list"><p class="kicker">Notes</p><h1>Music business notes for independent musicians</h1>'
            f'<p class="lead">Every Tuesday, a problem independent musicians run into and how to fix it. Every Friday, the Business desk: '
            f'one piece of news, one free template and one place worth knowing. <a href="/feed.xml">Follow by RSS</a>.</p><ol class="items">{items}</ol>{beta_box()}</section>')
    ld = {"@context": "https://schema.org", "@type": "Blog", "@id": f"{SITE}/notes#blog", "name": "Vault Clerk Notes", "url": f"{SITE}/notes", "inLanguage": "en-AU"}
    write("notes/index.html", page("/notes", "Music business notes for independent musicians | Vault Clerk",
                                   "Weekly notes for independent musicians: a problem and its fix every Tuesday, and the Business desk every Friday.", body, ld))

    # each template page
    for t in templates:
        related = next((p for p in shown if p["slug"] == t.get("post")), None)
        rel_line = (f'<p>Read the guide: <a href="/notes/{related["slug"]}">{esc(related.get("short") or related["title"])}</a>.</p>' if related else "")
        body = (f'<article class="post tpl"><p class="kicker">Free template</p><h1>{esc(t["headline"])}</h1><p class="lead">{esc(t["description"])}</p>'
                f'<div class="dl"><img src="/templates/previews/{t["preview"]}" alt="The first page of the {esc(t["title"])} template" width="360">'
                f'<div><p>{file_buttons(t)}</p><p class="meta">Free to use and adapt for your own work. Please don\'t resell it.</p>{rel_line}</div></div>'
                f'{t["body"]}{beta_box()}<p class="fine">{NOT_ADVICE}</p><p class="back"><a href="/templates">← All free templates</a></p></article>')
        ld = {"@context": "https://schema.org", "@type": "DigitalDocument", "name": f"{t['title']} template", "description": t["description"],
              "url": f"{SITE}/templates/{t['slug']}", "isAccessibleForFree": True, "inLanguage": "en-AU",
              "publisher": {"@type": "Organization", "@id": "https://cravingsofa.com/#org", "name": "Craving Sofa Entertainment"}}
        write(f"templates/{t['slug']}.html", page(f"/templates/{t['slug']}", f"{t['headline']} (Word and PDF) | Vault Clerk", t["description"], body, ld))

    # templates index
    cards = "".join(
        f'<li class="item"><h2><a href="/templates/{t["slug"]}">{esc(t["title"])}</a></h2><p>{esc(t["description"])}</p></li>' for t in templates)
    body = (f'<section class="list"><p class="kicker">Free templates</p><h1>Free music business templates</h1>'
            f'<p class="lead">The paperwork an independent musician needs, free to download in Word and PDF. More are on the way.</p>'
            f'<ol class="items">{cards}</ol>'
            f'<p>The contract templates (producer, session player, sync and master licence, live performance, commissioned score, statement of work and NDA) '
            f'come here after a lawyer has reviewed them. Until then they come with the app, as starting points.</p>{beta_box()}<p class="fine">{NOT_ADVICE}</p></section>')
    write("templates/index.html", page("/templates", "Free music business templates for independent musicians | Vault Clerk",
                                       "Free split sheet, release metadata and other music business templates for independent musicians, in Word and PDF.", body))

    # RSS: live posts only, even in preview
    live = sorted([p for p in posts if is_live(p)], key=lambda p: p["date"], reverse=True)
    items = "".join(
        f"<item><title>{esc(p['title'])}</title><link>{SITE}/notes/{p['slug']}</link><guid>{SITE}/notes/{p['slug']}</guid>"
        f"<pubDate>{format_datetime(datetime.datetime.combine(p['date'], datetime.time(10), SYD))}</pubDate><description>{esc(p['description'])}</description></item>"
        for p in live)
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Vault Clerk Notes</title><link>{SITE}/notes</link>'
                      f'<description>Music business notes for independent musicians.</description><language>en-au</language>{items}</channel></rss>\n')

    # sitemap
    urls = [("/", "2026-12-12"), ("/privacy", "2026-12-04"), ("/notes", TODAY.isoformat()), ("/templates", TODAY.isoformat())]
    urls += [(f"/templates/{t['slug']}", TODAY.isoformat()) for t in templates]
    urls += [(f"/notes/{p['slug']}", p["date"].isoformat()) for p in live]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url>\n    <loc>{SITE}{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>\n" for u, d in urls) + "</urlset>\n")
    print(("PREVIEW: " if PREVIEW else "") + f"{len(shown)} posts shown ({len(live)} live), {len(templates)} templates. Wrote: " + ", ".join(written))


if __name__ == "__main__":
    main()
