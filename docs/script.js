// Handy-Menü
const knopf = document.querySelector('.menu-knopf');
const nav = document.querySelector('.nav');
knopf?.addEventListener('click', () => {
  const offen = nav.classList.toggle('offen');
  knopf.setAttribute('aria-expanded', offen);
});

// Profilbild fehlt noch? Dann Ersatz-Grafik zeigen
document.querySelectorAll('.portrait-rahmen img').forEach(img => {
  const fehlt = () => img.closest('.portrait-rahmen').classList.add('ohne-bild');
  if (img.complete && !img.naturalWidth) fehlt();
  img.addEventListener('error', fehlt);
});

// Einblenden beim Scrollen
const beobachter = new IntersectionObserver(eintraege => {
  eintraege.forEach(e => { if (e.isIntersecting) { e.target.classList.add('sichtbar'); beobachter.unobserve(e.target); } });
}, { threshold: .12 });
document.querySelectorAll('.einblenden').forEach(el => beobachter.observe(el));

// Warteliste: nach dem Absenden zurück auf diese Seite, dort Danke-Hinweis zeigen
const warteliste = document.querySelector('#warteliste');
if (warteliste) {
  warteliste.elements._next.value = location.origin + location.pathname + '?danke#warteliste-bereich';
  if (new URLSearchParams(location.search).has('danke')) {
    warteliste.hidden = true;
    const hinweis = document.querySelector('#warteliste-hinweis');
    hinweis.textContent = 'Danke, du stehst auf der Warteliste! Ich melde mich, sobald die Werkstatt öffnet.';
    hinweis.classList.add('erfolg');
  }
}

// Lernseite: aktuelles Kapitel im Inhaltsverzeichnis hervorheben
const kapitelLinks = document.querySelectorAll('.inhalt a');
if (kapitelLinks.length) {
  const markieren = new IntersectionObserver(eintraege => {
    eintraege.forEach(e => {
      if (!e.isIntersecting) return;
      kapitelLinks.forEach(a => a.classList.toggle('aktiv', a.hash === '#' + e.target.id));
    });
  }, { rootMargin: '-30% 0px -60% 0px' });
  document.querySelectorAll('.lektion').forEach(s => markieren.observe(s));
}

// Social-Bereich: Handy zeigt YouTube, Instagram oder Facebook
const handy = document.querySelector('.handy[data-plattform]');
if (handy) {
  const reiter = handy.querySelectorAll('.handy-dock button');
  const karten = document.querySelectorAll('.plattform');
  const reihenfolge = ['youtube', 'instagram', 'facebook'];
  const zeigen = ziel => {
    handy.dataset.plattform = ziel;
    reiter.forEach(r => r.setAttribute('aria-selected', r.dataset.ziel === ziel));
    karten.forEach(k => k.classList.toggle('aktiv', k.dataset.ziel === ziel));
  };
  // wechselt alle 4 Sekunden von allein, bis jemand selbst auswählt
  let auto = matchMedia('(prefers-reduced-motion: reduce)').matches ? null
    : setInterval(() => zeigen(reihenfolge[(reihenfolge.indexOf(handy.dataset.plattform) + 1) % 3]), 4000);
  const stopp = () => { clearInterval(auto); auto = null; };
  reiter.forEach(r => r.addEventListener('click', () => { stopp(); zeigen(r.dataset.ziel); }));
  karten.forEach(k => k.addEventListener('mouseenter', () => { stopp(); zeigen(k.dataset.ziel); }));
  zeigen('youtube');
}
