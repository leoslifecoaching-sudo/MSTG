#!/usr/bin/env python3
"""MorningShow2Grow – freie Porträts von Wikimedia Commons holen.

Aufruf:  python3 portrait_fetch.py "Wolfgang Pauli" "Carl Gustav Jung" [--max 3] [--width 1280]
         python3 portrait_fetch.py "Carl Gustav Jung" --datei "CGJung.jpg"   (bestimmte Datei)
Hinweis: Wikimedia drosselt Cloud-IPs stark; das Skript wartet und probiert erneut.
Gemälde/Zeichnungen von Dritten danach von Hand aussortieren (Rechte des Malers).

Ablauf pro Name:
  1. Wikidata-Eintrag suchen (Mensch, Q5) -> Hauptbild (P18)
  2. zusätzlich Commons-Suche nach Porträts der Person
  3. Lizenz jedes Bildes prüfen: nur Public Domain, CC0, CC BY, CC BY-SA
     (keine NC/ND, kein Fair Use, nichts "nur in den USA frei")
  4. Bild + info.json (Urheber, Lizenz, Quelle) + credit.txt (fertige Caption)
     nach portraits/<name>/ ablegen; portraits/index.csv wird aktualisiert.
"""
import argparse, csv, html, json, os, re, sys, time, urllib.parse
import requests

UA = "PortraitFetcher/1.0 (free-license portrait tool; python-requests)"
S = requests.Session(); S.headers["User-Agent"] = UA
BASE = os.path.dirname(os.path.abspath(__file__))
COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"

def get(url, params=None, stream=False, tries=6):
    wait = 3
    for _ in range(tries):
        r = S.get(url, params=params, timeout=60, stream=stream)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(wait); wait = min(wait * 2, 90); continue
        r.raise_for_status(); return r
    raise RuntimeError(f"Wikimedia antwortet nicht (Rate-Limit): {url}")

def api(url, **p):
    time.sleep(1)  # Wikimedia-Rate-Limit schonen
    p.update(format="json", formatversion=2)
    r = get(url, p)
    if "json" not in r.headers.get("content-type", ""):
        raise RuntimeError("keine JSON-Antwort")
    return r.json()

def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

# --- Lizenzprüfung -------------------------------------------------------
OK = [r"^public domain$", r"^pd\b", r"^pdm", r"^cc0", r"^cc[ -]by(-sa)?[ -]\d", r"^cc[ -]by(-sa)?$"]
BAD = [r"\bnc\b", r"\bnd\b", r"non-?commercial", r"fair use", r"no-?derivs"]
US_ONLY = [r"pd-us", r"pd-usgov"]  # in DE evtl. noch geschützt

def check_license(meta, cats):
    name = strip(meta.get("LicenseShortName", {}).get("value", "")).lower()
    lic = strip(meta.get("License", {}).get("value", "")).lower()
    if any(re.search(b, name) or re.search(b, lic) for b in BAD):
        return False, name, "NC/ND oder Fair Use"
    if not any(re.search(o, name) or re.search(o, lic) for o in OK):
        return False, name, "Lizenz nicht auf der Freiliste"
    tags = " ".join([lic, name] + [c.lower() for c in cats])
    if any(re.search(u, tags) for u in US_ONLY) and not re.search(r"pd-old|pd-art|pd-70|pd-100|cc", tags):
        return False, name, "nur in den USA gemeinfrei"
    return True, name, "ok"

# --- Suche ---------------------------------------------------------------
def wikidata_images(name):
    res = api(WIKIDATA, action="wbsearchentities", search=name, language="en", type="item", limit=5)
    for hit in res.get("search", []):
        ent = api(WIKIDATA, action="wbgetentities", ids=hit["id"], props="claims|labels", languages="en|de")
        e = ent["entities"][hit["id"]]
        claims = e.get("claims", {})
        human = any(c["mainsnak"].get("datavalue", {}).get("value", {}).get("id") == "Q5" for c in claims.get("P31", []))
        if not human:
            continue
        files = [c["mainsnak"]["datavalue"]["value"] for c in claims.get("P18", []) if "datavalue" in c["mainsnak"]]
        label = e.get("labels", {}).get("de", e.get("labels", {}).get("en", {})).get("value", name)
        return hit["id"], label, files
    return None, name, []

def commons_category(name, n=40):
    """Dateien aus Commons-Kategorien (ohne Volltextsuche, die oft 'too busy' ist)."""
    files = []
    for cat in (f"Portraits of {name}", f"Photographs of {name}", name):
        try:
            res = api(COMMONS, action="query", list="categorymembers", cmtitle="Category:" + cat,
                      cmtype="file", cmlimit=n)
        except Exception:
            continue
        files += [m["title"].removeprefix("File:") for m in res.get("query", {}).get("categorymembers", [])]
    return files

def commons_search(name, n=15):
    try:
        files = commons_category(name)
    except Exception:
        files = []
    try:
        res = api(COMMONS, action="query", list="search", srnamespace=6, srlimit=n,
                  srsearch=f'"{name}" filetype:bitmap')
    except Exception:
        return files
    if "error" in res:
        return files
    return files + [h["title"].removeprefix("File:") for h in res.get("query", {}).get("search", [])]

def _unused(name, n=15):
    res = api(COMMONS, action="query", list="search", srnamespace=6, srlimit=n,
              srsearch=f'"{name}" filetype:bitmap')
    return [h["title"].removeprefix("File:") for h in res.get("query", {}).get("search", [])]

def file_info(titles, width):
    res = api(COMMONS, action="query", prop="imageinfo|categories", clshow="!hidden", cllimit="max",
              iiprop="url|size|mime|extmetadata", iiurlwidth=width,
              titles="|".join("File:" + t for t in titles))
    out = []
    for p in res["query"]["pages"]:
        if "imageinfo" not in p: continue
        ii = p["imageinfo"][0]
        cats = [c["title"].removeprefix("Category:") for c in p.get("categories", [])]
        out.append((p["title"].removeprefix("File:"), ii, cats))
    return out

# --- Hauptablauf ---------------------------------------------------------
def fetch(name, max_n, width, files=None):
    if files:  # bestimmte Commons-Dateien, ohne Suche
        qid, label, p18 = None, name, []
        return _fetch(label, qid, p18, [f.removeprefix("File:").replace(" ", "_") for f in files], max_n, width)
    try:
        qid, label, p18 = wikidata_images(name)
    except Exception as e:  # Wikidata gesperrt/überlastet -> nur Commons-Suche
        print(f"  (Wikidata nicht erreichbar, suche nur auf Commons: {e})")
        qid, label, p18 = None, name, []
    cand = list(dict.fromkeys(p18 + commons_search(label if qid else name)))
    return _fetch(label, qid, p18, cand, max_n, width)

def _fetch(label, qid, p18, cand, max_n, width):
    folder = os.path.join(BASE, slug(label)); os.makedirs(folder, exist_ok=True)
    saved, skipped = [], []
    for i in range(0, len(cand), 20):
        for title, ii, cats in file_info(cand[i:i+20], width):
            if len(saved) >= max_n: break
            if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff"):
                continue
            meta = ii.get("extmetadata", {})
            ok, lic, why = check_license(meta, cats)
            if not ok:
                skipped.append((title, lic, why)); continue
            if min(ii.get("width", 0), ii.get("height", 0)) < 400:
                skipped.append((title, lic, "zu klein")); continue
            src = (ii.get("thumburl") or ii["url"]).split("?")[0]
            src = src.replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/")
            ext = ".png" if ii["mime"] == "image/png" else ".jpg"
            n = 1
            while os.path.exists(os.path.join(folder, f"{slug(label)}_{n:02d}{ext}")): n += 1
            fn = f"{slug(label)}_{n:02d}{ext}"
            try:
                data = get(src).content
            except Exception as e:
                skipped.append((title, lic, f"Download fehlgeschlagen: {e}")); continue
            with open(os.path.join(folder, fn), "wb") as f:
                f.write(data)
            artist = strip(meta.get("Artist", {}).get("value", "")) or "unbekannt"
            info = dict(person=label, wikidata=qid, datei=fn, commons_titel=title,
                        seite=ii.get("descriptionurl"), original=ii["url"],
                        lizenz=strip(meta.get("LicenseShortName", {}).get("value", "")),
                        lizenz_url=meta.get("LicenseUrl", {}).get("value", ""),
                        urheber=artist, credit=strip(meta.get("Credit", {}).get("value", "")),
                        beschreibung=strip(meta.get("ImageDescription", {}).get("value", ""))[:300],
                        datum=strip(meta.get("DateTimeOriginal", {}).get("value", "")),
                        hauptbild_wikidata=title in p18,
                        namensnennung_pflicht=not re.search(r"public domain|^pd|cc0", lic))
            pd = not info["namensnennung_pflicht"]
            info["caption"] = (f"Foto: {artist} / Wikimedia Commons ({info['lizenz']})" if not pd
                               else f"Foto: Wikimedia Commons ({info['lizenz']})")
            with open(os.path.join(folder, fn.rsplit('.', 1)[0] + ".json"), "w") as f:
                json.dump(info, f, ensure_ascii=False, indent=2)
            saved.append(info)
            time.sleep(1)
    with open(os.path.join(folder, "credit.txt"), "a") as f:
        for s in saved:
            f.write(f"{s['datei']}: {s['caption']}\n  Quelle: {s['seite']}\n")
    return label, saved, skipped

def update_index(rows):
    path = os.path.join(BASE, "index.csv")
    old = []
    if os.path.exists(path):
        with open(path) as f: old = list(csv.DictReader(f))
    keys = {(r["person"], r["datei"]) for r in rows}
    old = [r for r in old if (r["person"], r["datei"]) not in keys]
    cols = ["person", "datei", "lizenz", "urheber", "caption", "seite"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader()
        for r in old + rows: w.writerow({k: r.get(k, "") for k in cols})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("namen", nargs="+"); ap.add_argument("--max", type=int, default=3)
    ap.add_argument("--datei", nargs="*", help="bestimmte Commons-Dateinamen (dann genau 1 Name angeben)")
    ap.add_argument("--width", type=int, default=1280)  # Standardgrößen: 1280/1920
    a = ap.parse_args()
    allrows = []
    for n in a.namen:
        label, saved, skipped = fetch(n, a.max, a.width, a.datei)
        print(f"\n== {label}: {len(saved)} Bild(er) gespeichert")
        for s in saved: print(f"  + {s['datei']}  [{s['lizenz']}]  {s['urheber'][:60]}")
        for t, l, why in skipped[:8]: print(f"  - übersprungen: {t[:60]}  [{l}]  {why}")
        allrows += [dict(s, datei=os.path.join(slug(label), s['datei'])) for s in saved]
    update_index(allrows)
