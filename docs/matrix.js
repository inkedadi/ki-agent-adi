// Matrix-Regen als Hintergrund (Canvas, liegt fest hinter allen Inhalten)
// ---- Einstellungen: hier anpassen ----
const MATRIX = {
  farbe: '#16A34A',       // Hauptfarbe der Zeichen (Grün)
  kopfFarbe: '#D9FFE6',   // helles erstes Zeichen jeder Spalte
  akzentFarbe: '#3CFF7A', // seltene Zeichen in Neongrün (Markenfarbe)
  akzentAnteil: 0.03,     // 3 % der Zeichen in Akzentfarbe
  schrift: 16,            // Zeichengröße in px (Spaltenbreite)
  tempo: 24,              // Bilder pro Sekunde (höher = schneller)
  spur: 0.08,             // wie schnell die Spur verblasst (höher = kürzer)
  zeichen: 'アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン0123456789ADIKI<>/{}=+*',
};

(() => {
  const canvas = document.createElement('canvas');
  canvas.id = 'matrix';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.prepend(canvas);
  const ctx = canvas.getContext('2d');
  const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;

  let breite, hoehe, spalten, tropfen;

  function groesse() {
    const dpr = Math.min(devicePixelRatio || 1, 2); // scharf, aber nicht zu teuer
    breite = innerWidth; hoehe = innerHeight;
    canvas.width = breite * dpr; canvas.height = hoehe * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    // auf dem Handy etwas kleinere Zeichen, damit genug Spalten entstehen
    const s = breite < 600 ? MATRIX.schrift - 3 : MATRIX.schrift;
    ctx.font = `${s}px "Geist Mono", monospace`;
    spalten = Math.ceil(breite / s);
    // jede Spalte startet auf zufälliger Höhe, damit es nicht wie eine Welle aussieht
    tropfen = Array.from({ length: spalten }, () => Math.random() * -hoehe / s);
    ctx.fillStyle = '#0A0A0C';
    ctx.fillRect(0, 0, breite, hoehe);
    return s;
  }

  let s = groesse();
  let timer;
  addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => { s = groesse(); if (ruhig) for (let i = 0; i < 40; i++) bild(); }, 150); });

  function bild() {
    // halbtransparent übermalen = Spur verblasst
    ctx.fillStyle = `rgba(10, 10, 12, ${MATRIX.spur})`;
    ctx.fillRect(0, 0, breite, hoehe);
    for (let i = 0; i < spalten; i++) {
      const y = tropfen[i] * s;
      if (y > 0) {
        const z = MATRIX.zeichen[(Math.random() * MATRIX.zeichen.length) | 0];
        // vorheriges Zeichen in Normalfarbe, aktuelles hell = leuchtender Kopf
        ctx.fillStyle = Math.random() < MATRIX.akzentAnteil ? MATRIX.akzentFarbe : MATRIX.farbe;
        ctx.fillText(z, i * s, y - s);
        ctx.fillStyle = MATRIX.kopfFarbe;
        ctx.fillText(MATRIX.zeichen[(Math.random() * MATRIX.zeichen.length) | 0], i * s, y);
      }
      // unten angekommen: zufällig neu oben starten
      if (y > hoehe && Math.random() > 0.975) tropfen[i] = 0;
      tropfen[i]++;
    }
  }

  // Wer Bewegung reduziert haben will, bekommt ein ruhiges Standbild
  if (ruhig) { for (let i = 0; i < 40; i++) bild(); return; }

  let zuletzt = 0;
  function schleife(t) {
    if (t - zuletzt >= 1000 / MATRIX.tempo) { bild(); zuletzt = t; }
    requestAnimationFrame(schleife); // pausiert im Hintergrund-Tab automatisch
  }
  requestAnimationFrame(schleife);
})();
