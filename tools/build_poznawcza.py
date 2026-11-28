"""Psychologia poznawcza w nowym układzie (jak kliniczna W3–W5).

Treść: tools/src/poznawcza.html (rozdziały = <section class="chapter">).
Dodatki: tools/src/poznawcza_extra.html
  <unit id="rozdzial-3"><lead>…</lead><map>…schemat-mapa…</map></unit>
  <part before="r3-1">A. Funkcje i mechanizmy</part>
  <sec id="r3-1"><tldr>…</tldr><figure class="sch">…</figure></sec>

Każdy rozdział → <h2 id> + „W skrócie” + schematy + sekcje rozwijane:
  details.block → details.sec, <h3> otwiera nową sekcję rozwijaną,
  krótki wstęp przed pierwszą sekcją zostaje widoczny, dłuższy trafia do „Podstawy”.
Wywoływane z build_units.py (build_poznawcza)."""
import copy, html, re
from bs4 import BeautifulSoup, NavigableString, Tag

LEAD_MAX = 900          # tyle znaków wstępu zostaje widoczne bez rozwijania
SKIP = re.compile(r"^(syl-|pytania|c\d-syl)")


def esc(t):
    return html.escape(t, quote=True)


def _txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True))


def load_extra(path):
    if not path.exists():
        return {}, {}, {}
    x = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    secs = {s["id"]: s for s in x.find_all("sec")}
    parts = {p["before"]: p.decode_contents().strip() for p in x.find_all("part")}
    units = {u["id"]: u for u in x.find_all("unit")}
    return secs, parts, units


def _inner(el):
    return "".join(str(c) for c in el.contents)


def _sec(summary_html, body_nodes, cls=""):
    body = "".join(str(n) for n in body_nodes).strip()
    c = "sec" + (" " + cls if cls else "")
    return f'<details class="{c}">\n<summary>{summary_html}</summary>\n<div class="body">\n{body}\n</div>\n</details>'


def convert_chapter(ch):
    """Zwraca (widoczny wstęp, [sekcje rozwijane]) jako HTML."""
    head = ch.find("div", class_="chapter-head", recursive=False)
    kids = [k for k in ch.contents if not (isinstance(k, NavigableString) and not k.strip())]
    if head in kids:
        kids.remove(head)
    lead, groups, cur = [], [], None
    for k in kids:
        if isinstance(k, NavigableString):
            if not str(k).strip() or str(k).strip().startswith("<!--"):
                continue
        if isinstance(k, Tag) and k.name == "details" and "block" in (k.get("class") or []):
            cur = None
            summ = k.find("summary")
            kind = summ.find(class_="kind") if summ else None
            if kind:
                kind.name = "span"
                kind["class"] = ["kind"]
            inner = k.find("div", class_="inner") or k
            nodes = [c for c in inner.contents if c is not summ]
            groups.append(_sec(_inner(summ) if summ else "Więcej", nodes,
                               "ramka" if "ramka" in k["class"] else ""))
            continue
        if isinstance(k, Tag) and k.name == "h3":
            cur = {"sum": _inner(k), "nodes": []}
            groups.append(cur)
            continue
        if cur is not None:
            cur["nodes"].append(k)
        else:
            lead.append(k)
    out = [g if isinstance(g, str) else _sec(g["sum"], g["nodes"]) for g in groups]
    lead_len = sum(len(_txt(n)) if isinstance(n, Tag) else len(str(n)) for n in lead)
    if lead and lead_len > LEAD_MAX:
        out.insert(0, _sec("Podstawy", lead))
        lead = []
    return "\n".join(str(n) for n in lead), out


def page(subj, unit, units, src_soup, extra, footer_html, head_extra=""):
    secs, parts, uextra = extra
    d = src_soup.find(id=unit["key"])
    body = d.select_one(".unit-body")
    h = subj["hsl"]
    ue = uextra.get(unit["key"])
    out = []
    # wymagania z sylabusa → ramka na górze
    syl = body.find("section", id=re.compile(r"^(syl-|c\d-syl)"))
    if syl is not None:
        key = syl.find("div", class_="key")
        ul = key.find("ul", class_="syl") if key else None
        flag = syl.find("div", class_="flag")
        if flag is not None:
            out.append(str(flag))
        if ul is not None:
            out.append(f'<div class="must syl-box">\n<p class="must-h">Wymagania z sylabusa</p>\n{ul}\n</div>')
        elif key is not None:
            out.append(str(key))
    if ue is not None and ue.find("lead"):
        out.append(f'<p class="tldr"><span class="lbl">Jak czytać</span> {_inner(ue.find("lead"))}</p>')
    if ue is not None and ue.find("map"):
        out.append(_inner(ue.find("map")))
    n = 0
    for ch in body.find_all("section", class_="chapter", recursive=False):
        cid = ch.get("id", "")
        if SKIP.match(cid):
            continue
        n += 1
        if cid in parts:
            out.append(f'<p class="sch-part">{parts[cid]}</p>')
        h2 = ch.find("h2")
        num = ch.select_one(".chapter-head .num")
        num = num.get_text(strip=True) if num else ""
        num = num or "•"
        out.append(f'<!-- {n} -->\n<h2 id="{esc(cid)}" data-num="{esc(num)}">{_inner(h2)}</h2>')
        se = secs.get(cid)
        if se is not None and se.find("tldr"):
            out.append(f'<p class="tldr"><span class="lbl">W skrócie</span> {_inner(se.find("tldr"))}</p>')
        if se is not None:
            for f in se.find_all("figure", recursive=False):
                out.append(str(f))
        lead, groups = convert_chapter(ch)
        if lead:
            out.append(f'<div class="lead">\n{lead}\n</div>')
        out.extend(groups)
    main = "\n".join(out)
    # tylko pierwsza sekcja rozwijana otwarta
    main = main.replace('<details class="sec', '<details open="" class="sec', 1)
    seq = [u for u in units if u["kind"] not in ("info", "sum")]
    i = seq.index(unit)
    prev = seq[i - 1] if i > 0 else None
    nxt = seq[i + 1] if i < len(seq) - 1 else None
    pager = '<nav class="st-pager" aria-label="Części przedmiotu">'
    pager += (f'<a class="prev" href="{prev["file"]}"><span>Poprzednia</span><b>{esc(prev["label"])}</b><i>{esc(prev["title"])}</i></a>' if prev else "<span></span>")
    pager += (f'<a class="next" href="{nxt["file"]}"><span>Następna</span><b>{esc(nxt["label"])}</b><i>{esc(nxt["title"])}</i></a>' if nxt else "<span></span>")
    pager += "</nav>"
    links = f'<a class="btn" href="test.html#{unit["file"]}">Test z tego materiału</a>'
    if unit.get("models"):
        links += f'<a class="btn" href="{unit["models"]}">Mapa modeli i teorii</a>'
    meta = ""
    if unit.get("src"):
        meta += f'<p class="meta">{esc(unit["src"])}</p>'
    if unit.get("sub"):
        meta += f'<p class="meta">{esc(unit["sub"])}</p>'
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1, viewport-fit=cover" name="viewport"/>
<meta content="noindex, nofollow" name="robots"/>
<title>{esc(unit["label"])} · {esc(unit["title"])} · {esc(subj["name"])}</title>
<link href="../assets/icon-180.png" rel="apple-touch-icon"/>
<link href="../assets/study.css" rel="stylesheet"/>
<style>:root{{--st-h:{h[0]};--st-s:{h[1]}%;--st-l:{h[2]}%}}</style>{head_extra}
</head>
<body>
<div class="page pz">
<header class="hero">
<h1>{esc(unit["title"])}</h1>
{meta}
<div class="links">{links}</div>
</header>
<main>
{main}
{pager}
<footer class="sources">
{footer_html}
</footer>
</main>
</div>
<script data-back="./" data-back-label="{esc(subj["short"])}" data-home="../" data-title="{esc(unit["label"])}" src="../assets/reader.js"></script>
</body>
</html>
"""
