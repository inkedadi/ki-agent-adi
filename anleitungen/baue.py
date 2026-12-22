#!/usr/bin/env python3
"""Baut aus den JSON-Dateien in diesem Ordner die Anleitungsseiten der Webseite.

Aufruf:
  python baue.py          baut nach ../webseite (anleitungen.html, anleitung-<name>.html, sitemap.xml)
  python baue.py github   baut nach ../docs (GitHub Pages, Adrian 22.12.2026); Start, Über mich, Impressum zeigen dann auf kiagentadi.de
  python baue.py test     Selbsttest, schreibt nichts in ../webseite

Jede Anleitung ist eine Datei <name>.json. Pflichtfelder: titel, programm, stichworte, kurz, ergebnis,
brauchst [{text, kosten: kostenlos|bezahlt}], schritte, prompt, fehler, stand (JJJJ-MM-TT).
Optional: prompt_hinweis, hinweise, ki, reel_url, quellen [{titel, url}], skill (Ordnername unter skills/, wird als ZIP zum Herunterladen angeboten).
Nur Standardbibliothek, keine fremden Dienste auf den fertigen Seiten.
"""
import html, json, re, sys, tempfile, zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = HIER.parent / "webseite"
DOMAIN = "https://kiagentadi.de/"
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


def seite(titel, beschreibung, inhalt, aktuell="", skripte=""):
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titel)}</title>
<meta name="description" content="{E(beschreibung)}">
<link rel="icon" href="logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="anleitungen.css">
</head>
<body>

{NAV.format(aktuell=aktuell)}

<main>
{inhalt}
</main>

{FUSS}

<script src="matrix.js"></script>
<script src="script.js"></script>
{skripte}</body>
</html>
"""


def datum(iso):
    j, m, t = iso.split("-")
    return f"{int(t)}. {MONATE[int(m) - 1]} {j}"


def lade():
    liste = []
    for f in sorted(HIER.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["slug"] = f.stem
        pruefe(d)
        liste.append(d)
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
    for u in [d.get("reel_url", "")] + [q["url"] for q in d.get("quellen", [])]:
        assert not u or u.startswith("https://"), f"{n}: Links nur mit https"


def seite_anleitung(d):
    ki = f'<p class="tipp achtung ki-hinweis">{E(d["ki"])}</p>' if d.get("ki") else ""
    brauchst = "".join(
        f'<li><span class="marke {"gut" if b["kosten"] == "kostenlos" else "schlecht"}">{E(b["kosten"])}</span><span>{E(b["text"])}</span></li>'
        for b in d["brauchst"])
    schritte = "".join(f"<li>{E(s)}</li>" for s in d["schritte"])
    pr_h = f'<p class="klein">{E(d["prompt_hinweis"])}</p>' if d.get("prompt_hinweis") else ""
    skill = ""
    if d.get("skill"):
        skill = f"""<h2>Geschenk: der fertige Claude-Skill</h2>
    <p>Ein Skill ist eine Anleitung, die Claude sich merkt. Einmal hochgeladen, musst du den Prompt nie wieder einfügen.</p>
    <div class="knoepfe"><a class="btn" href="skill-{E(d["skill"])}.zip" download>Skill herunterladen (ZIP)</a></div>
    <p class="klein">So geht es: In Claude die Skills öffnen (Anpassen oder Plugins), auf Plus oder Hinzufügen klicken und die ZIP hochladen.
      Dafür muss in den Einstellungen das Erstellen von Dateien eingeschaltet sein. Geht laut Claude-Hilfe auch im kostenlosen Tarif.</p>"""
    hinweise = ""
    if d.get("hinweise"):
        hinweise = '<h2>Gut zu wissen</h2><ul class="liste">' + "".join(f"<li>{E(h)}</li>" for h in d["hinweise"]) + "</ul>"
    if d.get("quellen"):
        quellen = "<ul class=\"liste\">" + "".join(
            f'<li><a href="{E(q["url"])}" target="_blank" rel="noopener">{E(q["titel"])}</a></li>' for q in d["quellen"]) + "</ul>"
    else:
        quellen = "<p>Dafür gibt es keine fremde Quelle. Prompt, Modell und Credits sind von mir selbst getestet.</p>"
    reel = (f'<a class="btn hell" href="{E(d["reel_url"])}" target="_blank" rel="noopener">Das Reel dazu ansehen</a>'
            if d.get("reel_url") else "")
    inhalt = f"""  <div class="wrap seitenkopf anl-kopf">
    <a class="zurueck" href="anleitungen.html">Alle Anleitungen</a>
    <span class="status mono"><i></i> {E(d["programm"])} · Stand {E(datum(d["stand"]))}</span>
    <h1>{E(d["titel"])}</h1>
    <p class="lead">{E(d["kurz"])}</p>
  </div>
  <div class="wrap anl">
    {ki}
    <h2>Das kommt am Ende heraus</h2>
    <p>{E(d["ergebnis"])}</p>
    <h2>Das brauchst du</h2>
    <ul class="brauchst">{brauchst}</ul>
    <h2>Schritt für Schritt</h2>
    <ol class="projekt-schritte anl-schritte">{schritte}</ol>
    <h2>Dein Prompt</h2>
    <div class="prompt-box">
      <pre class="prompt" id="prompt">{E(d["prompt"])}</pre>
      <button class="btn klein kopieren" type="button" data-ziel="prompt">Kopieren</button>
    </div>
    {pr_h}
    {skill}
    <h2>Häufiger Fehler</h2>
    <p class="tipp achtung">{E(d["fehler"])}</p>
    {hinweise}
    <h2>Quellen</h2>
    {quellen}
    <div class="knoepfe">{reel}<a class="btn hell" href="anleitungen.html">Mehr Anleitungen</a></div>
    {FOLGEN}
  </div>"""
    return seite(f'{d["titel"]} – KI-Agent Adi', d["kurz"], inhalt, skripte='<script src="anleitungen.js"></script>\n')


def seite_uebersicht(liste):
    programme = sorted({d["programm"] for d in liste})
    filter_ = '<button type="button" class="filter" data-programm="" aria-pressed="true">Alle</button>' + "".join(
        f'<button type="button" class="filter" data-programm="{E(p)}" aria-pressed="false">{E(p)}</button>' for p in programme)
    karten = ""
    for d in sorted(liste, key=lambda x: x["stand"], reverse=True):
        suche = " ".join([d["titel"], d["programm"], d["kurz"]] + d["stichworte"]).lower()
        chips = "".join(f"<li>{E(s)}</li>" for s in d["stichworte"][:4])
        karten += f"""
      <a class="karte anl-karte" href="anleitung-{d["slug"]}.html" data-programm="{E(d["programm"])}" data-suche="{E(suche)}">
        <span class="marke gut">{E(d["programm"])}</span>
        <h3>{E(d["titel"])}</h3>
        <p>{E(d["kurz"])}</p>
        <ul class="chips">{chips}</ul>
      </a>"""
    inhalt = f"""  <div class="wrap seitenkopf">
    <span class="status mono"><i></i> Kostenlos, ohne Anmeldung</span>
    <h1>Anleitungen, <mark>Schritt für Schritt.</mark></h1>
    <p class="lead">Zu jedem Reel gibt es hier die Anleitung zum Nachmachen. Such nach einem Stichwort aus dem Video oder nach dem Programm.</p>
  </div>
  <div class="wrap anl-liste">
    <div class="suchzeile">
      <label for="suche" class="mono">Stichwort oder Programm</label>
      <input id="suche" type="search" placeholder="zum Beispiel: Widget, Foto, Video" autocomplete="off">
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


GITHUB = "https://inkedadi.github.io/ki-agent-adi/"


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
    boese = dict(liste[0], slug="boese", titel='<script>x</script> "Q"', prompt="<b>&</b>", reel_url="")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for n in ["logo.svg", "style.css", "script.js", "matrix.js", "anleitungen.css", "anleitungen.js",
                  "index.html", "ueber-mich.html", "community.html", "impressum.html", "lernen.html"]:
            (tmp / n).write_text('<h2 id="warteliste-bereich"></h2><h2 id="datenschutz"></h2>' if n.endswith(".html") else "", encoding="utf-8")
        baue(tmp, liste + [boese])
        b = (tmp / "anleitung-boese.html").read_text(encoding="utf-8")
        assert "<script>x" not in b and "&lt;script&gt;" in b, "Escaping kaputt"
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
            fuer_github(ziel)
        f = links_pruefen(ziel)
        print(f"{len(l)} Anleitungen gebaut" + (f", Linkfehler: {f}" if f else ", Links ok"))
