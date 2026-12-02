const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const APP = !!window.Android;

// ---------- иконки ----------
const IC = {
  mouse:'<rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 6v4"/>',
  kb:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M6 12h.01M10 12h.01M14 12h.01M18 12h.01M7 16h10"/>',
  monitor:'<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
  more:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  max:'<path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/>',
  min:'<path d="M8 3v3a2 2 0 0 1-2 2H3M21 8h-3a2 2 0 0 1-2-2V3M3 16h3a2 2 0 0 1 2 2v3M16 21v-3a2 2 0 0 1 2-2h3"/>',
  play:'<polygon points="6 3 20 12 6 21 6 3" fill="currentColor"/>',
  pause:'<rect x="14" y="4" width="4" height="16" rx="1" fill="currentColor"/><rect x="6" y="4" width="4" height="16" rx="1" fill="currentColor"/>',
  playpause:'<polygon points="3 4 12 12 3 20" fill="currentColor" stroke="none"/><rect x="14" y="5" width="2.6" height="14" rx="1" fill="currentColor" stroke="none"/><rect x="19" y="5" width="2.6" height="14" rx="1" fill="currentColor" stroke="none"/>',
  prev:'<polygon points="19 20 9 12 19 4 19 20" fill="currentColor"/><path d="M5 19V5"/>',
  next:'<polygon points="5 4 15 12 5 20 5 4" fill="currentColor"/><path d="M19 5v14"/>',
  voldown:'<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/>',
  volup:'<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/>',
  mute:'<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="m22 9-6 6M16 9l6 6"/>',
  music:'<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  clip:'<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  link:'<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  send:'<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  power:'<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
  lock:'<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  moon:'<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  restart:'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  x:'<path d="M18 6 6 18M6 6l12 12"/>',
  sliders:'<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
  back:'<path d="m15 18-6-6 6-6"/>',
  rotate:'<rect x="2" y="7" width="20" height="10" rx="2"/><path d="M6 3.5A9 9 0 0 1 18 4M18 4l-2.5-1M18 4l-1 2.5"/>',
  gamepad:'<path d="M6 11h4M8 9v4"/><path d="M15 12h.01M18 10h.01"/><path d="M17.3 5H6.7a4 4 0 0 0-4 3.6L2 15a3 3 0 0 0 5.3 2l1.3-1.6h6.8L16.7 17A3 3 0 0 0 22 15l-.7-6.4A4 4 0 0 0 17.3 5Z"/>',
  air:'<path d="M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2"/><path d="M9.6 4.6A2 2 0 1 1 11 8H2"/><path d="M12.6 19.4A2 2 0 1 0 14 16H2"/>',
  mic:'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v1a7 7 0 0 1-14 0v-1M12 18v4"/>',
  bolt:'<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  folder:'<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.7-.9l-.8-1.2A2 2 0 0 0 7.9 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  file:'<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v5h6"/>',
  cpu:'<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  timer:'<path d="M10 2h4M12 14l3-3"/><circle cx="12" cy="14" r="8"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M6.3 17.7l-1.4 1.4M19.1 4.9l-1.4 1.4"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  globe:'<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>',
  upload:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5M12 3v12"/>',
  download:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
  trash:'<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  open:'<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
};
const svg = n => `<svg class="i" viewBox="0 0 24 24">${IC[n] || ''}</svg>`;
function paintIcons(root = document){ root.querySelectorAll('[data-i]').forEach(el => { if (!el.querySelector('svg')) el.insertAdjacentHTML('afterbegin', svg(el.dataset.i)); }); }
function setIcon(el, n){ const s = el.querySelector('svg'); if (s) s.outerHTML = svg(n); else el.insertAdjacentHTML('afterbegin', svg(n)); }
paintIcons();

// ---------- настройки ----------
const S = Object.assign({sens:1.6, accel:0.8, scroll:1, natural:true, vibro:true, wake:true, fs:false, fps:10, q:'1280,60', mode:'tap', air:1},
  JSON.parse(localStorage.getItem('settings') || '{}'));
const saveS = () => localStorage.setItem('settings', JSON.stringify(S));
const vib = ms => { if (!S.vibro) return; if (APP && Android.vibrate) Android.vibrate(ms); else if (navigator.vibrate) navigator.vibrate(ms); };
let toastT;
function toast(t){ const el = $('#toast'); el.textContent = t; el.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('show'), 1800); }

// ---------- полный экран приложения ----------
function setAppFs(on){
  S.fs = on; saveS();
  if (APP && Android.setFullscreen) Android.setFullscreen(on);
  else if (on) document.documentElement.requestFullscreen?.().catch(() => {});
  else if (document.fullscreenElement) document.exitFullscreen?.();
  $('#appFs').classList.toggle('on', on); setIcon($('#appFs'), on ? 'min' : 'max');
}
$('#appFs').onclick = () => { vib(10); setAppFs(!S.fs); };
if (APP) { $('#homeBtn').hidden = false; $('#homeBtn').onclick = () => Android.home(); setAppFs(S.fs); }
if (APP && Android.keepScreenOn) Android.keepScreenOn(S.wake);

// ---------- соединение ----------
const qs = new URLSearchParams(location.search);
let pin = qs.get('pin') || localStorage.getItem('pin') || '';
if (qs.get('pin')) { localStorage.setItem('pin', pin); history.replaceState(null, '', location.pathname); }

let ws = null, ok = false, retry = 0, info = {}, pingT = 0;
const H = {};  // обработчики сообщений сервера: on('sys', fn)
const on = (t, fn) => (H[t] = H[t] || []).push(fn);
function setStatus(on, text){ $('#pill').classList.toggle('on', on); $('#status').textContent = text; if (!on) $('#ping').textContent = ''; }
function connect(){
  if (!pin) { pin = (prompt('Введи PIN (он в меню значка PC Remote на ПК):') || '').trim(); localStorage.setItem('pin', pin); }
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${location.host}/ws?pin=${encodeURIComponent(pin)}`);
  ws.binaryType = 'arraybuffer';
  ws.onopen = () => { ok = true; retry = 0; };
  ws.onmessage = e => {
    if (e.data instanceof ArrayBuffer) {
      const type = new Uint8Array(e.data, 0, 1)[0];
      if (type === 1) return showFrame(new Blob([new Uint8Array(e.data, 1)], {type:'image/jpeg'}));
      if (type === 2) return window.onAudio && window.onAudio(e.data);
      return;
    }
    const m = JSON.parse(e.data);
    (H[m.t] || []).forEach(f => f(m));
    if (m.t === 'pong') { const ms = Math.round(performance.now() - m.ts); $('#ping').textContent = ' · ' + ms + ' мс'; return; }
    if (m.t === 'clip') {
      $('#clip').value = m.s;
      if (APP && Android.copy) Android.copy(m.s); else { navigator.clipboard?.writeText(m.s).catch(() => {}); toast('Получено с ПК'); }
      return;
    }
    if (m.t === 'hello') {
      info = m; setStatus(true, m.via === 'internet' ? 'Через интернет' : 'В сети'); $('#pcname').textContent = m.host;
      if (APP && Android.saveRemote && m.remote && m.via === 'lan')
        Android.saveRemote(JSON.stringify({id:m.id, key:m.remote.key, topic:m.remote.topic}));
      clearInterval(pingT); const ping = () => send({t:'ping', ts:performance.now()}); ping(); pingT = setInterval(ping, 3000);
      if (live) sendLive();
      window.onConnected && window.onConnected();
    }
  };
  ws.onclose = e => {
    ok = false; clearInterval(pingT);
    if (e.code === 4003) { setStatus(false, 'Неверный PIN'); pin = ''; localStorage.removeItem('pin'); }
    else if (e.code === 4029) setStatus(false, 'Много попыток, подожди минуту');
    else setStatus(false, 'Переподключение…');
    setTimeout(connect, Math.min(5000, 400 * ++retry));
  };
}
const send = o => { if (ok && ws.readyState === 1) ws.send(JSON.stringify(o)); };
connect();

// ---------- вкладки ----------
$$('nav button').forEach(b => b.onclick = () => {
  vib(8);
  $$('nav button').forEach(x => x.classList.toggle('active', x === b));
  $$('.tab').forEach(t => t.classList.toggle('active', t.id === 'tab-' + b.dataset.tab));
  if (b.dataset.tab !== 'screen' && live && !fsvOpen) toggleLive(false);
  if (b.dataset.tab !== 'kb') $('#kbin').blur();
  window.onTab && window.onTab(b.dataset.tab);
});

// ---------- движение и скролл ----------
let mdx = 0, mdy = 0, lastSend = 0, moveTimer = 0;
function flushMove(){
  moveTimer = 0;
  if (!mdx && !mdy) return;
  send({t:'move', dx:+mdx.toFixed(2), dy:+mdy.toFixed(2)});
  mdx = mdy = 0; lastSend = performance.now();
}
function queueMove(dx, dy){
  mdx += dx; mdy += dy;
  const wait = 8 - (performance.now() - lastSend);
  if (wait <= 0) flushMove(); else if (!moveTimer) moveTimer = setTimeout(flushMove, wait);
}
let sAccX = 0, sAccY = 0;
function queueScroll(dx, dy){
  const k = S.scroll / 22, dir = S.natural ? 1 : -1;
  sAccY += dy * k * dir; sAccX += dx * k * -dir;
  const iy = Math.trunc(sAccY), ix = Math.trunc(sAccX);
  if (iy || ix) { sAccY -= iy; sAccX -= ix; send({t:'scroll', dx:ix, dy:iy}); }
}
const centroid = tl => { let x = 0, y = 0; for (const t of tl) { x += t.clientX; y += t.clientY; } return [x / tl.length, y / tl.length]; };

// тачпад-жесты на любом элементе
function attachPad(el, enabled = () => true){
  let g = null; const dots = new Map();
  const local = t => { const r = el.getBoundingClientRect(); return [t.clientX - r.left, t.clientY - r.top]; };
  const ripple = t => { const [x, y] = local(t); const d = document.createElement('div'); d.className = 'ripple'; d.style.left = x + 'px'; d.style.top = y + 'px'; el.appendChild(d); setTimeout(() => d.remove(), 450); };
  const drawDots = e => {
    if (el.id !== 'pad') return;
    for (const t of e.changedTouches) {
      let d = dots.get(t.identifier);
      if (e.type === 'touchend' || e.type === 'touchcancel') { d && d.remove(); dots.delete(t.identifier); continue; }
      if (!d) { d = document.createElement('div'); d.className = 'touchdot'; el.appendChild(d); dots.set(t.identifier, d); }
      const [x, y] = local(t); d.style.left = x + 'px'; d.style.top = y + 'px';
    }
  };
  el.addEventListener('touchstart', e => {
    if (!enabled()) return; e.preventDefault(); drawDots(e);
    const hint = $('#hint'); if (hint && el.id === 'pad') hint.style.opacity = 0;
    const n = e.touches.length;
    if (!g) g = {start: performance.now(), moved: 0, max: 0, drag: false, hold: null, first: e.touches[0]};
    g.max = Math.max(g.max, n); [g.x, g.y] = centroid(e.touches);
    clearTimeout(g.hold);
    if (n === 1 && g.max === 1) g.hold = setTimeout(() => {
      if (g && g.moved < 10) { g.drag = true; send({t:'down', b:'left'}); vib(40); el.classList.add('drag'); }
    }, 450);
  }, {passive:false});
  el.addEventListener('touchmove', e => {
    if (!enabled() || !g) return; e.preventDefault(); drawDots(e);
    const n = e.touches.length, [x, y] = centroid(e.touches);
    const dx = x - g.x, dy = y - g.y; g.x = x; g.y = y;
    g.moved += Math.abs(dx) + Math.abs(dy);
    if (g.moved > 10) clearTimeout(g.hold);
    if (n === 1) { const sp = Math.hypot(dx, dy), k = S.sens * (1 + S.accel * Math.min(sp, 40) / 12); queueMove(dx * k, dy * k); }
    else if (n === 2) queueScroll(dx, dy);
  }, {passive:false});
  const end = e => {
    if (!g) return; e.preventDefault(); drawDots(e);
    if (e.touches.length) { [g.x, g.y] = centroid(e.touches); return; }
    clearTimeout(g.hold);
    if (g.drag) { send({t:'up', b:'left'}); el.classList.remove('drag'); }
    else if (performance.now() - g.start < 260 && g.moved < 14) {
      send({t:'click', b: g.max === 1 ? 'left' : g.max === 2 ? 'right' : 'middle'}); vib(10); ripple(e.changedTouches[0]);
    }
    g = null; sAccX = sAccY = 0;
  };
  el.addEventListener('touchend', end, {passive:false});
  el.addEventListener('touchcancel', end, {passive:false});
}
attachPad($('#pad'));

// полоса скролла
const vs = $('#vscroll'); let vsY = 0;
vs.addEventListener('touchstart', e => { e.preventDefault(); vsY = e.touches[0].clientY; vs.classList.add('act'); }, {passive:false});
vs.addEventListener('touchmove', e => { e.preventDefault(); const y = e.touches[0].clientY; queueScroll(0, (y - vsY) * 1.5); vsY = y; }, {passive:false});
vs.addEventListener('touchend', () => vs.classList.remove('act'));

// кнопки мыши: держишь — кнопка зажата
$$('.mb').forEach(b => {
  b.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); b.setPointerCapture(e.pointerId); send({t:'down', b:b.dataset.b}); vib(10); b.classList.add('pressed'); });
  const up = e => { e.stopPropagation(); send({t:'up', b:b.dataset.b}); b.classList.remove('pressed'); };
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up);
  b.addEventListener('contextmenu', e => e.preventDefault());
  b.addEventListener('touchstart', e => e.stopPropagation(), {passive:true});
});

// ---------- клавиатура ----------
const mods = new Set();
$$('.mod').forEach(b => b.addEventListener('click', () => {
  const m = b.dataset.m; mods.has(m) ? mods.delete(m) : mods.add(m);
  b.classList.toggle('on', mods.has(m)); vib(10);
}));
function clearMods(){ mods.clear(); $$('.mod').forEach(b => b.classList.remove('on')); }
function pressKey(k){ if (mods.size) { send({t:'combo', k:[...mods, k]}); clearMods(); } else send({t:'key', k}); }

const fk = $('#fkeys');
for (let i = 1; i <= 12; i++) fk.insertAdjacentHTML('beforeend', `<button class="key" data-k="f${i}">F${i}</button>`);
[['insert','Ins'],['print_screen','PrtSc'],['caps_lock','Caps'],['menu','Меню']]
  .forEach(([k, l]) => fk.insertAdjacentHTML('beforeend', `<button class="key" data-k="${k}">${l}</button>`));

document.addEventListener('pointerdown', e => {
  const b = e.target.closest('button[data-k]'); if (!b) return;
  e.preventDefault(); vib(10);
  const k = b.dataset.k; pressKey(k); b.classList.add('pressed');
  const rep = /^(backspace|delete|up|down|left|right|page_up|page_down|media_volume_(up|down)|space)$/.test(k);
  let t1 = rep ? setTimeout(function r(){ send({t:'key', k}); t1 = setTimeout(r, 55); }, 400) : 0;
  const stop = () => { clearTimeout(t1); b.classList.remove('pressed'); document.removeEventListener('pointerup', stop); document.removeEventListener('pointercancel', stop); };
  document.addEventListener('pointerup', stop); document.addEventListener('pointercancel', stop);
});
$$('[data-c]').forEach(b => b.addEventListener('click', () => { send({t:'combo', k:b.dataset.c.split('+')}); vib(10); }));

// живой ввод: шлём разницу между старым и новым текстом поля
function liveInput(el){
  const SEED = ' '; let prev = SEED, composing = false;
  el.value = SEED;
  const reseed = () => { el.value = SEED; prev = SEED; };
  el.addEventListener('compositionstart', () => composing = true);
  el.addEventListener('compositionend', () => composing = false);
  el.addEventListener('input', () => {
    const v = el.value;
    let i = 0; while (i < prev.length && i < v.length && prev[i] === v[i]) i++;
    const del = prev.length - i, add = v.slice(i);
    if (del) send({t:'key', k:'backspace', n:del});
    if (add) {
      if (mods.size && add.length === 1 && add !== '\n') { send({t:'combo', k:[...mods, add.toLowerCase()]}); clearMods(); reseed(); return; }
      send({t:'type', s:add});
    }
    prev = v;
    if (!composing && (v.length === 0 || add.includes('\n') || v.length > 300)) reseed();
  });
  el.addEventListener('focus', () => { const l = el.value.length; el.setSelectionRange(l, l); });
  el.addEventListener('blur', reseed);
}
liveInput($('#kbin')); liveInput($('#fskb'));

// ---------- экран ----------
let live = false, lastUrl = null, frames = 0, fsvOpen = false;
const img = $('#screen'), fsimg = $('#fsimg');
function sendLive(){ const [w, q] = S.q.split(',').map(Number); send({t:'live', on:live, fps:S.fps, w, q}); }
function toggleLive(on){
  live = on ?? !live;
  if (live && info.screen === false) { toast('На ПК нет mss/Pillow — трансляция недоступна'); live = false; }
  const b = $('#liveBtn'); setIcon(b, live ? 'pause' : 'play'); b.lastElementChild.textContent = live ? 'Пауза' : 'Старт';
  b.classList.toggle('on', live);
  if (!live) $('#fpsInfo').style.display = 'none';
  sendLive();
}
function showFrame(blob){
  if (!live) return;
  frames++;
  const url = URL.createObjectURL(blob);
  const target = fsvOpen ? fsimg : img;
  target.onload = () => { if (lastUrl) URL.revokeObjectURL(lastUrl); lastUrl = url; };
  target.src = url;
  if (!fsvOpen) { img.hidden = false; $('#ph').style.display = 'none'; }
}
setInterval(() => { if (live) { const f = $('#fpsInfo'); f.textContent = frames + ' к/с'; f.style.display = 'block'; } frames = 0; }, 1000);
$('#liveBtn').onclick = () => { vib(10); toggleLive(); };
$('#startLive').onclick = () => { vib(10); toggleLive(true); };
document.addEventListener('visibilitychange', () => { if (document.hidden && live) toggleLive(false); });

function segBind(id, key, after){
  const seg = $(id);
  seg.querySelectorAll('button').forEach(b => {
    b.classList.toggle('on', String(S[key]) === b.dataset.v);
    b.onclick = () => { S[key] = key === 'fps' ? +b.dataset.v : b.dataset.v; saveS(); vib(8); seg.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); after && after(); };
  });
}
segBind('#fpsSeg', 'fps', () => live && sendLive());
segBind('#qSeg', 'q', () => live && sendLive());
segBind('#modeSeg', 'mode', syncFsMode);

// координаты касания с учётом чёрных полос (object-fit: contain)
function absFrom(el, cx, cy){
  const r = el.getBoundingClientRect(), nw = el.naturalWidth || 16, nh = el.naturalHeight || 9;
  const sc = Math.min(r.width / nw, r.height / nh), w = nw * sc, h = nh * sc;
  const x = (cx - r.left - (r.width - w) / 2) / w, y = (cy - r.top - (r.height - h) / 2) / h;
  if (x < 0 || x > 1 || y < 0 || y > 1) return null;
  return {x, y};
}
function tapClick(el, enabled){
  let hold = null, st = null, ptrs = 0;
  el.addEventListener('pointerdown', () => ptrs++, true);
  const dec = () => { ptrs = Math.max(0, ptrs - 1); };
  el.addEventListener('pointerup', dec, true); el.addEventListener('pointercancel', dec, true);
  el.addEventListener('pointerdown', e => {
    if (!enabled()) return;
    if (ptrs > 1) { clearTimeout(hold); hold = null; return; }
    st = e;
    hold = setTimeout(() => { hold = null; const p = absFrom(el, st.clientX, st.clientY); if (p) { send({t:'abs', ...p}); send({t:'click', b:'right'}); vib(40); } }, 500);
  });
  el.addEventListener('pointerup', e => {
    if (!enabled() || !hold) return; clearTimeout(hold); hold = null;
    if (Math.hypot(e.clientX - st.clientX, e.clientY - st.clientY) > 15) return;
    const p = absFrom(el, e.clientX, e.clientY); if (!p) return;
    send({t:'abs', ...p}); send({t:'click', b:'left'}); vib(10);
  });
  el.addEventListener('pointercancel', () => { clearTimeout(hold); hold = null; });
  el.addEventListener('contextmenu', e => e.preventDefault());
}
tapClick(img, () => S.mode === 'tap');
attachPad(img, () => S.mode === 'pad');

// полноэкранный просмотр
const fsv = $('#fsv');
let barT;
function showBar(){ $('#fsBar').classList.remove('hide'); clearTimeout(barT); barT = setTimeout(() => $('#fsBar').classList.add('hide'), 3000); }
function syncFsMode(){ $$('#fsBar [data-fm]').forEach(b => b.classList.toggle('on', b.dataset.fm === S.mode)); }
function openFsv(){
  fsvOpen = true; fsv.classList.add('show'); syncFsMode(); showBar();
  if (img.src) fsimg.src = img.src;
  if (!live) toggleLive(true);
  if (APP && Android.setFullscreen) Android.setFullscreen(true);
  else fsv.requestFullscreen?.().catch(() => {});
}
function closeFsv(){
  Z.s = 1; applyZoom();
  fsvOpen = false; fsv.classList.remove('show'); $('#fskb').blur();
  if (APP) { Android.setFullscreen(S.fs); Android.setOrientation && Android.setOrientation('auto'); }
  else if (document.fullscreenElement) document.exitFullscreen?.();
  if (fsimg.src) img.src = fsimg.src;
}
$('#openFsv').onclick = openFsv; $('#fsBig').onclick = () => { vib(10); openFsv(); };
$('#fsExit').onclick = closeFsv;
$$('#fsBar [data-fm]').forEach(b => b.onclick = () => { S.mode = b.dataset.fm; saveS(); syncFsMode(); segBind('#modeSeg', 'mode', syncFsMode); showBar(); vib(8); });
$('#fsKb').onclick = () => { const k = $('#fskb'); document.activeElement === k ? k.blur() : k.focus(); showBar(); };
let land = false;
$('#fsRot').onclick = () => {
  land = !land; showBar(); vib(10);
  if (APP && Android.setOrientation) Android.setOrientation(land ? 'landscape' : 'auto');
  else screen.orientation?.lock?.(land ? 'landscape' : 'natural').catch(() => toast('Поверни телефон'));
};
$('#fsGrab').addEventListener('pointerdown', e => { e.stopPropagation(); showBar(); });
tapClick(fsimg, () => S.mode === 'tap');

// масштаб двумя пальцами (в режиме «клик»)
const Z = {s:1, x:0, y:0};
function applyZoom(){
  Z.s = Math.min(6, Math.max(1, Z.s));
  if (Z.s === 1) { Z.x = 0; Z.y = 0; }
  const w = innerWidth, h = innerHeight;
  Z.x = Math.min(0, Math.max(w - w * Z.s, Z.x)); Z.y = Math.min(0, Math.max(h - h * Z.s, Z.y));
  fsimg.style.transform = `translate(${Z.x}px,${Z.y}px) scale(${Z.s})`;
  $('#fsZoom').hidden = Z.s === 1;
}
(() => {
  let pz = null;
  fsimg.addEventListener('touchstart', e => {
    if (S.mode !== 'tap' || e.touches.length !== 2) return;
    const [a, b] = e.touches;
    pz = {d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), cx: (a.clientX + b.clientX) / 2, cy: (a.clientY + b.clientY) / 2, s: Z.s, x: Z.x, y: Z.y};
  }, {passive:true});
  fsimg.addEventListener('touchmove', e => {
    if (!pz || e.touches.length !== 2) return;
    e.preventDefault();
    const [a, b] = e.touches;
    const d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
    const cx = (a.clientX + b.clientX) / 2, cy = (a.clientY + b.clientY) / 2;
    const ns = Math.min(6, Math.max(1, pz.s * d / pz.d));
    // точка под пальцами остаётся на месте
    Z.x = cx - (pz.cx - pz.x) * ns / pz.s; Z.y = cy - (pz.cy - pz.y) * ns / pz.s; Z.s = ns;
    applyZoom();
  }, {passive:false});
  fsimg.addEventListener('touchend', e => { if (e.touches.length < 2) pz = null; });
})();
$('#fsZoom').onclick = () => { Z.s = 1; applyZoom(); showBar(); };
attachPad(fsimg, () => S.mode === 'pad');
document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && fsvOpen && !APP) closeFsv(); });
window.onAndroidBack = () => {
  if (window.extraBack && window.extraBack()) return true;
  if (fsvOpen) { closeFsv(); return true; }
  return false;
};

// ---------- ещё ----------
const POWER_ASK = {shutdown:'Выключить компьютер?', restart:'Перезагрузить компьютер?', sleep:'Отправить компьютер в сон?'};
$$('[data-p]').forEach(b => b.onclick = () => {
  const a = b.dataset.p;
  if (POWER_ASK[a] && !confirm(POWER_ASK[a])) return;
  send({t:'power', a}); vib(30); toast(a === 'cancel' ? 'Выключение отменено' : 'Команда отправлена');
});
$('#urlBtn').onclick = () => { const u = $('#url').value.trim(); if (u) { send({t:'url', u}); toast('Открываю на ПК'); vib(15); } };
$('#clipSend').onclick = () => { send({t:'clip_set', s:$('#clip').value}); vib(15); toast('Отправлено в буфер ПК'); };
$('#clipGet').onclick = () => { send({t:'clip_get'}); vib(15); };
$('#clipPaste').onclick = () => { send({t:'clip_set', s:$('#clip').value}); setTimeout(() => send({t:'combo', k:['ctrl','v']}), 80); vib(15); };

for (const id of ['sens', 'accel', 'scroll', 'air']) {
  const el = $('#' + id), lab = $('#' + id + 'V');
  el.value = S[id]; lab.textContent = (+S[id]).toFixed(1);
  el.oninput = () => { S[id] = +el.value; lab.textContent = (+el.value).toFixed(1); saveS(); };
}
for (const id of ['natural', 'vibro', 'wake']) {
  const el = $('#' + id); el.checked = S[id];
  el.onchange = () => { S[id] = el.checked; saveS(); if (id === 'wake' && APP && Android.keepScreenOn) Android.keepScreenOn(el.checked); };
}
$('#resetPin').onclick = () => { localStorage.removeItem('pin'); pin = ''; ws && ws.close(); };
