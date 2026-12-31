#!/usr/bin/env python3
"""Rebuild plasmarevolution.org as a static site from the Weebly backup.

Usage: python3 -I build.py <backup.json> [extra.json ...] <outdir> [--preview]
--preview: replace YouTube iframes with link cards (artifact previews can't embed other sites).
"""
import base64, html, json, os, re, shutil, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
*srcs, out = args
preview = '--preview' in sys.argv
b = json.load(open(srcs[0]))
for extra in srcs[1:]:
    e = json.load(open(extra))
    b['pages'].update(e.get('pages', {}))
    b['files'].update(e.get('files', {}))
pages = b['pages']

DEAD = {"U5CyyJ2K05k", "jpYnOZYRcfM", "uMjZgLhrhy8", "_Os2CHxQR8k", "1W0PZu_ZsTI", "J_d9wyYXmFk",
        "SIP3zi4jjdQ", "pj4ptLyEJm8", "1c-fqXSDT2U", "J3gNurZIKOw", "DR33E_-eruc"}

# dead YouTube videos replaced with re-uploads of the same video (Dec 2026)
REPLACE = {"jpYnOZYRcfM": "Y6h9wWfaV0Q",   # Keshe Magrav GANS Production, Washing and Soup
           "U5CyyJ2K05k": "QED40drlLqg"}   # Magrav Upgrades and New Coils & Connections

# owner turned off embedding: show a "Watch on YouTube" box on the live site too
NOEMBED = {"4f02CcnHjSk"}   # Fukushima Daiichi nuclear accident cleanup (Radiation Clean Up page)

# broken links fixed (Dec 2026): old homes of these articles are gone, so point at the pages on this site
LINK_FIX = {
    'href="http://thehealtharchive.com/keshe-launches-magrav-units-to-the-world/"': 'href="plasma-1---free-energy-food-and-medicine.html"',
    'href="http://thehealtharchive.com/plasma-new-medical-paradigm-part-1/"': 'href="plasma-2---the-new-medical-paradigm.html"',
    'href="http://thehealtharchive.com/why-mineral-supplements-may-not-work-plasma-part-2/"': 'href="plasma-3---gans-the-4th-state-of-matter.html"',
    'href="http://thehealtharchive.com/category/keshe-plasma/"': 'href="index.html"',
    'href="http://doctors@spaceshipinstitute.org"': 'href="mailto:doctors@spaceshipinstitute.org"',
    # KF Wiki now needs a login; owner's replacements (Dec 2026)
    'href="https://en.kfwiki.org/wiki/Original_Patents_of_MT_Keshe"': 'href="https://patents.google.com/?inventor=Keshe"',
    'href="https://en.kfwiki.org/wiki/M.T._Keshe_books"': 'href="https://keshe.foundation/education/books-articles"',
    'href="https://www.youtube.com/playlist?list=PLpCKWzA-bp9t9ZvKEiUhfCrSpuGDaNtRK">public teachings': 'href="https://keshe.foundation/education/public-teachings">public teachings',
    'href="https://en.kfwiki.org/wiki/MAGRAV_the_Converter_of_Carbon-14"': 'href="https://blueprint.keshefoundation.org/blueprint.php"',
    '<a href="https://en.kfwiki.org/wiki/KF_Wiki">https://en.kfwiki.org/wiki/KF_Wiki</a>': '<a href="https://keshe.foundation/education/public-teachings">https://keshe.foundation/education/public-teachings</a>',
    # Plasma 5: GNM link replaced (screencast video gone)
    'href="http://www.screencast.com/users/GNM/folders/GNM%20Videos%20%28English%29/media/4e5534eb-65f7-4f7d-aaf4-432e6b39fe4f"': 'href="https://www.youtube.com/watch?v=kmAqh39ccA0"',
    # Plasma 8: old mailing-list sign-up removed at the owner's request
    'All they have to do is <a href="http://Autonomic-Response.us8.list-manage.com/track/click?u=c46d44a55ead7be5eca5d4cec&amp;id=ef611909f3&amp;e=42cd0bb302">Click Here</a> and I\'ll keep them informed with updates as they happen.<br>': '',
    # Plasma 5: name spelling
    'by Carolina Markolin Ph,D.': 'by Caroline Markolin PhD.',
    # GANS page typo
    'The latest development in July 1016,': 'The latest development in July 2016,',
    # Resources: transcripts moved
    '<a href="http://www.transformacomm.com/en/index.htm">http://www.transformacomm.com/en/index.htm</a>': '<a href="https://keshebrasil.com/english-transcriptions/">https://keshebrasil.com/english-transcriptions/</a>',
    'published at the transformacomm website linked above': 'published at the transcripts website linked above',
    # Coils: dead shop link removed at the owner's request
    '(<a href="index.html">Plasma part 1</a><a href="index.html"> and </a><a>Plasma part 2</a> articles':
        '(<a href="plasma-1---free-energy-food-and-medicine.html">Plasma part 1</a> and <a href="plasma-2---the-new-medical-paradigm.html">Plasma part 2</a> articles',
}

ARTICLES = [
    ("plasma-1---free-energy-food-and-medicine.html", "Plasma 1 - Free Energy Food and Medicine", "First published 10 December 2015 · Updated 2023"),
    ("plasma-2---the-new-medical-paradigm.html", "Plasma 2 - Gravity Energy & Nutrition", "First published 11 January 2016 · Updated 2023"),
    ("plasma-3---gans-the-4th-state-of-matter.html", "Plasma 3 - GANS The 4th State of Matter", "First published 2016 · Rewritten October 2023"),
    ("plasma-4---breakthroughs-from-influenza--cancer-to-lettuce--gmos.html", "Plasma 4 - From Influenza & Cancer to Lettuce & GMOs", "First published 2016 · Updated 2023"),
    ("plasma-5---whatrsquos-the-trigger-that-makes-healthy-people-sick.html", "Plasma 5 - What Makes Healthy People Sick?", "First published 2016 · Rewritten October 2023"),
    ("plasma-6---consistent-recoveries-from-serious-illness.html", "Plasma 6 - Consistent Recoveries from Serious Illness", "First published 2016 · Revised 2023"),
    ("plasma-7---free-energy-reaches-the-white-house.html", "Plasma 7 - Free Energy Reaches The White House", "First published 2016 · Rewritten October 2023"),
    ("plasma-8---can-plasma-water-resolve-diabetes-aids--cancer.html", "Plasma 8 - Can Plasma Water Resolve Diabetes, Aids & Cancer?", "First published 2016 · Updated 30 October 2016 and 30 October 2019"),
    ("plasma-9---cancer-malaria-and-aids-resolved.html", "Plasma 9 - Cancer Malaria and Aids Resolved", "First published 21 October 2016 · Updated 30 October 2019"),
    ("plasma-10---tokyo-university-trials.html", "Plasma 10 - Tokyo University Trials", "First published January 2017 · Updated 30 October 2019"),
    ("plasma-11---keshe-coin.html", "Plasma 11 - The Keshe Coin", "First published 26 December 2026 · Last updated 31 December 2026"),
]
APPLICATIONS = [("agriculture.html", "Agriculture"), ("radiation-clean-up.html", "Radiation Clean Up"),
                ("water-decontamination.html", "Water Decontamination"), ("nano-coating.html", "Nano Coating")]
COMPONENTS = [("gans.html", "Gans"), ("plasma-batteries.html", "Plasma Batteries"), ("capacitors.html", "Capacitors"),
              ("coils.html", "Coils"), ("magravstacker.html", "Magrav/Stacker"),
              ("capacitor-details.html", "Capacitor Details")]
REDIRECTS = {
    "can-diabetes-aids-and-cancer-be-cured-with-plasma-water.html": ARTICLES[7][0],
    "cancer-malaria-and-aids-resolved.html": ARTICLES[8][0],
    "tokyo-university-trials---plasma-should-replace-chemo.html": ARTICLES[9][0],
    # Plasma 11 removed at the owner's request; old links go to the home page
    "plasma-11---the-universal-body-enhancement-spaceship-unit.html": "index.html",
    # Alex Beads page was empty; removed at the owner's request
    "alex-beads.html": "index.html",
}
REMOVED = {"/plasma-11---the-universal-body-enhancement-spaceship-unit.html", "/alex-beads.html"}
DATES = {a[0]: a[2] for a in ARTICLES}


def esc(s):
    return html.escape(s, quote=True)


def nav(current):
    def item(href, label):
        cls = ' class="on"' if href == current else ''
        return f'<li><a href="{href}"{cls}>{esc(label)}</a></li>'

    def group(label, items):
        on = ' on' if any(h == current for h, *_ in items) else ''
        sub = ''.join(item(h, l) for h, l, *_ in items)
        return (f'<li class="has-sub{on}"><button type="button" aria-expanded="false">{esc(label)}</button>'
                f'<ul>{sub}</ul></li>')

    return ('<ul class="menu">' + item('index.html', 'Home') + group('Articles', ARTICLES)
            + group('Applications', APPLICATIONS) + item('blueprints.html', 'BluePrints')
            + group('Technology Components', COMPONENTS) + item('resources.html', 'Resources') + '</ul>')


def decode_cf(hexs):
    k = int(hexs[:2], 16)
    return ''.join(chr(int(hexs[i:i + 2], 16) ^ k) for i in range(2, len(hexs), 2))


def video_card(vid, start=''):
    url = f'https://www.youtube.com/watch?v={vid}' + (f'&t={start}' if start else '')
    if vid in DEAD:
        return (f'<div class="video gone"><a href="{url}" target="_blank" rel="noopener">'
                f'<span class="play">!</span><span>Video no longer on YouTube<br><small>{vid} · needs replacing</small></span></a></div>')
    return (f'<div class="video"><a href="{url}" target="_blank" rel="noopener"><span class="play">▶</span>'
            f'<span>Watch on YouTube<br><small>{"Opens on YouTube" if vid in NOEMBED else "Plays here on the live site"}</small></span></a></div>')


# whole video items (video + heading + description) removed at the owner's request (Dec 2026)
REMOVE_ITEMS = {"gans.html": ["uMjZgLhrhy8",    # Aluminium & Copper Gans
                              "_Os2CHxQR8k"],   # Making Graphite Gans Step by Step
                "nano-coating.html": ["1W0PZu_ZsTI",   # Steam Nano-Coating
                                      "J_d9wyYXmFk",   # Fire Nano-Coating (coil winding, torch and ohm meter)
                                      "SIP3zi4jjdQ"],  # Fire Nano-Coating (Keshe Magrav Nano Coating by Fire)
                "plasma-batteries.html": ["DR33E_-eruc"]}  # Aly - How to make plasma batteries


def remove_items(h, ids):
    for vid in ids:
        pat = (r'<div class="wsite-youtube">(?:(?!<div class="wsite-youtube">).)*?embed/' + re.escape(vid) +
               r'.*?</div></div>\s*<h2[^>]*>.*?</h2>\s*<div class="paragraph"[^>]*>.*?</div>\s*'
               # and the dead "Learn More" button Weebly put under some videos
               r'(?:<div style="text-align:center"><div></div>\s*<a class="wsite-button[^"]*" href="javascript:;">.*?</a>\s*<div></div></div>\s*)?')
        h, n = re.subn(pat, '', h, count=1, flags=re.S)
        assert n == 1, f'item {vid} not found'
    # drop columns left empty, and share the width among the rest
    def fix_row(m):
        row = m.group(0)
        cells = re.findall(r'<td class="wsite-multicol-col"[^>]*>.*?</td>', row, flags=re.S)
        keep = [c for c in cells if re.sub(r'<[^>]+>|\s', '', c)]
        if len(keep) == len(cells) or not keep:
            return row
        w = f'{100 / len(keep):.4f}%'
        keep = [re.sub(r'style="width:[^"]*"', f'style="width:{w}"', c, count=1) for c in keep]
        return re.sub(r'<td class="wsite-multicol-col".*</td>', ''.join(keep), row, count=1, flags=re.S)
    return re.sub(r'<tr class="wsite-multicol-tr">.*?</tr>', fix_row, h, flags=re.S)


ITEM_RE = re.compile(r'\s*(<div class="wsite-youtube">.*?</iframe>\s*</div>\s*</div></div>)\s*'
                     r'(<h2[^>]*>.*?</h2>)?\s*(<div class="paragraph"[^>]*>.*?</div>)?\s*', re.S)


def video_grids(h):
    """Columns made only of video items become a grid whose rows line up (video, title, text)."""
    def table(m):
        tbl = m.group(0)
        cells = re.findall(r'<td class="wsite-multicol-col"[^>]*>(.*?)</td>', tbl, flags=re.S)
        cols = []
        for c in cells:
            items, pos = [], 0
            for im in ITEM_RE.finditer(c):
                if re.sub(r'<[^>]+>|\s', '', c[pos:im.start()]):
                    return tbl
                items.append(im.groups())
                pos = im.end()
            if re.sub(r'<[^>]+>|\s', '', c[pos:]):
                return tbl
            cols.append(items)
        if len(cols) < 2 or not any(cols):
            return tbl
        out = []
        for r in range(max(len(c) for c in cols)):
            for c in cols:
                if r < len(c):
                    v, t, d = c[r]
                    out.append('<div class="vitem">' + v + (t or '<h2></h2>') + (d or '<div class="paragraph"></div>') + '</div>')
                else:
                    out.append('<div class="vitem empty"></div>')
        return f'<div class="vgrid" style="--cols:{len(cols)}">' + ''.join(out) + '</div>'
    return re.sub(r'<table class="wsite-multicol-table">.*?</table>', table, h, flags=re.S)


# Weebly "image beside text" pictures: which side the text wraps around (from the original page styles)
WRAP = {"bone-matrix_orig.jpg": "left", "spiral-shell_1.png": "right", "top-and-bottom-of-leaf-3_1.jpg": "right",
        "gut-2.png": "right", "co2-results.png": "left", "seeds-in-gans.jpg": "right",
        "head.png": "right", "gnm_1.png": "right",
        "plasma-matter.png": "left", "light-bulb-4514505-640_1.jpg": "left"}


def wrap_images(h):
    def span(m):
        name = m.group(2).rsplit('/', 1)[-1].split('?')[0]
        side = WRAP.get(name)
        if not side:
            return m.group(0)
        w = re.search(r'width:\s*(\d+px)', m.group(1))
        style = f' style="width:{w.group(1)}"' if w else ''
        return f'<span class="wrap-{side}"{style}><a><img src="{m.group(2)}"'
    return re.sub(r'<span([^>]*)><a><img src="([^"]+)"', span, h)


def fix_plasma4(h):
    """The aquaponics photo sat in a gap of blank lines inside the text on Weebly; put it there."""
    m = re.search(r'<span></span><span[^>]*><a><img src="([^"]*aquaponics_orig\.png)"[^>]*></a><span[^>]*></span></span>\s*', h)
    if not m:
        return h
    img = m.group(1)
    h = h[:m.start()] + h[m.end():]
    return re.sub(r'(<br>\s*){6,}', f'</div><div class="wsite-image" style="text-align:center"><img src="{img}" alt="Aquaponics system"></div><div class="paragraph">', h, count=1)


lite_page = False


def transform(h):
    # YouTube embeds
    def ifr(m):
        vid = REPLACE.get(m.group(1), m.group(1))
        if preview or vid in NOEMBED:
            return video_card(vid)
        if lite_page:
            # our own thumbnail first; the player loads only on click, and resets to the thumbnail at the end
            return (f'<div class="video yt-lite" data-id="{vid}"><button type="button" aria-label="Play video" '
                    f'style="background-image:url(https://i.ytimg.com/vi/{vid}/hqdefault.jpg)"><span class="play">▶</span></button></div>')
        return (f'<div class="video"><iframe src="https://www.youtube.com/embed/{vid}" title="YouTube video" '
                f'loading="lazy" allowfullscreen allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"></iframe></div>')
    h = video_grids(h)
    h = re.sub(r'<iframe src="(?:https?:)?//www\.youtube\.com/embed/([\w-]{11})[^"]*"[^>]*></iframe>', ifr, h)
    # Cloudflare-obfuscated email links
    def mail(m):
        addr = decode_cf(m.group(1))
        return f'<a href="mailto:{addr}">{addr}</a>'
    h = re.sub(r'<a href="/cdn-cgi/l/email-protection#([0-9a-f]+)">.*?</a>', mail, h, flags=re.S)
    # absolute own-site links -> relative; uploads keep their folders; strip cache-busting query strings
    h = re.sub(r'(href|src)="(?:https?:)?//(?:www\.)?plasmarevolution\.org/', r'\1="/', h)
    h = re.sub(r'(src|href)="/uploads/([^"?]+)(\?[^"]*)?"', r'\1="uploads/\2"', h)
    h = re.sub(r'href="/([\w.-]*\.html)"', r'href="\1"', h)
    h = h.replace('href="/"', 'href="index.html"')
    # old article addresses -> current ones
    for old, new in REDIRECTS.items():
        h = h.replace(f'href="{old}"', f'href="{new}"')
    # Weebly "Learn More" buttons that never linked anywhere
    h = re.sub(r'<div style="text-align:center"><div></div>\s*<a class="wsite-button[^"]*" href="javascript:;">.*?</a>\s*<div></div></div>', '', h, flags=re.S)
    for old, new in LINK_FIX.items():
        h = h.replace(old, new)

    # protocol-relative links
    h = re.sub(r'(href|src)="//', r'\1="https://', h)
    # Weebly leftovers
    h = re.sub(r'\s*style="width:auto"', '', h)
    h = re.sub(r'\n\s*\n+', '\n', h)
    return h.strip()


def home_cards(h):
    """Turn the home page's Weebly column tables into a grid of cards: title, picture, text."""
    start = h.find('<div><div class="wsite-multicol">')
    if start < 0:
        return h
    region = h[start:]
    cards = []
    for td in re.findall(r'<td[^>]*>(.*?)</td>', region, flags=re.S):
        href = re.search(r'<a href="([^"]+)"', td)
        img = re.search(r'<img src="([^"]+)"', td)
        h2 = re.search(r'<h2[^>]*>(.*?)</h2>', td, flags=re.S)
        txt = re.search(r'<div class="paragraph"[^>]*>(.*?)</div>', td, flags=re.S)
        if not (href and img and h2):
            continue
        title = re.sub(r'<[^>]+>', '', h2.group(1)).replace('\u200b', '').strip()
        text = (txt.group(1) if txt else '').replace('\u200b', '').strip()
        text = re.sub(r'^(<br\s*/?>\s*)+', '', text)
        cards.append(f'<article class="card"><h2><a href="{href.group(1)}">{title}</a></h2>'
                     f'<a class="pic" href="{href.group(1)}" tabindex="-1"><img src="{img.group(1)}" alt="" loading="lazy"></a>'
                     f'<div class="paragraph">{text}</div></article>')
    return h[:start] + '<div class="cards">' + '\n'.join(cards) + '</div>'


def telegram(h):
    def tg(m):
        post, title = m.group(1), m.group(2)
        if preview:
            return (f'<div class="tg"><p class="tg-title">{esc(title)}</p><div class="video"><a href="https://t.me/{post}" target="_blank" rel="noopener">'
                    f'<span class="play">▶</span><span>{"Read" if "announcement" in title else "Watch"} on Telegram<br><small>{"Shows" if "announcement" in title else "Plays"} here on the live site</small></span></a></div></div>')
        return (f'<div class="tg"><p class="tg-title">{esc(title)}</p><script async src="https://telegram.org/js/telegram-widget.js?22" '
                f'data-telegram-post="{post}" data-width="100%" data-userpic="false"></script>'
                f'<noscript><a href="https://t.me/{post}">Watch on Telegram</a></noscript></div>')
    return re.sub(r'<!--TG:([\w/]+):(.*?)-->', tg, h)


HOME_COIN_PARA = ('This transformation will come at the cost of tremendous upheaval. The Keshe Foundation proposes the Keshe Coin, '
    'underpinned by the technology itself, as the solution to help every man, woman and child weather that storm. '
    '<a href="plasma-11---keshe-coin.html">Learn more...</a><br><br>')

HOME_BANNER = '''<div class="hero">
<a class="hero-btn" href="plasma-11---keshe-coin.html"><span class="hero-big">Free for you and every adult in the World: 30 Keshe Coin a year</span><span class="hero-small">valued by the Keshe Foundation at <strong>€30,000 per annum</strong>. Claim your share →</span></a>
</div>
'''


def add_date(h, line):
    tag = f'<p class="dates">{esc(line)}</p>'
    m = re.search(r'</h2>', h)
    return h[:m.end()] + tag + h[m.end():] if m else tag + h


CSS = open(os.path.join(os.path.dirname(__file__), 'site.css')).read()
JS = open(os.path.join(os.path.dirname(__file__), 'site.js')).read()


def page(fname, title, desc, body):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="claude:search" content="The Plasma Revolution website, a set of explanatory articles, application pages, blueprints and technology component pages about Keshe plasma technology. Readers browse articles and watch embedded video teachings. Clean white layout with a centred title and a top menu.">
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://www.plasmarevolution.org/{'' if fname == 'index.html' else fname}">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;700&family=Raleway:wght@300;400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="site.css">
</head>
<body>
<header class="top">
<a class="site" href="index.html">Plasma Revolution</a>
<button type="button" class="burger" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
<nav>{nav(fname)}</nav>
</header>
<main>
{body}
</main>
<footer class="foot">© Plasma Revolution</footer>
<script src="site.js"></script>
</body>
</html>
'''


os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'site.css'), 'w').write(CSS)
open(os.path.join(out, 'site.js'), 'w').write(JS)

for key, p in pages.items():
    if key in REMOVED:
        continue
    fname = 'index.html' if key == '/' else key.lstrip('/')
    src_html = p['html']
    if fname in REMOVE_ITEMS:
        src_html = remove_items(src_html, REMOVE_ITEMS[fname])
    if fname.startswith('plasma-4-'):
        src_html = fix_plasma4(src_html)
    # leftover Weebly template text ("Sed ut perspiciatis…") and the template's "Skill Three" block
    src_html = re.sub(r'<h2[^>]*>(?:<[^>]+>)*Skill Three(?:<[^>]+>)*</h2>\s*', '', src_html)
    src_html = re.sub(r'<div class="paragraph"[^>]*>(?:<span>)?Sed ut perspiciatis.*?</div>\s*', '', src_html, flags=re.S)
    if 'Sed ut perspiciatis' in src_html or 'Skill Three' in src_html:
        raise SystemExit(f'placeholder text left in {fname}')
    src_html = re.sub(r'<div style="text-align:center"><div></div>\s*<a class="wsite-button[^"]*" href="javascript:;">.*?</a>\s*<div></div></div>', '', src_html, flags=re.S)
    # Coils: dead shop link and its sentence removed at the owner's request
    src_html = re.sub(r'<div class="paragraph"[^>]*><span>Good tool for winding together\.\s+Also components may be purchased here:\s*</span><a href="http://www\.dva\.si/page6\.html">.*?</a><br></div>', '<div class="paragraph"></div>', src_html, flags=re.S)
    src_html = remove_items(src_html, [])
    src_html = wrap_images(src_html)
    body = transform(src_html)
    if fname == 'index.html':
        body = home_cards(body).replace('Tokyo University Trails', 'Tokyo University Trials')
        upd = 'These articles have been edited &amp; updated in 2023 to reflect a better understanding of the subject matter after 7 years of study.'
        assert upd in body, 'home update line not found'
        body = body.replace(upd, 'These articles are edited &amp; updated from time to time to reflect a better understanding of the subject matter over years of study.')
        # Keshe Coin banner goes at the top, above the opening bold line
        lead = '<font><strong>The Plasma Revolution is about to change the path of human evolution. </strong></font><br><br>'
        assert lead in body, 'home lead line not found'
        # banner first, then the bold lead line underneath it
        para = '<div class="paragraph" style="text-align:left">' + lead
        assert para in body, 'home lead paragraph not found'
        body = body.replace(para, HOME_BANNER + '<div class="paragraph" style="text-align:left">' + lead + HOME_COIN_PARA, 1)
        p11 = 'plasma-11---keshe-coin.html'
        body = re.sub(r'</article></div>$', '</article>\n<article class="card"><h2><a href="' + p11 + '">Plasma 11 - The Keshe Coin in Exchange for Peace</a></h2>'
                      '<a class="pic" href="' + p11 + '" tabindex="-1"><img src="uploads/keshe-coin/keshe-coin-card.jpg" alt="" loading="lazy"></a>'
                      '<div class="paragraph">A lifetime allocation of Keshe Coins for every human being who registers, free of charge – how it works and how to take part.</div></article></div>', body)
    if fname == 'plasma-8---can-plasma-water-resolve-diabetes-aids--cancer.html':
        # owner's edit (Dec 2026): update note reworded, spaceship-unit price paragraph removed
        new = ('<font>Update 30th October 2019: The best place to learn the basics is now: </font>'
               '<a href="https://keshe.foundation/education/public-teachings">https://keshe.foundation/education/public-teachings</a><br><br>')
        body, n = re.subn(r'<font>Update 30th October 2019:\s+The best place to learn the basics are now:.*?March 1st 2020\.</font><br>',
                          new, body, flags=re.S)
        assert n == 1, 'Plasma 8 update note not found'
    if fname in DATES:
        body = add_date(body, DATES[fname])
    title = p['title'] or 'Plasma Revolution'
    if 'Sed ut perspiciatis' in p.get('desc', ''):
        p['desc'] = ''
    p['desc'] = (p.get('desc', '').replace('http://www.transformacomm.com/en/index.htm', 'https://keshebrasil.com/english-transcriptions/')
                 .replace('https://en.kfwiki.org/wiki/KF_Wiki', 'https://keshe.foundation/education/public-teachings')
                 .replace('July 1016', 'July 2016'))
    open(os.path.join(out, fname), 'w').write(page(fname, title, p.get('desc', ''), body))

# new pages written for this site (not from the Weebly backup)
NEW_PAGES = {'plasma-11---keshe-coin.html': ('Plasma 11 - The Keshe Coin - Plasma Revolution',
             'The Keshe Coin: a lifetime allocation of coins for every person who registers, free of charge. How it works, the rules, and how to register.',
             'plasma11.html')}
for fname, (title, desc, srcfile) in NEW_PAGES.items():
    body = open(os.path.join(os.path.dirname(__file__), srcfile)).read()
    lite_page = True
    body = transform(telegram(body))
    lite_page = False
    if fname in DATES:
        body = add_date(body, DATES[fname])
    open(os.path.join(out, fname), 'w').write(page(fname, title, desc, body))
extra = os.path.join(os.path.dirname(__file__), 'extra')
if os.path.isdir(extra):
    shutil.copytree(extra, out, dirs_exist_ok=True)

for old, new in REDIRECTS.items():
    open(os.path.join(out, old), 'w').write(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Page moved</title>
<meta name="claude:search" content="Redirect page that forwards an old Plasma Revolution article address to its current page.">
<meta http-equiv="refresh" content="0; url={new}"><link rel="canonical" href="https://www.plasmarevolution.org/{new}">
</head><body><p>This page has moved. <a href="{new}">Continue here</a>.</p></body></html>
''')

for path, du in b['files'].items():
    rel = path.lstrip('/')
    full = os.path.join(out, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'wb').write(base64.b64decode(du.split(',', 1)[1]))

for icon in ('favicon.ico', 'favicon-32.png', 'icon-192.png', 'apple-touch-icon.png'):
    shutil.copy(os.path.join(os.path.dirname(__file__), 'icons', icon), os.path.join(out, icon))

if not preview:
    open(os.path.join(out, 'CNAME'), 'w').write('www.plasmarevolution.org\n')
    open(os.path.join(out, '.nojekyll'), 'w').write('')
    open(os.path.join(out, '404.html'), 'w').write(page('404.html', 'Page not found - Plasma Revolution', '',
        '<h2>Page not found</h2><p>Sorry, that page doesn’t exist. <a href="index.html">Go to the home page</a>.</p>'))
print('built', out)
