/* Outils gratuits (scripts/build_tools.py). Aucun envoi, aucun enregistrement. */
(() => {
  const root = document.querySelector('[data-tool]');
  if (!root) return;
  const lang = document.documentElement.lang;
  const $ = id => document.getElementById(id);
  const num = el => parseFloat(String(el.value).replace(/\s/g, '').replace(',', '.'));
  const msg = JSON.parse(root.dataset.msg || '{}');
  const out = $('tool-out');
  const show = (big, small) => {
    out.replaceChildren();
    if (big) { const s = document.createElement('strong'); s.textContent = big; out.append(s); }
    out.append(small);
  };

  const budget = () => {
    const pay = $('b-date');
    const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    const now = new Date();
    if (!pay.value) pay.value = iso(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 12));
    const run = () => {
      const left = num($('b-left')), bills = num($('b-bills')) || 0;
      const [y, m, d] = pay.value.split('-').map(Number);
      const t = new Date();
      const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(t.getFullYear(), t.getMonth(), t.getDate())) / 864e5);
      if (!isFinite(left) || !pay.value) return show('', msg.fill);
      if (days < 1) return show('', msg.date);
      const rest = left - bills;
      if (rest <= 0) return show('0', msg.short);
      const f = v => v.toLocaleString(lang, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      show(f(Math.floor(rest / days * 100) / 100), (days === 1 ? msg.one : msg.ok).replace('{d}', days).replace('{r}', f(rest)));
    };
    root.addEventListener('input', run);
    run();
  };

  const pace = () => {
    const hms = s => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = String(s % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`; };
    const run = () => {
      const unit = $('p-unit').value === 'mi' ? 1.609344 : 1;
      const km = num($('p-dist')) * unit;
      const sec = (num($('p-h')) || 0) * 3600 + (num($('p-m')) || 0) * 60 + (num($('p-s')) || 0);
      const rows = $('p-rows');
      rows.replaceChildren();
      if (!(km > 0) || !(sec > 0)) return show('', msg.fill);
      const p = sec / km, k = `${hms(p)} /km`, mi = `${hms(p * 1.609344)} /mi`;
      const nf = v => v.toLocaleString(lang, { maximumFractionDigits: 1 });
      const miles = unit !== 1;
      show(miles ? mi : k, `${miles ? k : mi} · ${nf(3600 / p)} km/h · ${nf(3600 / p / 1.609344)} mph`);
      for (const [name, d] of [['5 km', 5], ['10 km', 10], [msg.half, 21.0975], [msg.full, 42.195]]) {
        const tr = document.createElement('tr'), th = document.createElement('th'), td = document.createElement('td');
        th.scope = 'row'; th.textContent = name; td.textContent = hms(p * d); tr.append(th, td); rows.append(tr);
      }
    };
    root.addEventListener('input', run);
    run();
  };

  const breath = () => {
    const ball = $('br-ball'), word = $('br-word'), btn = $('br-go');
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let start = 0, raf = 0;
    const stop = text => { cancelAnimationFrame(raf); raf = 0; ball.style.transform = ''; word.textContent = text; btn.textContent = msg.start; };
    const tick = now => {
      const [a, b] = $('br-pace').value.split('-').map(Number), t = (now - start) / 1000, total = +$('br-min').value * 60;
      if (t >= total) return stop(msg.done);
      const c = t % (a + b), inn = c < a, q = inn ? c / a : 1 - (c - a) / b;
      if (!calm) ball.style.transform = `scale(${0.45 + 0.55 * (0.5 - Math.cos(Math.PI * q) / 2)})`;
      word.textContent = `${inn ? msg.in : msg.out} ${Math.ceil(inn ? a - c : a + b - c)}`;
      raf = requestAnimationFrame(tick);
    };
    btn.addEventListener('click', () => {
      if (raf) return stop(msg.ready);
      start = performance.now(); btn.textContent = msg.stop; raf = requestAnimationFrame(tick);
    });
    for (const id of ['br-pace', 'br-min']) $(id).addEventListener('change', () => raf && stop(msg.ready));
  };

  const words = () => root.addEventListener('click', async ev => {
    const b = ev.target.closest('button');
    if (!b) return;
    try { await navigator.clipboard.writeText(b.previousElementSibling.textContent); b.textContent = msg.copied; }
    catch (e) { b.textContent = msg.fail; }
    setTimeout(() => { b.textContent = msg.copy; }, 1800);
  });

  ({ budget, pace, breath, words })[root.dataset.tool]();
})();
