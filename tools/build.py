#!/usr/bin/env python3
"""Regenerate the data-driven pages of huxulin1993.github.io.

    python3 tools/build.py            # regenerate publications/patents/honors + nav

Source of truth is data/*.json. Hand-edit the JSON, run this, commit.
The biweekly monitor job updates the JSON and calls this script.
"""
import hashlib
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

NAV = [
    ("index.html", "Home"),
    ("about.html", "About"),
    ("research.html", "Research"),
    ("projects.html", "Projects"),
    ("publications.html", "Publications"),
    ("patents.html", "Patents"),
    ("honors.html", "Honors"),
    ("contact.html", "Contact"),
]

FOOTER = """<footer class="footer">
  <div class="container">
    <div>&copy; Xulin Hu. Academic profile website prepared from user-provided materials.</div>
    <div>This draft is designed for revision and direct deployment as a static site.</div>
  </div>
</footer>

</body>
</html>
"""


ZH_URL = "https://huxulin1993.github.io/zh/"


def nav_html(active):
    lines = "".join(
        '<a href="%s"%s>%s</a>\n' % (href, ' class="active"' if href == active else ' class=""', label)
        for href, label in NAV
    )
    return ('<header class="site-header">\n'
            '  <div class="container header-inner">\n'
            '    <div class="brand">\n'
            '      <a href="index.html">\n'
            '        <div class="name">Xulin Hu</div>\n'
            '        <div class="sub">%s</div>\n'
            '      </a>\n'
            '    </div>\n'
            '    <nav class="nav" aria-label="Primary">\n'
            '      %s'
            '      <a class="lang" href="%s" title="中文主页" lang="zh-CN">中文</a>\n'
            '    </nav>\n'
            '  </div>\n'
            '</header>\n' % (SUB.get(active, "Academic Website"), lines, ZH_URL))


SUB = {
    "index.html": "Academic Website",
    "about.html": "Academic Website",
    "research.html": "Scholar Profile",
    "projects.html": "Scholar Profile",
    "publications.html": "Scholar Profile",
    "patents.html": "Scholar Profile",
    "honors.html": "Scholar Profile",
    "contact.html": "Scholar Profile",
}


def page(title, active, body, description=None):
    meta = ('  <meta name="description" content="%s" />\n' % description) if description else ""
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n'
            '  <meta charset="UTF-8" />\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
            '  <title>%s</title>\n%s'
            '  <link rel="stylesheet" href="styles.css?v=%s" />\n'
            '</head>\n<body>\n\n%s\n<main class="container">\n%s</main>\n\n%s'
            % (title, meta, css_ver(), nav_html(active), body, FOOTER))


def css_ver():
    """Short hash of styles.css. Appended to the <link> so a CSS change busts the
    browser cache (and the GitHub Pages CDN, which serves max-age=600) without the
    reader needing a hard refresh."""
    h = hashlib.md5(open(os.path.join(ROOT, "styles.css"), "rb").read()).hexdigest()[:8]
    return h


def esc(s):
    """Escape for HTML.

    Unescape first so the result is correct whether the data holds plain text
    ('Materials & Design') or a stray entity from a scraped source
    ('Materials &amp; Design'). Without this, entity-laden data gets escaped a
    second time and the page shows a literal '&amp;'.
    """
    s = html.unescape(str(s or "")).replace("\xa0", " ")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- publications
def load_selected():
    p = os.path.join(DATA, "selected.json")
    if not os.path.exists(p):
        return []
    return json.load(open(p, encoding="utf-8"))["selected"]


def selected_ol(indent="        "):
    """Render the five Selected Publications as list items (no IF annotations)."""
    lines = [indent + "<ol class=\"pub-list\">"]
    for r in load_selected():
        note = (" <em>(%s)</em>" % esc(r["note"])) if r.get("note") else ""
        lines.append(indent + "  <li>%s%s</li>" % (esc(r["text"]), note))
    lines.append(indent + "</ol>")
    return "\n".join(lines)


def build_publications():
    d = json.load(open(os.path.join(DATA, "publications.json"), encoding="utf-8"))
    years = d["years"]
    out = ['<h1>Publications</h1>\n']
    out.append('<section class="section">\n  <h2>Representative Publications</h2>\n'
               '  <p class="section-intro">Five representative papers where Xulin Hu '
               'is first, co-first or corresponding author, ranked by journal impact factor. '
               'The full list follows below.</p>\n')
    out.append(selected_ol("  ") + "\n")
    out.append('</section>\n')

    total = sum(len(v) for v in years.values())
    out.append('<section class="section">\n  <h2>Full Publication List</h2>\n'
               '  <p class="section-intro">%d entries, grouped by year. '
               'Most recent first.</p>\n' % total)
    for y in sorted(years, key=lambda x: -int(x)):
        out.append('  <div class="year-block">\n    <h3 class="year-title">%s</h3>\n'
                   '    <ol class="pub-list">\n' % y)
        for e in years[y]:
            # esc(), not raw: the full list used to be inserted unescaped while the
            # representative list was escaped, so the same citation rendered
            # differently on the two lists (and differently again on the Chinese site).
            out.append('      <li>%s</li>\n' % esc(e))
        out.append('    </ol>\n  </div>\n')
    out.append('</section>\n\n<p class="notice"><strong>*</strong> Corresponding author; '
               '<strong>#</strong> Equal contribution.</p>\n')
    return page("Publications | Xulin Hu", "publications.html", "".join(out),
                "Publications of Xulin Hu, Associate Professor at Chengdu University.")


# --------------------------------------------------------------------- patents
def build_patents():
    d = json.load(open(os.path.join(DATA, "patents.json"), encoding="utf-8"))
    ps = sorted(d["patents"], key=lambda x: x["filing_date"], reverse=True)
    out = ['<h1>Patents</h1>\n<section class="section">\n'
           '  <p class="section-intro">Chinese invention patents listing Xulin Hu as an '
           'inventor. Source: Google Patents (inventor search), verified %s.</p>\n'
           '  <div class="grid-2">\n' % d.get("verified", "2026-12")]
    for x in ps:
        granted = "Granted" in x.get("status", "")
        out.append(
            '    <article class="card project-card">\n'
            '      <div class="project-meta">\n'
            '        <span class="badge">%s</span>\n'
            '        <span class="badge">%s</span>\n'
            '      </div>\n'
            '      <h4>%s</h4>\n'
            '      <p><strong>%s</strong></p>\n'
            '      <p class="muted">Inventors: %s</p>\n'
            '      <p class="muted">Filed %s &middot; Published %s%s</p>\n'
            '    </article>\n'
            % (x["number"], "Granted" if granted else "Application",
               esc(x.get("title_en") or ""), esc(x.get("assignee_en") or x.get("assignee") or ""),
               esc(", ".join(x.get("inventors_en") or [])),
               x["filing_date"], x["publication_date"],
               (" &middot; Granted " + x["grant_date"]) if x.get("grant_date") else "")
        )
    out.append('  </div>\n</section>\n\n'
               '<p class="notice">%s</p>\n' % esc(d.get("note", "")))
    return page("Patents | Xulin Hu", "patents.html", "".join(out),
                "Patents of Xulin Hu, Chengdu University.")


# -------------------------------------------------------------------- honors
def _award_cards(awards):
    out = []
    for a in awards:
        out.append('    <article class="card project-card">\n      <div class="project-meta">\n')
        for m in (a.get("year"), a.get("role_en")):
            if m and m != "\u2014":
                out.append('        <span class="badge">%s</span>\n' % esc(m))
        out.append('      </div>\n      <h4>%s</h4>\n' % esc(a.get("title_en") or ""))
        if a.get("work_en"):
            out.append('      <p>%s</p>\n' % esc(a["work_en"]))
        if a.get("members_en"):
            out.append('      <p class="muted">Team: %s</p>\n' % esc(", ".join(a["members_en"])))
        if a.get("note"):
            out.append('      <p class="muted">%s</p>\n' % esc(a["note"]))
        out.append('    </article>\n')
    return out


def build_honors():
    d = json.load(open(os.path.join(DATA, "honors.json"), encoding="utf-8"))
    out = ['<h1>Honors &amp; Service</h1>\n']

    # His own awards and awards won by teams he supervised are different things and must
    # never share a list -- a reader cannot tell them apart otherwise.
    own = [a for a in d.get("awards", []) if a.get("category") == "own"]
    student = [a for a in d.get("awards", []) if a.get("category") != "own"]
    if own:
        out.append('<section class="section">\n  <h2>Awards &amp; Honors</h2>\n'
                   '  <div class="grid-2">\n')
        out += _award_cards(own)
        out.append('  </div>\n</section>\n')
    if student:
        out.append('<section class="section">\n  <h2>Awards Won by Supervised Student Teams</h2>\n'
                   '  <p class="section-intro">Competitions and programmes in which Xulin Hu '
                   'served as supervising instructor.</p>\n  <div class="grid-2">\n')
        out += _award_cards(student)
        out.append('  </div>\n</section>\n')

    out.append('<section class="section">\n  <h2>Editorial Roles</h2>\n'
               '  <p class="section-intro">Editorial and early-career editorial board service.</p>\n'
               '  <div class="card panel">\n    <ul class="list-clean">\n')
    for e in d["editorial"]:
        out.append('      <li><strong>%s</strong> &middot; %s</li>\n'
                   % (esc(e["journal"]), esc(e.get("role_en") or e.get("role") or "")))
    out.append('    </ul>\n  </div>\n</section>\n')

    out.append('<section class="section">\n  <h2>Professional Service</h2>\n'
               '  <p class="section-intro">Society committees and advisory appointments.</p>\n'
               '  <div class="card panel">\n    <ul class="list-clean">\n')
    for s in d["service"]:
        out.append('      <li><strong>%s</strong> &middot; %s</li>\n'
                   % (esc(s.get("org_en") or s["org"]), esc(s.get("role_en") or s.get("role") or "")))
    out.append('    </ul>\n  </div>\n</section>\n')

    if d.get("media"):
        out.append('<section class="section">\n  <h2>Media Coverage</h2>\n'
                   '  <p class="section-intro">Press and university news items covering this work.</p>\n'
                   '  <div class="grid-2">\n')
        for m in sorted(d["media"], key=lambda x: -int(x.get("year") or 0)):
            out.append('    <article class="card project-card">\n      <div class="project-meta">\n'
                       '        <span class="badge">%s</span>\n        <span class="badge">%s</span>\n'
                       '      </div>\n      <h4>%s</h4>\n'
                       '      <p><a href="%s">Read the item</a></p>\n    </article>\n'
                       % (esc(m.get("year") or ""), esc(m.get("outlet_en") or m.get("outlet") or ""),
                          esc(m.get("title_en") or ""), esc(m.get("url") or "#")))
        out.append('  </div>\n</section>\n')

    if d.get("talks"):
        out.append('<section class="section">\n  <h2>Invited Talks</h2>\n'
                   '  <div class="card panel">\n    <ul class="list-clean">\n')
        for tk in d["talks"]:
            out.append('      <li><strong>%s</strong> &middot; %s%s</li>\n'
                       % (esc(tk.get("title_en") or ""), esc(tk.get("venue") or ""),
                          (" &mdash; " + esc(tk.get("year") or "")) if tk.get("year") else ""))
        out.append('    </ul>\n  </div>\n</section>\n')

    t = d["training"]
    out.append('<section class="section">\n  <h2>Student Training</h2>\n'
               '  <div class="card panel">\n    <p>%s</p>\n  </div>\n</section>\n' % esc(t["en"]))

    return page("Honors & Service | Xulin Hu", "honors.html", "".join(out),
                "Honors, editorial roles and professional service of Xulin Hu.")


# -------------------------------------------------------------------- projects
def build_projects():
    d = json.load(open(os.path.join(DATA, "projects.json"), encoding="utf-8"))
    out = ['<h1>Funded Projects</h1>\n<section class="section">\n'
           '  <p class="section-intro">Externally funded projects led by Xulin Hu as '
           'principal investigator.</p>\n  <div class="grid-2">\n']
    for pr in sorted(d, key=lambda x: (-int(x.get("year") or 0), x.get("title") or "")):
        out.append('    <article class="card project-card">\n      <div class="project-meta">\n')
        for b in (pr.get("year"), pr.get("role")):
            if b:
                out.append('        <span class="badge">%s</span>\n' % esc(b))
        out.append('      </div>\n      <h4>%s</h4>\n      <p>%s</p>\n'
                   '      <p class="muted">%s</p>\n    </article>\n'
                   % (esc(pr.get("title") or ""), esc(pr.get("desc") or ""), esc(pr.get("grant") or "")))
    out.append('  </div>\n</section>\n')
    return page("Projects | Xulin Hu", "projects.html", "".join(out),
                "Funded projects of Xulin Hu, Chengdu University.")


# ------------------------------------------------------------------- nav patch
def patch_css_link():
    """Point every page's stylesheet link at the current styles.css version."""
    v = css_ver()
    changed = []
    for f in ("index.html", "about.html", "research.html", "projects.html",
              "publications.html", "patents.html", "honors.html", "contact.html"):
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        src = open(p, encoding="utf-8").read()
        new = re.sub(r'href="styles\.css(?:\?v=[0-9a-f]+)?"', 'href="styles.css?v=%s"' % v, src)
        if new != src:
            open(p, "w", encoding="utf-8").write(new)
            changed.append(f)
    return changed


def patch_nav():
    changed = []
    for href, _ in NAV:
        p = os.path.join(ROOT, href)
        if not os.path.exists(p):
            continue
        src = open(p, encoding="utf-8").read()
        m = re.search(r'<header class="site-header">.*?</header>\n', src, re.S)
        if not m:
            continue
        new = src[:m.start()] + nav_html(href) + src[m.end():]
        if new != src:
            open(p, "w", encoding="utf-8").write(new)
            changed.append(href)
    return changed


def patch_about():
    """Fill the SERVICE / EDITORIAL / count markers in about.html from data, so the
    About page cannot drift out of sync with the Honors page."""
    p = os.path.join(ROOT, "about.html")
    src = open(p, encoding="utf-8").read()
    if "SERVICE:START" not in src:
        return False
    h = json.load(open(os.path.join(DATA, "honors.json"), encoding="utf-8"))

    service = "\n".join(
        '            <li>%s, %s</li>' % (esc(s.get("role_en") or s.get("role") or ""),
                                          esc(s.get("org_en") or s["org"]))
        for s in h.get("service", []))
    src = re.sub(r"(<!-- SERVICE:START -->).*?(<!-- SERVICE:END -->)",
                 lambda m: m.group(1) + "\n" + service + "\n          " + m.group(2),
                 src, flags=re.S)

    # Editorial roles only -- research achievements belong elsewhere and were previously
    # glued onto this panel, which made the section unreadable.
    ed = [e for e in h.get("editorial", [])]
    ed_html = ("\n            <p>Serves on the editorial board or early-career editorial board "
               "of the following journals.</p>\n            <ul class=\"list-clean\">\n"
               + "\n".join('              <li><strong>%s</strong> &middot; %s</li>'
                            % (esc(e["journal"]), esc(e.get("role_en") or e.get("role") or ""))
                            for e in ed)
               + "\n            </ul>\n            <p><a href=\"honors.html\">Full honours "
                 "and service record &rarr;</a></p>\n          ")
    src = re.sub(r"(<!-- EDITORIAL:START -->).*?(<!-- EDITORIAL:END -->)",
                 lambda m: m.group(1) + ed_html + m.group(2), src, flags=re.S)

    pubs = json.load(open(os.path.join(DATA, "publications.json"), encoding="utf-8"))
    total = sum(len(v) for v in pubs["years"].values())
    projects = len(json.load(open(os.path.join(DATA, "projects.json"), encoding="utf-8")))
    src = re.sub(r"<!-- PUBS_COUNT -->.*?<!-- /PUBS_COUNT -->", "%d" % total, src, flags=re.S)
    src = re.sub(r"<!-- PROJ_COUNT -->.*?<!-- /PROJ_COUNT -->", "%d" % projects, src, flags=re.S)
    open(p, "w", encoding="utf-8").write(src)
    return True


def patch_index():
    """Fill the SELECTED and STATS markers in index.html so the front page tracks
    the same data as the publications page."""
    p = os.path.join(ROOT, "index.html")
    src = open(p, encoding="utf-8").read()
    if "SELECTED:START" not in src or "STATS:START" not in src:
        return False
    sel = load_selected()
    src = re.sub(r"(<!-- SELECTED:START -->).*?(<!-- SELECTED:END -->)",
                 lambda m: m.group(1) + "\n" + selected_ol("        ") + "\n        " + m.group(2),
                 src, flags=re.S)

    pubs = json.load(open(os.path.join(DATA, "publications.json"), encoding="utf-8"))
    total = sum(len(v) for v in pubs["years"].values())
    meta = json.load(open(os.path.join(DATA, "paper_meta.json"), encoding="utf-8")) \
        if os.path.exists(os.path.join(DATA, "paper_meta.json")) else []
    highly = sum(1 for r in meta if (r.get("cited") or 0) >= 100)
    nbe = sum(1 for r in meta if "Nature Biomedical Engineering" in (r.get("journal") or ""))
    projects = len(json.load(open(os.path.join(DATA, "projects.json"), encoding="utf-8")))
    # NOTE: .container and .stats are deliberately on SEPARATE elements. Combined on
    # one element, .stats' margin shorthand overwrites .container's `margin:0 auto` and
    # the row renders flush left. Keeping them apart means an old cached stylesheet
    # still renders correctly.
    stats = (
        '    <div class="container">\n      <div class="stats">\n'
        '      <div class="card stat"><div class="stat-num">%d</div>'
        '<div class="stat-label">Nature Biomedical Engineering<br>(accepted %s)</div></div>\n'
        '      <div class="card stat"><div class="stat-num">%d</div>'
        '<div class="stat-label">Journal Papers</div></div>\n'
        '      <div class="card stat"><div class="stat-num">%d</div>'
        '<div class="stat-label">Highly Cited Papers</div></div>\n'
        '      <div class="card stat"><div class="stat-num">%d</div>'
        '<div class="stat-label">Funded Projects<br>as PI</div></div>\n'
        '      </div>\n    </div>' % (nbe, (sel[1]["year"] if len(sel) > 1 else ""), total, highly, projects))
    src = re.sub(r"<!-- PUBS_COUNT -->.*?<!-- /PUBS_COUNT -->", "%d" % total, src, flags=re.S)
    src = re.sub(r"<!-- PROJ_COUNT -->.*?<!-- /PROJ_COUNT -->", "%d" % projects, src, flags=re.S)
    src = re.sub(r"<!-- STATS:START -->.*?<!-- STATS:END -->",
                 lambda m: "<!-- STATS:START -->\n" + stats + "\n    <!-- STATS:END -->",
                 src, flags=re.S)
    open(p, "w", encoding="utf-8").write(src)
    return True


if __name__ == "__main__":
    open(os.path.join(ROOT, "publications.html"), "w", encoding="utf-8").write(build_publications())
    open(os.path.join(ROOT, "patents.html"), "w", encoding="utf-8").write(build_patents())
    open(os.path.join(ROOT, "honors.html"), "w", encoding="utf-8").write(build_honors())
    open(os.path.join(ROOT, "projects.html"), "w", encoding="utf-8").write(build_projects())
    print("generated: publications.html, patents.html, honors.html, projects.html")
    print("index.html patched:", patch_index())
    print("about.html patched:", patch_about())

    # The site is English-only. Chinese belongs in data/*.json (it is the source of
    # truth and stays verifiable), never in the rendered pages. Fail loudly if it leaks.
    # The one intended exception is the language switcher, whose label is Chinese on
    # purpose -- strip that element before scanning.
    cjk = re.compile(r"[\u4e00-\u9fff]")
    switcher = re.compile(r'<a class="lang".*?</a>', re.S)
    leaks = []
    for f in ("index.html", "about.html", "research.html", "projects.html",
              "publications.html", "patents.html", "honors.html", "contact.html"):
        path = os.path.join(ROOT, f)
        if not os.path.exists(path):
            continue
        body = switcher.sub("", open(path, encoding="utf-8").read())
        found = cjk.findall(body)
        if found:
            leaks.append("%s (%d chars, e.g. %s)" % (f, len(found), "".join(found[:8])))
    print("CJK leak check:", "clean" if not leaks else "FOUND -> " + "; ".join(leaks))
    print("nav patched in:", ", ".join(patch_nav()))
    print("css link versioned in:", ", ".join(patch_css_link()))
