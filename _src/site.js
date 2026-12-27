const root = document.documentElement;
const archive = document.querySelector('#publications');
const filters = archive.querySelectorAll('[data-filter]');
const languageButtons = document.querySelectorAll('[data-lang]');
const navLinks = document.querySelectorAll('nav a');
const articles = archive.querySelectorAll('.entry');
const statusLine = archive.querySelector('.results');

function countPapers() {
  const count = archive.querySelectorAll('.entry:not([hidden])').length;
  statusLine.textContent = root.lang === 'ja' ? count + '件' : count + (count === 1 ? ' publication' : ' publications');
}

function setLang(language) {
  root.lang = language;
  for (const button of languageButtons) {
    button.setAttribute('aria-pressed', button.dataset.lang === language);
  }
  document.querySelector('nav').setAttribute('aria-label', language === 'ja' ? '主要メニュー' : 'Main');
  countPapers();
  markSection();
}

function filterPapers(mode) {
  for (const button of filters) {
    button.setAttribute('aria-pressed', button.dataset.filter === mode);
  }
  for (const article of articles) {
    article.hidden = mode === 'first' && !article.hasAttribute('data-first');
  }
  for (const year of archive.querySelectorAll('.group')) {
    year.hidden = !year.querySelector('.entry:not([hidden])');
  }
  countPapers();
}

function revealArchive(hash) {
  const details = document.getElementById(hash.slice(1));
  if (!(details instanceof HTMLDetailsElement)) return;
  details.open = true;
  if (details === archive) filterPapers('all');
  details.querySelector('summary').focus({preventScroll:true});
  details.scrollIntoView();
}

let current;
function markSection() {
  let active;
  for (const link of navLinks) {
    if (document.getElementById(link.hash.slice(1)).getBoundingClientRect().top <= 105) active = link;
  }
  if (current === active) return;
  if (current) current.removeAttribute('aria-current');
  if (active) active.setAttribute('aria-current', 'location');
  current = active;
}

for (const button of languageButtons) button.onclick = () => setLang(button.dataset.lang);
for (const button of filters) button.onclick = () => filterPapers(button.dataset.filter);
for (const link of document.querySelectorAll('.jump')) {
  link.onclick = () => { if (location.hash === link.hash) revealArchive(link.hash); };
}
addEventListener('hashchange', () => revealArchive(location.hash));
addEventListener('scroll', markSection, {passive:true});
addEventListener('resize', markSection);
revealArchive(location.hash);
setLang('en');
