#!/usr/bin/env python3
"""Baut aus den JSON-Dateien in diesem Ordner die Anleitungsseiten der Webseite.

Aufruf:
  python baue.py          baut nach ../webseite (anleitungen.html, anleitung-<name>.html, sitemap.xml)
  python baue.py github   baut nach ../docs (GitHub Pages, Adrian 22.12.2026); Start, Über mich, Impressum zeigen dann auf kiagentadi.de
  python baue.py test     Selbsttest, schreibt nichts in ../webseite

Jede Anleitung ist eine Datei <name>.json. Pflichtfelder: titel, programm, stichworte, kurz, ergebnis,
brauchst [{text, kosten: kostenlos|bezahlt}], schritte, prompt, fehler, stand (JJJJ-MM-TT).
Optional: prompt_hinweis, hinweise, ki, reel_url, quellen [{titel, url}], skill (Ordnername unter skills/, wird als ZIP zum Herunterladen angeboten).
Ausgebaut am 27.12.2026 (Adrian: „richtig professionell ausbauen“): cover (Titelbild des Reels) und bild (Ergebnis) sind Dateien unter bilder/,
kopfbild (Motiv ohne Schrift, füllt die Titelkarte; ohne steht dort das cover),
extra {text, url} ist der gelbe Knopf oben, ein Schritt darf statt Text auch {text, titel, weg, bild, url, prompt} sein (url = Adresszeile über dem Bild,
titel = kurze Überschrift der Karte, weg = Klickweg als Liste; haben alle Schritte einen titel, entsteht am Ende der Spickzettel).
Karten-Look seit 01.01.2027 (Adrian: „so sollen die Anleitungen für die zukünftigen Geschenke aussehen“), Vorbild Sonderprojekte/karten-serien. Zu jeder Seite entsteht mit Chrome eine PDF
(nur neu, wenn sich der Inhalt ändert, Merkzettel pdf.json); ohne Chrome fehlt nur der PDF-Knopf.
Nur Standardbibliothek, keine fremden Dienste auf den fertigen Seiten.
"""
import hashlib, html, json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = HIER.parent / "webseite"
DOMAIN = "https://kiagentadi.de/"
GITHUB = "https://inkedadi.github.io/ki-agent-adi/"
E = html.escape
PFLICHT = ["titel", "programm", "stichworte", "kurz", "ergebnis", "brauchst", "schritte", "prompt", "fehler", "stand"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]

NAV = """<header class="kopf">
  <a class="logo" href="index.html"><img class="logo-zeichen" src="logo.svg" alt="" width="34" height="34"><span class="logo-text">KI-Agent <b>Adi</b></span></a>
  <button class="menu-knopf" aria-expanded="false" aria-controls="nav">Menü</button>
  <nav class="nav" id="nav">
    <a href="index.html">Start</a>
    <a href="anleitungen.html"{aktuell}>Anleitungen</a>
    <a href="ueber-mich.html">Über mich</a>
    <a href="community.html">Community</a>
    <a class="btn klein" href="community.html#warteliste-bereich">Warteliste</a>
  </nav>
</header>"""

FUSS = """<footer class="fuss">
  <div class="wrap">
    <div class="fuss-oben">
      <div class="fuss-gross">KI-Agent<br><span>Adi</span></div>
      <nav class="fuss-links" aria-label="Fußzeile">
        <a href="https://www.youtube.com/@Ki.Agent_ADI" target="_blank" rel="noopener">YouTube</a>
        <a href="lernen.html">KI lernen</a>
        <a href="https://www.instagram.com/ki.agent.adi/" target="_blank" rel="noopener">Instagram</a>
        <a href="anleitungen.html">Anleitungen</a>
        <a href="https://www.facebook.com/Ki.Agent.ADI" target="_blank" rel="noopener">Facebook</a>
        <a href="ueber-mich.html">Über mich</a>
        <a href="mailto:ki.agent.adi@gmail.com">E-Mail</a>
        <a href="community.html">Community</a>
      </nav>
    </div>
    <div class="fuss-unten">
      <span>© 2026 KI-Agent Adi</span>
      <span><a href="impressum.html">Impressum</a><a href="impressum.html#datenschutz">Datenschutz</a></span>
    </div>
  </div>
</footer>"""

FOLGEN = """<p class="folgen">Neue Anleitungen folgen auf
  <a href="https://www.instagram.com/ki.agent.adi/" target="_blank" rel="noopener">Instagram</a>,
  <a href="https://www.facebook.com/Ki.Agent.ADI" target="_blank" rel="noopener">Facebook</a> und
  <a href="https://www.youtube.com/@Ki.Agent_ADI" target="_blank" rel="noopener">YouTube</a>.</p>"""


def seite(titel, beschreibung, inhalt, aktuell="", skripte="", karte=""):
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titel)}</title>
<meta name="description" content="{E(beschreibung)}">
{karte}<link rel="icon" href="logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="anleitungen.css">
</head>
<body>

{NAV.format(aktuell=aktuell)}

<main>
{inhalt}
</main>

{FUSS}

<script src="script.js"></script>
{skripte}</body>
</html>
"""


def datum(iso):
    j, m, t = iso.split("-")
    return f"{int(t)}. {MONATE[int(m) - 1]} {j}"


def lade():
    liste = []
    for f in sorted(f for f in HIER.glob("*.json") if f.name != "pdf.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["slug"] = f.stem
        pruefe(d)
        liste.append(d)
    woerter = [d["stichwort"] for d in liste if d.get("stichwort")]
    assert len(woerter) == len(set(woerter)), f"Stichwort doppelt: {sorted(w for w in set(woerter) if woerter.count(w) > 1)}"
    return liste


def pruefe(d):
    n = d["slug"]
    assert re.fullmatch(r"[a-z0-9-]+", n), f"{n}: Dateiname nur a-z, 0-9, Bindestrich"
    for k in PFLICHT:
        assert d.get(k), f"{n}: Feld {k} fehlt oder ist leer"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["stand"]), f"{n}: stand muss JJJJ-MM-TT sein"
    for b in d["brauchst"]:
        assert b.get("text") and b.get("kosten") in ("kostenlos", "bezahlt"), f"{n}: brauchst braucht text und kosten"
    if d.get("skill"):
        kopf = (HIER / "skills" / d["skill"] / "SKILL.md").read_text(encoding="utf-8")
        assert re.match(rf"---\nname: {re.escape(d['skill'])}\ndescription: .{{40,900}}\n---\n", kopf), f"{n}: SKILL.md braucht name (= Ordner) und description"
    for s in d["schritte"]:
        assert isinstance(s, str) or s.get("text"), f"{n}: Schritt ohne Text"
        assert isinstance(s, str) or isinstance(s.get("weg", []), list), f"{n}: weg ist eine Liste"
    for u in [d.get("reel_url", ""), (d.get("extra") or {}).get("url", "")] + [q["url"] for q in d.get("quellen", [])]:
        assert not u or u.startswith("https://"), f"{n}: Links nur mit https"


def bild(name, alt, klasse="bild", url=""):
    leiste = f'<figcaption><i></i><i></i><i></i>{E(url)}</figcaption>' if url else ""
    return f'<figure class="{klasse}{" fenster" if url else ""}">{leiste}<img src="bilder/{E(name)}" alt="{E(alt)}"></figure>' if name else ""


def prompt_box(text, nr):
    return f"""<div class="prompt-box">
      <div class="prompt-kopf"><span>Prompt</span><button class="btn klein kopieren" type="button" data-ziel="{nr}">Kopieren</button></div>
      <pre class="prompt" id="{nr}">{E(text)}</pre>
    </div>"""


def zwei(titel):
    """Zweite Hälfte der Überschrift kommt in den gelben Kasten, geteilt an der Wortgrenze, die der Mitte am nächsten liegt."""
    w = titel.split()
    n = min(range(len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return (E(" ".join(w[:n])) + " " if n else "") + f"<mark>{E(' '.join(w[n:]))}</mark>"


def schritt(s, i):
    s = {"text": s} if isinstance(s, str) else s
    titel = f'<h3 class="titel">{zwei(s["titel"])}</h3>' if s.get("titel") else ""
    weg = '<p class="weg">' + " ".join(f"<span>{E(w)}</span>" for w in s["weg"]) + "</p>" if s.get("weg") else ""
    return (f'<li class="blatt{"" if i % 2 else " hell"}"><span class="chip">Schritt {i}</span>{titel}{weg}'
            f'{bild(s.get("bild"), "Bild zu Schritt " + str(i), url=s.get("url", ""))}<p class="merke">{E(s["text"])}</p>'
            f'{prompt_box(s["prompt"], f"prompt-{i}") if s.get("prompt") else ""}</li>')


def spickzettel(schritte):
    if not all(isinstance(s, dict) and s.get("titel") for s in schritte):
        return ""
    punkte = "".join(f'<li><div><b>{E(s["titel"])}</b>{"<span>" + E(" › ".join(s["weg"])) + "</span>" if s.get("weg") else ""}</div></li>' for s in schritte)
    return f"""<section class="blatt hell"><span class="chip">Zum Speichern</span><h2 class="titel">Alle Schritte <mark>auf einen Blick</mark></h2>
    <ol class="punkte">{punkte}</ol></section>"""


def seite_anleitung(d, pdf=False):
    name = f"anleitung-{d['slug']}"
    ki = f'<p class="tipp achtung ki-hinweis">{E(d["ki"])}</p>' if d.get("ki") else ""
    brauchst = "".join(
        f'<li><span class="marke {"gut" if b["kosten"] == "kostenlos" else "schlecht"}">{E(b["kosten"])}</span><span>{E(b["text"])}</span></li>'
        for b in d["brauchst"])
    schritte = "".join(schritt(s, i) for i, s in enumerate(d["schritte"], 1))
    pr_h = f'<p class="klein">{E(d["prompt_hinweis"])}</p>' if d.get("prompt_hinweis") else ""
    kosten = "kostenlos" if all(b["kosten"] == "kostenlos" for b in d["brauchst"]) else "teils bezahlt"
    extra = f'<a class="btn" href="{E(d["extra"]["url"])}" target="_blank" rel="noopener">{E(d["extra"]["text"])}</a>' if d.get("extra") else ""
    pdf_knopf = f'<a class="btn{" hell" if extra else ""}" href="{name}.pdf" download>Als PDF herunterladen</a>' if pdf else ""
    skill = ""
    if d.get("skill"):
        skill = f"""<section class="nicht-teilen"><h2>Geschenk: der fertige Claude-Skill</h2>
    <p>Ein Skill ist eine Anleitung, die Claude sich merkt. Einmal hochgeladen, musst du den Prompt nie wieder einfügen.</p>
    <div class="knoepfe"><a class="btn" href="skill-{E(d["skill"])}.zip" download>Skill herunterladen (ZIP)</a></div>
    <p class="klein">So geht es: In Claude die Skills öffnen (Anpassen oder Plugins), auf Plus oder Hinzufügen klicken und die ZIP hochladen.
      Dafür muss in den Einstellungen das Erstellen von Dateien eingeschaltet sein. Geht laut Claude-Hilfe auch im kostenlosen Tarif.</p></section>"""
    hinweise = ""
    if d.get("hinweise"):
        hinweise = '<section><h2>Gut zu wissen</h2><ul class="liste">' + "".join(f"<li>{E(h)}</li>" for h in d["hinweise"]) + "</ul></section>"
    if d.get("quellen"):
        quellen = "<ul class=\"liste\">" + "".join(
            f'<li><a href="{E(q["url"])}" target="_blank" rel="noopener">{E(q["titel"])}</a></li>' for q in d["quellen"]) + "</ul>"
    else:
        quellen = "<p>Dafür gibt es keine fremde Quelle. Prompt, Modell und Credits sind von mir selbst getestet.</p>"
    reel = (f'<a class="btn hell" href="{E(d["reel_url"])}" target="_blank" rel="noopener">Das Reel dazu ansehen</a>'
            if d.get("reel_url") else "")
    inhalt = f"""  <div class="wrap anl-kopf{" mit-titel" if d.get("kopfbild") else " mit-cover" if d.get("cover") else ""}">
    <a class="zurueck" href="anleitungen.html">Alle Anleitungen</a>
    {bild(d["kopfbild"], "", "kopfbild") if d.get("kopfbild") else bild(d.get("cover"), "Titelbild des Reels", "cover")}
    <div class="kopf-marke"><span>Anleitung</span>{E(d["programm"])}</div>
    <h1 class="titel">{zwei(d["titel"])}</h1>
    <p class="lead">{E(d["kurz"])}</p>
    <ul class="fakten"><li>{len(d["schritte"])} Schritte</li><li>{kosten}</li><li>Stand {E(datum(d["stand"]))}</li></ul>
    <div class="knoepfe">{extra}{pdf_knopf}<button class="btn hell teilen" type="button" hidden>Teilen</button></div>
    <a class="sprung" href="#dein-prompt">Direkt zum Prompt</a>
  </div>
  <div class="wrap anl">
    {ki}
    <section class="blatt"><span class="chip">Auf einen Blick</span><h2 class="titel">Das kommt <mark>am Ende heraus</mark></h2>
    <p class="merke">{E(d["ergebnis"])}</p>
    {bild(d.get("bild"), "Das Ergebnis")}
    <h3>Das brauchst du</h3>
    <ul class="brauchst">{brauchst}</ul></section>
    <ol class="anl-schritte" aria-label="Schritt für Schritt">{schritte}</ol>
    <section class="blatt prompt-blatt"><span class="chip">Zum Kopieren</span><h2 class="titel" id="dein-prompt">Dein <mark>Prompt</mark></h2>
    {prompt_box(d["prompt"], "prompt")}
    {pr_h}</section>
    {spickzettel(d["schritte"])}
    {skill}
    <section><h2>Häufiger Fehler</h2>
    <p class="tipp achtung">{E(d["fehler"])}</p></section>
    {hinweise}
    <section><h2>Quellen</h2>
    {quellen}</section>
    <div class="folge-karte">
      <img src="adi.jpg" alt="KI-Agent Adi" width="72" height="72">
      <div><b>KI-Agent Adi</b><span>Ich probiere KI-Programme aus und zeig dir, was klappt. Neue Anleitungen gibt es zu jedem Reel.</span></div>
      <nav aria-label="Folgen">
        <a class="btn klein" href="https://www.instagram.com/ki.agent.adi/" target="_blank" rel="noopener">Instagram</a>
        <a class="btn klein hell" href="https://www.youtube.com/@Ki.Agent_ADI" target="_blank" rel="noopener">YouTube</a>
        <a class="btn klein hell" href="https://www.facebook.com/Ki.Agent.ADI" target="_blank" rel="noopener">Facebook</a>
      </nav>
    </div>
    <div class="knoepfe">{reel}<a class="btn hell" href="anleitungen.html">Mehr Anleitungen</a></div>
    <p class="nur-pdf">Diese Anleitung im Netz, mit Prompt zum Kopieren: <a href="{GITHUB}{name}.html">{GITHUB}{name}.html</a><br>
      KI-Agent Adi ist ein KI-Avatar. Instagram: ki.agent.adi, YouTube: Ki.Agent_ADI, Facebook: Ki.Agent.ADI</p>
  </div>"""
    og = d.get("cover") or d.get("bild")
    karte = (f'<meta property="og:type" content="article">\n<meta property="og:title" content="{E(d["titel"])}">\n<meta property="og:description" content="{E(d["kurz"])}">\n'
             + (f'<meta property="og:image" content="{GITHUB}bilder/{E(og)}">\n' if og else ""))
    return seite(f'{d["titel"]} – KI-Agent Adi', d["kurz"], inhalt, skripte='<script src="anleitungen.js"></script>\n', karte=karte)


CHROME = next((str(c) for c in [shutil.which("google-chrome"), shutil.which("chromium"), *sorted(Path.home().glob(".cache/ms-playwright/chromium-*/chrome-linux64/chrome"), reverse=True),
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if c and Path(c).is_file()), None)


def baue_pdf(ziel, liste):
    """Je Anleitung eine PDF aus der Druckansicht, nur wenn sich Inhalt, Stil oder Bilder geändert haben. -> Menge der Namen mit PDF."""
    merk = HIER / "pdf.json"
    alt = json.loads(merk.read_text(encoding="utf-8")) if merk.is_file() else {}
    stil, da = b"".join((ziel / n).read_bytes() for n in ("style.css", "anleitungen.css")), set()
    for d in liste:
        s, pdf = d["slug"], ziel / f"anleitung-{d['slug']}.pdf"
        text = seite_anleitung(d)
        bilder = b"".join((ziel / "bilder" / b).read_bytes() for b in sorted(set(re.findall(r'src="bilder/([^"]+)"', text))))
        h = hashlib.sha256(text.encode() + stil + bilder).hexdigest()[:16]
        if CHROME and not (pdf.is_file() and alt.get(s) == h):
            with tempfile.TemporaryDirectory() as t:
                try:
                    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={t}", "--no-pdf-header-footer", "--virtual-time-budget=4000",
                                    f"--print-to-pdf={pdf}", (ziel / f"anleitung-{s}.html").as_uri()], capture_output=True, timeout=60, check=True)
                    alt[s] = h
                except (subprocess.SubprocessError, OSError) as x:
                    print(f"PDF {s}: {str(x)[-160:]}")
        if pdf.is_file() and pdf.read_bytes()[:4] == b"%PDF" and alt.get(s) == h:
            da.add(s)
    merk.write_text(json.dumps(alt, indent=1, sort_keys=True), encoding="utf-8")
    return da


FAMILIEN = ("Claude", "ChatGPT", "Gemini", "Google Flow", "Higgsfield", "HeyGen")


def familie(programm):
    """„Claude (Opus 5.6)“ und „Claude Code“ stehen im Filter unter Claude."""
    return next((f for f in FAMILIEN if f.lower() in programm.lower()), programm)


def seite_uebersicht(liste):
    programme = sorted({familie(d["programm"]) for d in liste}, key=lambda p: (FAMILIEN + (p,)).index(p))
    filter_ = '<button type="button" class="filter" data-programm="" aria-pressed="true">Alle</button>' + "".join(
        f'<button type="button" class="filter" data-programm="{E(p)}" aria-pressed="false">{E(p)}</button>' for p in programme)
    karten = ""
    for d in sorted(liste, key=lambda x: x["stand"], reverse=True):
        suche = " ".join([d.get("stichwort") or "", d["titel"], d["programm"], d["kurz"]] + d["stichworte"]).lower()
        chips = "".join(f"<li>{E(s)}</li>" for s in d["stichworte"][:4])
        karten += f"""
      <a class="karte anl-karte" href="anleitung-{d["slug"]}.html" data-programm="{E(familie(d["programm"]))}" data-suche="{E(suche)}">
        {f'<img class="karte-bild" src="bilder/{E(d["cover"])}" alt="" loading="lazy">' if d.get("cover") else ""}
        <div class="karte-kopf"><span class="marke gut">{E(d["programm"])}</span>{f'<span class="marke wort">{E(d["stichwort"])}</span>' if d.get("stichwort") else ""}</div>
        <h3>{E(d["titel"])}</h3>
        <p>{E(d["kurz"])}</p>
        <ul class="chips">{chips}</ul>
      </a>"""
    inhalt = f"""  <div class="wrap seitenkopf">
    <div class="kopf-marke"><span>Kostenlos</span>ohne Anmeldung</div>
    <h1>Zum Reel <mark>die Anleitung</mark></h1>
    <p class="lead">Gib das Wort ein, das unter dem Reel steht. Du kannst auch nach dem Programm oder dem Thema suchen.</p>
  </div>
  <div class="wrap anl-liste">
    <div class="suchzeile">
      <label for="suche" class="mono">Wort, Programm oder Thema</label>
      <input id="suche" type="search" placeholder="zum Beispiel PINGUIN" autocomplete="off">
    </div>
    <div class="filterzeile" role="group" aria-label="Nach Programm filtern">{filter_}</div>
    <p class="treffer mono" id="treffer" aria-live="polite">{len(liste)} Anleitungen</p>
    <div class="anl-raster" id="raster">{karten}
    </div>
    <p class="keine" id="keine" hidden>Dazu habe ich noch nichts. Versuch ein anderes Stichwort.</p>
    {FOLGEN}
  </div>"""
    return seite("Anleitungen – KI-Agent Adi", "Kostenlose Schritt-für-Schritt-Anleitungen zu den Reels von KI-Agent Adi. Suchen nach Stichwort oder Programm.",
                 inhalt, aktuell=' aria-current="page"', skripte='<script src="anleitungen.js"></script>\n')


def sitemap(ziel, liste):
    stand = {f"anleitung-{d['slug']}.html": d["stand"] for d in liste}
    seiten = sorted(p.name for p in ziel.glob("*.html"))
    zeilen = []
    for s in seiten:
        loc = DOMAIN if s == "index.html" else DOMAIN + s
        lm = f"<lastmod>{stand[s]}</lastmod>" if s in stand else ""
        zeilen.append(f"  <url><loc>{loc}</loc>{lm}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(zeilen) + "\n</urlset>\n")


def baue(ziel, liste):
    (ziel / "anleitungen.html").write_text(seite_uebersicht(liste), encoding="utf-8")
    for d in liste:
        (ziel / f"anleitung-{d['slug']}.html").write_text(seite_anleitung(d), encoding="utf-8")
        if d.get("skill"):
            ordner = HIER / "skills" / d["skill"]
            with zipfile.ZipFile(ziel / f"skill-{d['skill']}.zip", "w", zipfile.ZIP_DEFLATED) as z:
                for x in sorted(ordner.rglob("*")):
                    if x.is_file():
                        z.write(x, f"{d['skill']}/{x.relative_to(ordner).as_posix()}")
    (ziel / "sitemap.xml").write_text(sitemap(ziel, liste), encoding="utf-8")


def fuer_github(ziel):
    """Nur die Anleitungen liegen bei GitHub, alle übrigen Seiten der Webseite werden zu vollen Adressen."""
    for f in ziel.glob("*.html"):
        s = re.sub(r'href="((?:index|ueber-mich|community|lernen|impressum)\.html(?:#[\w-]+)?)"', rf'href="{DOMAIN}\1"', f.read_text(encoding="utf-8"))
        f.write_text(s, encoding="utf-8")
    (ziel / "index.html").write_text((ziel / "anleitungen.html").read_text(encoding="utf-8"), encoding="utf-8")
    (ziel / "sitemap.xml").write_text((ziel / "sitemap.xml").read_text(encoding="utf-8").replace(DOMAIN, GITHUB), encoding="utf-8")


def links_pruefen(ziel):
    """Jeder interne Link und jedes Bild/Skript muss als Datei vorhanden sein, jeder #Anker auf der Zielseite."""
    fehler = []
    for f in ziel.glob("*.html"):
        text = f.read_text(encoding="utf-8")
        for ref in re.findall(r'(?:href|src)="([^"]+)"', text):
            if re.match(r"(https?:|mailto:)", ref):
                continue
            datei, _, anker = ref.partition("#")
            zielf = ziel / datei if datei else f
            if not zielf.is_file():
                fehler.append(f"{f.name}: {ref} fehlt")
            elif anker and f'id="{anker}"' not in zielf.read_text(encoding="utf-8"):
                fehler.append(f"{f.name}: Anker {ref} fehlt")
    return fehler


def test():
    liste = lade()
    assert len(liste) >= 3, "mindestens 3 Anleitungen erwartet"
    # Eine Anleitung mit Sonderzeichen darf nichts ausbrechen lassen
    boese = dict(liste[0], slug="boese", titel='<script>x</script> "Q"', prompt="<b>&</b>", reel_url="", cover=None, bild=None, extra={"text": "<i>", "url": "https://x.de/\"><b>"},
                 schritte=["a", {"text": "<u>b</u>", "prompt": "</pre><b>"}])
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for n in ["logo.svg", "style.css", "script.js", "anleitungen.css", "anleitungen.js",
                  "adi.jpg", "index.html", "ueber-mich.html", "community.html", "impressum.html", "lernen.html"]:
            (tmp / n).write_text('<h2 id="warteliste-bereich"></h2><h2 id="datenschutz"></h2>' if n.endswith(".html") else "", encoding="utf-8")
        shutil.copytree(HIER.parent / "docs/bilder", tmp / "bilder", dirs_exist_ok=True) if (HIER.parent / "docs/bilder").is_dir() else None
        baue(tmp, liste + [boese])
        b = (tmp / "anleitung-boese.html").read_text(encoding="utf-8")
        assert not any(x in b for x in ("<script>x", "<u>", "</pre><b>", "<i>", "><b>\"")) and "&lt;script&gt;" in b, "Escaping kaputt"
        assert 'id="prompt-2"' in b and ".pdf" not in b and ".pdf" in seite_anleitung(boese, True)
        fehler = links_pruefen(tmp)
        assert not fehler, fehler
        for n in ["ueber-mich.html", "community.html", "impressum.html", "lernen.html"]:
            (tmp / n).rename(tmp / (n + ".weg"))
        fuer_github(tmp)
        assert not links_pruefen(tmp) and f'href="{DOMAIN}impressum.html#datenschutz"' in (tmp / "index.html").read_text(encoding="utf-8"), links_pruefen(tmp)
        for n in ["ueber-mich.html", "community.html", "impressum.html", "lernen.html"]:
            (tmp / (n + ".weg")).rename(tmp / n)
        baue(tmp, liste + [boese])
        sm = (tmp / "sitemap.xml").read_text(encoding="utf-8")
        assert sm.count("<url>") == len(list(tmp.glob("*.html"))) and "anleitungen.html" in sm
        with zipfile.ZipFile(tmp / "skill-rechnung-vergleichen.zip") as z:
            assert z.namelist() == ["rechnung-vergleichen/SKILL.md"], z.namelist()
        ue = (tmp / "anleitungen.html").read_text(encoding="utf-8")
        assert ue.count('class="karte anl-karte"') == len(liste) + 1
    assert familie("Claude (Opus 5.6)") == "Claude" and familie("Gmail und Gemini") == "Gemini" and familie("Colibri") == "Colibri"
    assert zwei("Einstellungen öffnen") == "Einstellungen <mark>öffnen</mark>" and zwei("<u>") == "<mark>&lt;u&gt;</mark>"
    karte = {"text": "a", "titel": "Haken prüfen", "weg": ["A", "<u>"]}
    assert "A › &lt;u&gt;" in spickzettel([karte]) and not spickzettel([karte, "b"])
    # Pflichtfeld-Prüfung greift
    try:
        pruefe(dict(liste[0], prompt=""))
        raise SystemExit("Pflichtfeld-Prüfung greift nicht")
    except AssertionError:
        pass
    print(f"Selbsttest ok: {len(liste)} Anleitungen, Links, Escaping, Sitemap")


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        test()
    else:
        l, github = lade(), sys.argv[1:] == ["github"]
        ziel = HIER.parent / "docs" if github else ZIEL
        baue(ziel, l)
        if github:
            mit = baue_pdf(ziel, l)
            for d in l:
                (ziel / f"anleitung-{d['slug']}.html").write_text(seite_anleitung(d, d["slug"] in mit), encoding="utf-8")
            fuer_github(ziel)
        f = links_pruefen(ziel)
        print(f"{len(l)} Anleitungen gebaut" + (f", Linkfehler: {f}" if f else ", Links ok") + (f", {len(mit)} PDF" if github else ""))
