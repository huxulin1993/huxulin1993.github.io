#!/usr/bin/env python3
"""Choose the five Selected Publications shown on the site.

Rule: among papers where Xulin Hu is first, co-first or corresponding author,
rank by journal impact factor (data/journal_metrics.json) and break ties by
citation count. Accepted-but-unpublished papers are included and flagged.

Run after the monitor updates its baseline:

    python3 tools/pick_selected.py

Writes data/selected.json (rendered by tools/build.py) and data/paper_meta.json
(the full ranking, kept for audit — so a wrong IF is visible, not invisible).
"""
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
BASELINE = "/opt/data/hu_xulin/baseline.json"
TOP_N = 5

# journal name -> metrics key
ALIASES = {
    "international journal of bioprinting": "International Journal of Bioprinting",
    "small": "Small",
    "science advances": "Science Advances",
    "adv. funct. mater.": "Advanced Functional Materials",
    "chemical engineering journal": "Chemical Engineering Journal",
    "materials today bio": "Materials Today Bio",
    "molecular biomedicine": "Molecular Biomedicine",
}


def norm_journal(j):
    j = (j or "").strip()
    j = re.sub(r"\s*\([^)]*\)\s*$", "", j)          # drop "(Weinheim an der Bergstrasse, Germany)"
    j = re.sub(r"\s+", " ", j)
    return j


def key_for(j, metrics):
    n = norm_journal(j)
    if n in metrics:
        return n
    low = n.lower()
    if low in ALIASES and ALIASES[low] in metrics:
        return ALIASES[low]
    for k in metrics:
        if k.lower() == low:
            return k
    for k in metrics:                                # loose: leading words match
        if low and (low.startswith(k.lower()[:18]) or k.lower().startswith(low[:18])):
            return k
    return None


def norm_title(t):
    t = unicodedata.normalize("NFKD", t or "").lower()
    return re.sub(r"[^a-z0-9]", "", t)


def clean_title(t):
    t = t or ""
    m = re.match(r"^\d{2,4}(?=[A-Z])", t)
    return t[m.end():] if m else t


def cite(v):
    au = v.get("authors") or []
    if not au:
        return None
    names = []
    for a in au:
        nm = a
        if a.lower() in ("xulin hu", "hu xulin"):
            nm = a + ("#" if v.get("site_cofirst") else "") + \
                 ("*" if (v.get("site_corr") or v.get("oa_corr")) else "")
        names.append(nm)
    bits = [str(b) for b in (v.get("volume"), v.get("first_page")) if b]
    ref = (v.get("journal") or "").strip() + ". " + str(v.get("year") or "") + \
          ((", " + ", ".join(bits)) if bits else "")
    return "%s. %s. %s." % (", ".join(names), clean_title(v.get("title")).rstrip("."), ref)


def role_of(v):
    if v.get("site_corr") or v.get("oa_corr"):
        return "corresponding"
    if v.get("pos") == 1:
        return "co-first" if v.get("site_cofirst") else "first"
    if v.get("site_cofirst"):
        return "co-first"
    return None


def main():
    base = json.load(open(BASELINE, encoding="utf-8"))
    metrics = json.load(open(os.path.join(DATA, "journal_metrics.json"),
                             encoding="utf-8"))["metrics"]

    ranked, skipped = [], []
    for k, v in base.items():
        role = role_of(v)
        if not role:
            continue
        if v.get("status"):                          # accepted, not yet published
            jk = key_for(v.get("journal"), metrics)
            m = metrics.get(jk, {}) if jk else {}
            # An accepted-but-unpublished record has no structured author list, so the
            # citation is assembled from the raw author string the author supplied.
            authors = v.get("authors_str") or ", ".join(v.get("authors") or [])
            body = clean_title(v.get("title")).rstrip(".")
            text = ("%s. %s. %s." % (authors, body, v.get("journal"))) if authors else body
            ranked.append(dict(doi=None, journal=v.get("journal"), year=v.get("year"),
                               if_=m.get("if"), role=role, cited=None, text=text,
                               note="accepted %s, not yet published" % v.get("year"),
                               title=body))
            continue
        jk = key_for(v.get("journal"), metrics)
        m = metrics.get(jk, {}) if jk else {}
        if m.get("if") is None:
            skipped.append((v.get("journal"), clean_title(v.get("title"))[:70]))
            continue
        ranked.append(dict(doi=v.get("doi"), journal=v.get("journal"), year=v.get("year"),
                           if_=m["if"], role=role, cited=v.get("cited"),
                           text=cite(v) or clean_title(v.get("title")),
                           note=None, title=clean_title(v.get("title"))))

    ranked.sort(key=lambda r: (-(r["if_"] or 0), -(r["cited"] or 0)))

    # An accepted-but-unpublished placeholder and its published twin are the same paper.
    # Keep the published one (it has a DOI); otherwise the paper is listed twice and the
    # ranking effectively counts it twice, pushing a genuine paper out of the top five.
    seen, deduped = {}, []
    for r in ranked:
        k = norm_title(r.get("title"))
        prev = seen.get(k)
        if prev is None:
            seen[k] = r
            deduped.append(r)
        elif prev.get("doi") is None and r.get("doi") is not None:
            deduped[deduped.index(prev)] = r
            seen[k] = r
    ranked = deduped
    sel = ranked[:TOP_N]

    json.dump(dict(note="Generated by tools/pick_selected.py — do not hand-edit; "
                        "edit data/journal_metrics.json instead.",
                   rule="first / co-first / corresponding author, ranked by journal impact factor",
                   generated_ranked=ranked, selected=sel),
              open(os.path.join(DATA, "selected.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(ranked, open(os.path.join(DATA, "paper_meta.json"), "w"),
              ensure_ascii=False, indent=1)

    print("ranked %d own-author papers; %d skipped for unknown impact factor"
          % (len(ranked), len(skipped)))
    for i, r in enumerate(sel, 1):
        print("  %d. IF %-5s %-9s %s" % (i, r["if_"], r["role"], (r["journal"] or "")[:38]))
        print("       %s" % (r["title"] or "")[:88])
    if skipped:
        print("skipped journals (no verified IF):",
              ", ".join(sorted({s[0] for s in skipped if s[0]})))


if __name__ == "__main__":
    main()
