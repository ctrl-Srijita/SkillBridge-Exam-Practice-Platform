document.getElementById('theme').onclick = () => {
  const r = document.documentElement;
  r.dataset.theme = localStorage.theme = r.dataset.theme === 'dark' ? 'light' : 'dark';
  dispatchEvent(new Event('themechange'));
};
const exam = document.getElementById('exam');
if (exam) {
  const sets = [...exam.querySelectorAll('fieldset')], palette = document.getElementById('palette');
  const timer = document.getElementById('timer'), status = document.getElementById('status');
  const end = Date.now() + timer.dataset.left * 1000;
  let at = 0, sending = false;
  const buttons = sets.map((_, i) => {
    const b = palette.appendChild(document.createElement('button'));
    b.textContent = i + 1; b.onclick = () => show(i); return b;
  });
  const show = i => {
    at = Math.max(0, Math.min(i, sets.length - 1));
    sets.forEach((s, n) => { s.hidden = n !== at; buttons[n].toggleAttribute('aria-current', n === at);
      const done = !!s.querySelector(':checked'); buttons[n].classList.toggle('done', done);
      buttons[n].title = done ? 'Answered' : 'Unanswered'; });
  };
  document.getElementById('prev').onclick = () => show(at - 1);
  document.getElementById('next').onclick = () => show(at + 1);
  document.getElementById('mark').onclick = () => buttons[at].classList.toggle('review');
  exam.onchange = async () => {
    show(at);
    try {
      const r = await fetch(exam.dataset.save, {method: 'POST', body: new FormData(exam)});
      status.textContent = r.ok ? 'Saved' : 'Not saved';
    } catch { status.textContent = 'Not saved. Check your connection.'; }
  };
  exam.onsubmit = e => { if (!sending && !confirm('Submit this test?')) e.preventDefault(); };
  const tick = () => {
    const s = Math.max(0, Math.ceil((end - Date.now()) / 1000));
    timer.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
    if (!s && !sending) { sending = true; exam.requestSubmit(); }
  };
  show(0); tick(); setInterval(tick, 500);
}

const eye = document.getElementById('eye');
if (eye) eye.onclick = () => {
  const input = document.getElementById('password');
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  eye.setAttribute('aria-pressed', show);
  eye.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
};

document.querySelectorAll('.flip').forEach(card => card.onclick = () => {
  card.setAttribute('aria-pressed', card.classList.toggle('turned'));
  card.classList.add('again');
});
if (exam) {
  const marks = () => [...document.querySelectorAll('#palette button')];
  const key = 'review:' + exam.action;
  const saved = JSON.parse(sessionStorage.getItem(key) || '[]');
  marks().forEach((b, i) => b.classList.toggle('review', saved.includes(i)));
  document.getElementById('mark').addEventListener('click', () => sessionStorage.setItem(key,
    JSON.stringify(marks().flatMap((b, i) => b.classList.contains('review') ? [i] : []))));
  exam.onsubmit = e => {
    const open = [...exam.querySelectorAll('fieldset')].filter(f => !f.querySelector(':checked')).length;
    if (!sending && !confirm(`Submit this test? ${open} unanswered.`)) e.preventDefault();
  };
  const timer = document.getElementById('timer');
  setInterval(() => timer.classList.toggle('low', /^0:/.test(timer.textContent)), 500);
}
