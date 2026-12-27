// Suche und Filter auf der Übersicht, Kopieren und Teilen auf den Anleitungen. Alles lokal, keine Cookies, keine fremden Dienste.
const suche = document.querySelector('#suche');
if (suche) {
  const karten = [...document.querySelectorAll('.anl-karte')];
  const filter = [...document.querySelectorAll('.filter')];
  const treffer = document.querySelector('#treffer');
  const keine = document.querySelector('#keine');
  let programm = '';
  const zeigen = () => {
    const woerter = suche.value.toLowerCase().split(/\s+/).filter(Boolean);
    let n = 0;
    karten.forEach(k => {
      const ok = (!programm || k.dataset.programm === programm) && woerter.every(w => k.dataset.suche.includes(w));
      k.hidden = !ok;
      if (ok) n++;
    });
    treffer.textContent = n === 1 ? '1 Anleitung' : n + ' Anleitungen';
    keine.hidden = n > 0;
  };
  suche.addEventListener('input', zeigen);
  filter.forEach(f => f.addEventListener('click', () => {
    programm = f.dataset.programm;
    filter.forEach(x => x.setAttribute('aria-pressed', x === f));
    zeigen();
  }));
}

document.querySelectorAll('.kopieren').forEach(knopf => {
  knopf.addEventListener('click', async () => {
    const text = document.getElementById(knopf.dataset.ziel).textContent;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Ältere Browser oder kein sicherer Kontext: Text markieren und kopieren
      const t = document.createElement('textarea');
      t.value = text; document.body.appendChild(t); t.select();
      document.execCommand('copy'); t.remove();
    }
    knopf.textContent = 'Kopiert';
    setTimeout(() => { knopf.textContent = 'Kopieren'; }, 2000);
  });
});

// Teilen nur zeigen, wo das Gerät es kann (vor allem am Handy)
const teilen = document.querySelector('.teilen');
if (teilen && navigator.share) {
  teilen.hidden = false;
  teilen.addEventListener('click', () => navigator.share({ title: document.title, url: location.href }).catch(() => {}));
}
