#!/usr/bin/env python3
"""Tryb offline (np. kolokwium w trybie samolotowym).

1. Zapisuje sw.js (service worker) z listą plików do zapisania w telefonie przy
   pierwszej wizycie: cały przedmiot z OFFLINE_DIRS, strona główna i wszystkie assets/.
   Nazwa pamięci podręcznej zawiera skrót treści tych plików, więc po każdej zmianie
   notatek telefon przy następnej wizycie z internetem pobiera nową wersję.
2. Podpina assets/offline.js (rejestracja service workera + komunikat na stronie
   przedmiotu) do wszystkich stron. Idempotentne.

Uruchamiane jako ostatni krok tools/build_all.sh (po version_assets.py).
"""
import hashlib, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFFLINE_DIRS = ["metodologia"]          # przedmioty dostępne bez internetu w całości

files = [ROOT / "index.html"]
for d in OFFLINE_DIRS:
    files += sorted((ROOT / d).glob("*.html")) + sorted((ROOT / d).glob("*.js"))
files += sorted(p for p in (ROOT / "assets").iterdir() if p.is_file())

# assets z tym samym znacznikiem ?v=…, jakiego używają strony (dokładne trafienie w pamięci)
vers = {}
for page in list(ROOT.glob("*.html")) + list(ROOT.glob("*/*.html")):
    for name, v in re.findall(r'assets/([\w.-]+)\?v=([0-9a-f]+)', page.read_text(encoding="utf-8")):
        vers[name] = v
def url(p):
    u = p.relative_to(ROOT).as_posix()
    if p.parent.name == "assets" and p.name in vers and p.name != "offline.js":
        u += "?v=" + vers[p.name]
    return u

ov = hashlib.sha1((ROOT / "assets" / "offline.js").read_bytes()).hexdigest()[:8]

# 2) podpięcie offline.js (przed liczeniem wersji, bo zmienia treść stron)
n = 0
for page in list(ROOT.glob("*.html")) + list(ROOT.glob("*/*.html")):
    if "tools" in page.parts:
        continue
    t = page.read_text(encoding="utf-8")
    if "</body>" not in t:
        continue
    pre = "" if page.parent == ROOT else "../"
    tag = f'<script src="{pre}assets/offline.js?v={ov}"></script>'
    t2 = re.sub(r'<script src="(?:\.\./)?assets/offline\.js[^"]*"></script>\n?', "", t)
    t2 = t2.replace("</body>", tag + "\n</body>", 1)
    if t2 != t:
        page.write_text(t2, encoding="utf-8")
        n += 1

urls = ["./"] + [f"{d}/" for d in OFFLINE_DIRS] + [url(p) for p in files]
urls += [f"assets/offline.js?v={ov}"]

h = hashlib.sha1()
for p in files:
    h.update(p.read_bytes())
ver = h.hexdigest()[:10]

sw = (ROOT / "tools" / "src" / "sw.template.js").read_text(encoding="utf-8")
sw = sw.replace("__VERSION__", ver).replace("__PRECACHE__", json.dumps(urls, ensure_ascii=False))
(ROOT / "sw.js").write_text(sw, encoding="utf-8")
size = sum(p.stat().st_size for p in files) / 1e6
print(f"offline: {len(urls)} plików ({size:.1f} MB), wersja {ver}; offline.js podpięty do {n} stron")
