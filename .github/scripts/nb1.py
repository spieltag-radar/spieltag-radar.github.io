# Holt Torschuetzen und Karten der NB I (Ungarn) aus der Datenbank des ungarischen Verbands (MLSZ)
# und schreibt sie nach data/nb1.json. Laeuft per GitHub Action (.github/workflows/nb1.yml).
# Saison-ID 33586 = NB I 2026/27. Fuer eine neue Saison muss SEASON angepasst werden.
import json, os, re, sys, urllib.request, datetime
from html.parser import HTMLParser

SEASON = "33586"
LABEL = "2026/27"
BASE = "https://adatbank.mlsz.hu"
# Spieltag 33 = letzter Spieltag; die Seite zeigt dann den Stand nach allen bisher gespielten Runden
URLS = {"goals": f"{BASE}/goalshooter/67/0/{SEASON}/33.html", "cards": f"{BASE}/penality_cards/67/0/{SEASON}/33.html"}

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows = []; self.row = None; self.cell = None; self.depth = 0
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "table": self.depth += 1
        if tag == "tr" and self.depth: self.row = {"cells": [], "player": None}
        if tag in ("td", "th") and self.row is not None: self.cell = []
        if tag == "a" and self.row is not None:
            m = re.search(r"/player/(\d+)\.html", a.get("href", ""))
            if m: self.row["player"] = m.group(1)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.row is not None and self.cell is not None:
            self.row["cells"].append(re.sub(r"\s+", " ", "".join(self.cell)).strip()); self.cell = None
        if tag == "tr" and self.row is not None:
            if self.row["cells"]: self.rows.append(self.row)
            self.row = None
        if tag == "table": self.depth -= 1
    def handle_data(self, d):
        if self.cell is not None: self.cell.append(d)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Spieltag-Radar, privat, 2x taeglich)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")

def nice(s):
    # SZENDREI ÁKOS -> Szendrei Ákos; Kuerzel ohne Vokale (DVSC) oder bis 3 Buchstaben (FC, MTK) bleiben gross
    out = []
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    for w in s.split(" "):
        if len(w) <= 3 or not re.search(r"[AEIOUÁÉÍÓÖŐÚÜŰ]", w.upper()): out.append(w)
        else: out.append("-".join(p[:1].upper() + p[1:].lower() for p in w.split("-")))
    return " ".join(out)

def num(s):
    try: return int(s)
    except ValueError: return None

def main():
    p = Rows(); p.feed(get(URLS["goals"]))
    goals = []
    for r in p.rows:
        c = r["cells"]
        if len(c) >= 4 and num(c[0]) and num(c[2]) is not None:
            goals.append({"r": num(c[0]), "n": nice(c[1]), "v": num(c[2]), "c": nice(c[3]), "pid": r["player"]})
    p = Rows(); p.feed(get(URLS["cards"]))
    cards = []
    for r in p.rows:
        c = r["cells"]
        if len(c) >= 5 and num(c[0]) and num(c[3]) is not None and num(c[4]) is not None:
            cards.append({"n": nice(c[1]), "c": nice(c[2]), "y": num(c[3]), "red": num(c[4]), "pid": r["player"]})
    if not goals:
        sys.exit("Keine Torschuetzen gefunden, Seitenaufbau geaendert? Datei bleibt unveraendert.")
    data = {"season": LABEL, "updated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"),
            "source": "MLSZ adatbank", "goals": goals, "cards": cards}
    old = None
    try: old = json.load(open("data/nb1.json", encoding="utf-8"))
    except Exception: pass
    if old and old.get("goals") == goals and old.get("cards") == cards:
        print("Keine Aenderung."); return
    os.makedirs("data", exist_ok=True)
    json.dump(data, open("data/nb1.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"Geschrieben: {len(goals)} Torschuetzen, {len(cards)} Kartenzeilen.")

main()
