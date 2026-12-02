// PC Remote — дополнительные разделы: кнопки, звук, файлы, система, процессы,
// питание, геймпад, аэромышь, голосовой ввод, уведомления, звук с ПК.
// Использует общие функции из app.js: $, $$, send, on, toast, vib, S, saveS, svg, paintIcons, APP.

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtBytes = b => { if (!b && b !== 0) return '–'; const u = ['Б','КБ','МБ','ГБ','ТБ']; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return (i ? b.toFixed(b < 10 ? 1 : 0) : Math.round(b)) + ' ' + u[i]; };
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
paintIcons();

// ================================================================ разделы «Ещё»
let panel = null, pollT = 0;
function openPanel(name){
  panel = name;
  $('#menu').style.display = 'none';
  $$('.panel').forEach(p => p.classList.toggle('show', p.id === 'p-' + name));
  $('#tab-more').scrollTop = 0;
  clearInterval(pollT);
  const P = PANELS[name]; if (P && P.open) P.open();
  if (P && P.poll) pollT = setInterval(P.poll, P.every || 2000);
}
function closePanel(){
  if (!panel) return false;
  const P = PANELS[panel]; if (P && P.close) P.close();
  panel = null; clearInterval(pollT);
  $$('.panel').forEach(p => p.classList.remove('show'));
  $('#menu').style.display = '';
  return true;
}
$$('[data-panel]').forEach(b => b.onclick = () => { vib(8); openPanel(b.dataset.panel); });
$$('.pback').forEach(b => b.onclick = () => { vib(8); closePanel(); });
window.onTab = t => { if (t !== 'more') { clearInterval(pollT); } else if (panel) openPanel(panel); if (t === 'gp') send({t:'gp_info'}); };
window.onConnected = () => { if (panel && $('#tab-more').classList.contains('active')) openPanel(panel); send({t:'gp_info'}); };

// лист снизу
function sheet(html){ $('#sheet').innerHTML = html; paintIcons($('#sheet')); $('#sheetBg').classList.add('show'); }
function closeSheet(){ $('#sheetBg').classList.remove('show'); document.activeElement && document.activeElement.blur(); }
$('#sheetBg').addEventListener('click', e => { if (e.target.id === 'sheetBg') closeSheet(); });

window.extraBack = () => {
  if ($('#sheetBg').classList.contains('show')) { closeSheet(); return true; }
  if ($('#gpv').classList.contains('show')) { closeGamepad(); return true; }
  if (panel && $('#tab-more').classList.contains('active')) { closePanel(); return true; }
  return false;
};

const PANELS = {};

// ================================================================ мои кнопки
let ubtns = [], editMode = false;
const TYPES = {combo:'Сочетание клавиш', run:'Программа / файл', url:'Сайт / ссылка', text:'Напечатать текст', cmd:'Команда'};
const HINTS = {combo:'например: ctrl+shift+m или win+e', run:'например: notepad.exe или C:\\Games\\game.exe', url:'например: https://youtube.com или steam://open/main', text:'текст, который напечатается', cmd:'команда для cmd.exe'};
const COLORS = ['#5b8cff','#7c5cff','#ec4899','#ef4444','#f59e0b','#22c55e','#06b6d4','#1b2838','#5865f2','#555c6e'];
PANELS.buttons = { open(){ send({t:'btn_get'}); } };
on('btns', m => { ubtns = m.items || []; renderBtns(); });
function renderBtns(){
  const box = $('#ubtns');
  box.classList.toggle('edit', editMode);
  box.innerHTML = ubtns.map((b, i) => `<button class="ub" data-ub="${i}" style="--c:${esc(b.color)}"><b>${esc(b.name)}</b><small>${esc(TYPES[b.type] || '')}</small></button>`).join('')
    || '<div class="muted">Кнопок пока нет — нажми «Изменить» → «Добавить кнопку»</div>';
  $('#btnAdd').hidden = !editMode;
  $('#btnEdit').textContent = editMode ? 'Готово' : 'Изменить';
}
$('#ubtns').addEventListener('click', e => {
  const b = e.target.closest('[data-ub]'); if (!b) return;
  const i = +b.dataset.ub;
  if (editMode) return editBtn(i);
  vib(15); send({t:'btn_run', b:ubtns[i]}); toast(ubtns[i].name);
});
$('#btnEdit').onclick = () => { editMode = !editMode; renderBtns(); };
$('#btnAdd').onclick = () => editBtn(-1);
function editBtn(i){
  const b = i >= 0 ? {...ubtns[i]} : {name:'', type:'combo', value:'', color:COLORS[0]};
  sheet(`<h3>${i >= 0 ? 'Изменить кнопку' : 'Новая кнопка'}</h3>
    <label>Название</label><input type="text" id="eb-name" value="${esc(b.name)}" placeholder="Например: Discord">
    <label>Что делает</label>
    <div class="seg" id="eb-type" style="flex-wrap:wrap">${Object.entries(TYPES).map(([k, v]) => `<button data-v="${k}" class="${k === b.type ? 'on' : ''}">${v}</button>`).join('')}</div>
    <label id="eb-hint">${HINTS[b.type]}</label><input type="text" id="eb-val" value="${esc(b.value)}">
    <label>Цвет</label><div class="swatches" id="eb-col">${COLORS.map(c => `<i data-c="${c}" style="background:${c}" class="${c === b.color ? 'on' : ''}"></i>`).join('')}</div>
    <button class="key on big" id="eb-save" style="width:100%;margin-top:16px">Сохранить</button>
    ${i >= 0 ? '<button class="key red" id="eb-del" style="width:100%;margin-top:8px">Удалить</button>' : ''}`);
  $$('#eb-type button').forEach(x => x.onclick = () => { b.type = x.dataset.v; $$('#eb-type button').forEach(y => y.classList.toggle('on', y === x)); $('#eb-hint').textContent = HINTS[b.type]; });
  $$('#eb-col i').forEach(x => x.onclick = () => { b.color = x.dataset.c; $$('#eb-col i').forEach(y => y.classList.toggle('on', y === x)); });
  $('#eb-save').onclick = () => {
    b.name = $('#eb-name').value.trim() || 'Кнопка'; b.value = $('#eb-val').value.trim();
    if (!b.value) return toast('Заполни поле действия');
    if (i >= 0) ubtns[i] = b; else ubtns.push(b);
    send({t:'btn_set', items:ubtns}); closeSheet();
  };
  if (i >= 0) $('#eb-del').onclick = () => { ubtns.splice(i, 1); send({t:'btn_set', items:ubtns}); closeSheet(); };
}

// ================================================================ звук
let volDrag = false;
PANELS.sound = { open(){ send({t:'vol_list'}); }, poll(){ if (!volDrag) send({t:'vol_list'}); }, every: 4000 };
on('vol', m => {
  if (m.error) { $('#apps').innerHTML = `<div class="muted">${esc(m.error)}</div>`; return; }
  if (!volDrag) { $('#masterVol').value = m.master; $('#masterV').textContent = m.master + '%'; }
  const mm = $('#masterMute'); mm.classList.toggle('on', m.mute); setIcon(mm, m.mute ? 'mute' : 'volup');
  if (volDrag) return;
  $('#apps').innerHTML = m.apps.length ? m.apps.map(a => `
    <div class="app"><div class="an"><span>${esc(a.name.replace(/\.exe$/i, ''))}</span><small>${a.vol}%</small></div>
    <div class="volrow"><button class="vmute ${a.mute ? 'on' : ''}" data-amute="${esc(a.name)}" data-m="${a.mute ? 1 : 0}">${svg(a.mute ? 'mute' : 'volup')}</button>
    <input type="range" min="0" max="100" value="${a.vol}" data-app="${esc(a.name)}"><span></span></div></div>`).join('')
    : '<div class="muted">Сейчас ни одна программа не воспроизводит звук</div>';
});
const sendVol = debounce((app, vol) => send({t:'vol_set', app, vol}), 50);
$('#masterVol').addEventListener('input', e => { volDrag = true; $('#masterV').textContent = e.target.value + '%'; sendVol(null, +e.target.value); });
$('#masterVol').addEventListener('change', () => { volDrag = false; });
$('#masterMute').onclick = () => { const m = !$('#masterMute').classList.contains('on'); send({t:'vol_set', mute:m}); vib(10); setTimeout(() => send({t:'vol_list'}), 150); };
$('#apps').addEventListener('input', e => {
  const r = e.target.closest('[data-app]'); if (!r) return;
  volDrag = true; r.closest('.app').querySelector('small').textContent = r.value + '%'; sendVol(r.dataset.app, +r.value);
});
$('#apps').addEventListener('change', () => { volDrag = false; });
$('#apps').addEventListener('click', e => {
  const b = e.target.closest('[data-amute]'); if (!b) return;
  send({t:'vol_set', app:b.dataset.amute, mute:b.dataset.m !== '1'}); vib(10); setTimeout(() => send({t:'vol_list'}), 150);
});

// звук с ПК на телефон
let actx = null, aNext = 0, aGain = null;
function audioStart(){
  actx = new (window.AudioContext || window.webkitAudioContext)({sampleRate:48000, latencyHint:'interactive'});
  aGain = actx.createGain(); aGain.connect(actx.destination);
  aNext = 0; send({t:'audio', on:true});
  $('#audioInfo').textContent = 'Подключаюсь…';
}
function audioStop(){
  send({t:'audio', on:false});
  if (actx) { actx.close(); actx = null; }
  $('#audioOn').checked = false; $('#audioInfo').textContent = '';
}
window.onAudio = buf => {
  if (!actx) return;
  const pcm = new Int16Array(buf.slice(1)), n = pcm.length / 2;
  const ab = actx.createBuffer(2, n, 48000), L = ab.getChannelData(0), R = ab.getChannelData(1);
  for (let i = 0; i < n; i++) { L[i] = pcm[2 * i] / 32768; R[i] = pcm[2 * i + 1] / 32768; }
  const src = actx.createBufferSource(); src.buffer = ab; src.connect(aGain);
  const now = actx.currentTime;
  if (aNext < now + 0.02 || aNext > now + 0.35) aNext = now + 0.08;  // держим задержку маленькой
  src.start(aNext); aNext += ab.duration;
  $('#audioInfo').textContent = 'Задержка ≈ ' + Math.round((aNext - now) * 1000 + (actx.outputLatency || actx.baseLatency || 0) * 1000) + ' мс';
};
on('audio_err', m => { toast(m.s); audioStop(); $('#audioInfo').textContent = m.s; });
$('#audioOn').onchange = e => { vib(10); e.target.checked ? audioStart() : audioStop(); };

// ================================================================ файлы
let curPath = null;
PANELS.files = { open(){ send({t:'files_roots'}); if (curPath) send({t:'files_list', path:curPath}); } };
on('roots', m => {
  $('#roots').innerHTML = m.roots.map(r => `<button class="chip" data-path="${esc(r.path)}">${esc(r.name)}</button>`).join('');
  if (!curPath && m.roots[0]) send({t:'files_list', path:m.roots[0].path});
});
on('files', m => {
  if (m.error) { $('#flist').innerHTML = `<div class="muted">${esc(m.error)}</div>`; return; }
  curPath = m.path;
  $('#crumbs').textContent = m.path;
  const rows = [];
  if (m.parent) rows.push(`<div class="fi" data-dir="${esc(m.parent)}"><span class="fic">${svg('back')}</span><span class="fn"><b>Назад</b></span></div>`);
  for (const it of m.items) {
    const full = m.path.replace(/[\\/]$/, '') + (m.path.includes('\\') ? '\\' : '/') + it.name;
    if (it.dir) rows.push(`<div class="fi" data-dir="${esc(full)}"><span class="fic d">${svg('folder')}</span><span class="fn"><b>${esc(it.name)}</b></span></div>`);
    else rows.push(`<div class="fi"><span class="fic">${svg('file')}</span><span class="fn"><b>${esc(it.name)}</b><small>${fmtBytes(it.size)}</small></span>
      <button class="fa" data-open="${esc(full)}" title="Открыть на ПК">${svg('open')}</button>
      <button class="fa" data-dl="${esc(full)}" title="Скачать на телефон">${svg('download')}</button></div>`);
  }
  $('#flist').innerHTML = rows.join('') || '<div class="muted">Папка пуста</div>';
});
$('#roots').addEventListener('click', e => { const b = e.target.closest('[data-path]'); if (b) { vib(8); send({t:'files_list', path:b.dataset.path}); } });
$('#flist').addEventListener('click', e => {
  const d = e.target.closest('[data-dir]'); if (d) { vib(8); return send({t:'files_list', path:d.dataset.dir}); }
  const o = e.target.closest('[data-open]'); if (o) { vib(10); send({t:'file_open', path:o.dataset.open}); return toast('Открываю на ПК'); }
  const dl = e.target.closest('[data-dl]');
  if (dl) {
    vib(10);
    const url = `${location.origin}/download?pin=${encodeURIComponent(pin)}&path=${encodeURIComponent(dl.dataset.dl)}`;
    if (APP && Android.download) { Android.download(url, dl.dataset.dl.split(/[\\/]/).pop()); }
    else { const a = document.createElement('a'); a.href = url; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); }
    toast('Скачивание началось');
  }
});
$('#upBtn').onclick = () => $('#upInput').click();
$('#upInput').onchange = e => { [...e.target.files].forEach(uploadFile); e.target.value = ''; };
function uploadFile(f){
  const row = document.createElement('div'); row.className = 'up';
  row.innerHTML = `<div class="row"><span class="grow">${esc(f.name)}</span><small class="muted">${fmtBytes(f.size)}</small></div><div class="bar"><i></i></div>`;
  $('#uploads').prepend(row);
  const xhr = new XMLHttpRequest();
  xhr.open('POST', `/upload?pin=${encodeURIComponent(pin)}&name=${encodeURIComponent(f.name)}`);
  xhr.upload.onprogress = ev => { if (ev.lengthComputable) row.querySelector('i').style.width = (ev.loaded / ev.total * 100) + '%'; };
  xhr.onload = () => {
    if (xhr.status === 200) { row.querySelector('i').style.width = '100%'; row.querySelector('i').style.background = 'var(--green)'; vib(20); if (curPath && curPath.includes('PC Remote')) send({t:'files_list', path:curPath}); }
    else { row.querySelector('i').style.background = 'var(--red)'; toast('Ошибка загрузки ' + f.name); }
  };
  xhr.onerror = () => { row.querySelector('i').style.background = 'var(--red)'; toast('Ошибка загрузки ' + f.name); };
  xhr.send(f);
}

// ================================================================ система
PANELS.system = { open(){ send({t:'sys'}); }, poll(){ send({t:'sys'}); }, every: 1500 };
const fmtUp = s => { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return (d ? d + ' д ' : '') + h + ' ч ' + m + ' мин'; };
const color = p => p > 85 ? 'var(--red)' : p > 60 ? 'var(--yellow)' : 'var(--acc)';
const meter = p => `<div class="meter"><i style="width:${Math.min(100, p)}%;background:${color(p)}"></i></div>`;
on('sys', m => {
  if (m.error) { $('#stats').innerHTML = `<div class="muted">${esc(m.error)}</div>`; return; }
  const g = m.gpu;
  $('#stats').innerHTML = `
    <div class="st wide"><small>Процессор${m.freq ? ' · ' + (m.freq / 1000).toFixed(2) + ' ГГц' : ''}</small><b>${Math.round(m.cpu)}%</b>${meter(m.cpu)}
      <div class="cores">${(m.cores || []).map(c => `<i style="height:${Math.max(4, c)}%;background:${color(c)}"></i>`).join('')}</div></div>
    <div class="st"><small>Память</small><b>${Math.round(m.ram)}%</b>${meter(m.ram)}<div class="sub">${fmtBytes(m.ram_used)} из ${fmtBytes(m.ram_total)}</div></div>
    <div class="st"><small>Диск</small><b>${Math.round(m.disk)}%</b>${meter(m.disk)}<div class="sub">свободно ${fmtBytes(m.disk_total - m.disk_used)}</div></div>
    ${g ? `<div class="st wide"><small>${esc(g.name)}</small><b>${Math.round(g.util)}% · ${Math.round(g.temp)}°C</b>${meter(g.util)}<div class="sub">видеопамять ${Math.round(g.mem_used)} / ${Math.round(g.mem_total)} МБ</div></div>` : ''}
    <div class="st"><small>Сеть ↓</small><b style="font-size:19px">${fmtBytes(m.net_down)}/с</b><div class="sub">↑ ${fmtBytes(m.net_up)}/с</div></div>
    <div class="st"><small>Работает</small><b style="font-size:17px">${fmtUp(m.uptime)}</b>${m.battery ? `<div class="sub">батарея ${Math.round(m.battery.percent)}%${m.battery.plugged ? ' · заряжается' : ''}</div>` : ''}</div>`;
});

// ================================================================ процессы
let procItems = [];
PANELS.procs = { open(){ send({t:'procs'}); }, poll(){ send({t:'procs'}); }, every: 4000 };
on('procs', m => { if (m.error) { $('#plist').innerHTML = `<div class="muted">${esc(m.error)}</div>`; return; } procItems = m.items; renderProcs(); });
function renderProcs(){
  const q = $('#procQ').value.trim().toLowerCase();
  const items = procItems.filter(p => !q || p.name.toLowerCase().includes(q));
  $('#plist').innerHTML = items.map(p => `<div class="pr"><span class="pn"><b>${esc(p.name.replace(/\.exe$/i, ''))}</b><small>${fmtBytes(p.mem)}${p.count > 1 ? ' · ' + p.count + ' процесс.' : ''}</small></span>
    <button data-kill="${esc(p.name)}">${svg('x')}</button></div>`).join('') || '<div class="muted">Ничего не найдено</div>';
}
$('#procQ').oninput = renderProcs;
$('#plist').addEventListener('click', e => {
  const b = e.target.closest('[data-kill]'); if (!b) return;
  if (!confirm(`Закрыть «${b.dataset.kill}»? Несохранённые данные пропадут.`)) return;
  send({t:'kill', name:b.dataset.kill}); vib(30);
});
on('kill', m => { toast(m.error || `Закрыто процессов: ${m.killed}`); send({t:'procs'}); });

// ================================================================ питание: таймер и яркость
let timerAction = 'shutdown', timerLeft = 0, timerTick = 0;
PANELS.power = { open(){ send({t:'timer_get'}); send({t:'bright_get'}); } };
on('timer', m => {
  timerLeft = m.left;
  $('#timerBox').hidden = !m.left;
  $('#timerWhat').textContent = m.action === 'restart' ? 'до перезагрузки' : 'до выключения';
  clearInterval(timerTick);
  const draw = () => { const s = Math.max(0, timerLeft); $('#timerLeft').textContent = `${Math.floor(s / 3600) ? Math.floor(s / 3600) + ':' : ''}${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; };
  draw(); if (m.left) timerTick = setInterval(() => { timerLeft--; draw(); if (timerLeft <= 0) clearInterval(timerTick); }, 1000);
});
$$('#timerAct button').forEach(b => b.onclick = () => { timerAction = b.dataset.v; $$('#timerAct button').forEach(x => x.classList.toggle('on', x === b)); });
$$('[data-min]').forEach(b => b.onclick = () => { vib(15); send({t:'timer_set', min:+b.dataset.min, action:timerAction}); toast('Таймер запущен'); });
$('#timerGo').onclick = () => { const v = parseFloat($('#timerCustom').value); if (!(v > 0)) return toast('Введи минуты'); send({t:'timer_set', min:v, action:timerAction}); toast('Таймер запущен'); };
$('#timerCancel').onclick = () => { send({t:'timer_cancel'}); vib(15); toast('Таймер отменён'); };
on('bright', m => {
  const has = m.value !== null && m.value !== undefined && !m.error;
  $('#bright').disabled = !has; $('#brightInfo').textContent = m.error || '';
  if (has) { $('#bright').value = m.value; $('#brightV').textContent = m.value + '%'; }
});
const sendBright = debounce(v => send({t:'bright_set', v}), 120);
$('#bright').oninput = e => { $('#brightV').textContent = e.target.value + '%'; sendBright(+e.target.value); };

// ================================================================ уведомления с ПК
on('notify', m => {
  toast((m.title ? m.title + ': ' : '') + m.text); vib(60);
  if (APP && Android.notify) Android.notify(m.title || 'PC Remote', m.text);
});
on('error', m => toast('Ошибка: ' + m.s));

// ================================================================ аэромышь
let airOn = false, motionFn = null;
window.onGyro = (gx, gy, gz) => {   // рад, повернуто за интервал датчика
  const k = 900 * S.air;
  const dx = -gz * k, dy = -gx * k;
  if (Math.abs(dx) + Math.abs(dy) > 0.15) queueMove(dx, dy);
};
function setAir(onState){
  airOn = onState;
  $('#airBtn').classList.toggle('on', airOn);
  if (APP && Android.gyro) { Android.gyro(airOn); }
  else if (airOn) {
    if (!window.DeviceMotionEvent) { toast('Датчик движения недоступен'); return setAir(false); }
    let last = 0;
    motionFn = e => { const r = e.rotationRate; if (!r) return; const now = performance.now(), dt = last ? (now - last) / 1000 : 0; last = now; const d = Math.PI / 180 * dt; window.onGyro((r.beta || 0) * d, (r.gamma || 0) * d, (r.alpha || 0) * d); };
    addEventListener('devicemotion', motionFn);
    setTimeout(() => { if (airOn && !last) toast('Браузер не даёт доступ к гироскопу — открой пульт в приложении'); }, 1500);
  } else if (motionFn) { removeEventListener('devicemotion', motionFn); motionFn = null; }
  if (airOn) toast('Наклоняй телефон, чтобы двигать курсор');
}
$('#airBtn').onclick = () => { vib(15); setAir(!airOn); };
document.addEventListener('visibilitychange', () => { if (document.hidden && airOn) setAir(false); });

// ================================================================ голосовой ввод
let rec = null;
window.onVoice = text => {
  $$('#voiceBtn, #voiceBtn2').forEach(b => b.classList.remove('on'));
  if (!text) return;
  send({t:'type', s:text + ' '}); toast('«' + text + '»'); vib(20);
};
function voice(){
  vib(15);
  $$('#voiceBtn, #voiceBtn2').forEach(b => b.classList.add('on'));
  if (APP && Android.voice) return Android.voice();
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { toast('Голосовой ввод работает в приложении'); return window.onVoice(''); }
  rec = new SR(); rec.lang = 'ru-RU'; rec.interimResults = false;
  rec.onresult = e => window.onVoice(e.results[0][0].transcript);
  rec.onerror = rec.onend = () => $$('#voiceBtn, #voiceBtn2').forEach(b => b.classList.remove('on'));
  rec.start();
}
$('#voiceBtn').onclick = voice; $('#voiceBtn2').onclick = voice;

// ================================================================ геймпад
const BIT = {up:0x1, down:0x2, left:0x4, right:0x8, start:0x10, back:0x20, ls:0x40, rs:0x80, lb:0x100, rb:0x200, guide:0x400, a:0x1000, b:0x2000, x:0x4000, y:0x8000};
const GP = {lx:0, ly:0, rx:0, ry:0, lt:0, rt:0, b:0}, gpLast = {};
let gpRaf = 0, gpMode = 'keys';
on('gp_mode', m => {
  gpMode = m.mode;
  const x = m.mode === 'xbox';
  $('#gpModeText').textContent = x ? 'Компьютер видит телефон как геймпад Xbox' : 'Режим клавиатуры и мыши';
  $('#gpModeBox').innerHTML = x
    ? '<b style="color:var(--green)">● Xbox-геймпад</b><br>Работает во всех играх с поддержкой контроллера.'
    : '<b style="color:var(--yellow)">● Клавиатура и мышь</b><br>Подходит для большинства игр на ПК. Для настоящего Xbox-геймпада установи драйвер ниже.';
  $('#gpInstall').hidden = x;
  $('#gpBadge').textContent = x ? 'Xbox-геймпад' : 'клавиатура + мышь';
});
on('gp_install', m => { $('#gpInstall').disabled = false; $('#gpInstall').textContent = 'Установить драйвер Xbox-геймпада на ПК'; toast(m.error || m.msg); if (!m.error) setTimeout(() => send({t:'gp_info'}), 2000); });
$('#gpInstall').onclick = () => { if (!confirm('На ПК установится vgamepad и драйвер ViGEmBus. Если на компьютере появится окно установщика — нажми в нём «Установить». Продолжить?')) return; $('#gpInstall').disabled = true; $('#gpInstall').textContent = 'Устанавливаю…'; send({t:'gp_install'}); };

function gpLoop(){
  gpRaf = requestAnimationFrame(gpLoop);
  if (Object.keys(GP).some(k => GP[k] !== gpLast[k])) { send({t:'gp', ...GP}); Object.assign(gpLast, GP); }
}
function openGamepad(){
  $('#gpv').classList.add('show');
  if (APP) { Android.setFullscreen(true); Android.setOrientation('landscape'); }
  else { $('#gpv').requestFullscreen?.().then(() => screen.orientation?.lock?.('landscape')).catch(() => {}); }
  gpRaf = requestAnimationFrame(gpLoop);
}
function closeGamepad(){
  Object.assign(GP, {lx:0, ly:0, rx:0, ry:0, lt:0, rt:0, b:0}); send({t:'gp', ...GP});
  cancelAnimationFrame(gpRaf);
  $('#gpv').classList.remove('show');
  $$('#gpv .on').forEach(x => x.classList.remove('on'));
  if (APP) { Android.setFullscreen(S.fs); Android.setOrientation('auto'); }
  else if (document.fullscreenElement) document.exitFullscreen?.();
}
$('#gpOpen').onclick = () => { vib(15); openGamepad(); };
$('#gpExit').onclick = closeGamepad;

$$('#gpv [data-gb]').forEach(b => {
  const k = b.dataset.gb;
  const down = e => { e.preventDefault(); b.setPointerCapture?.(e.pointerId); b.classList.add('on'); vib(12);
    if (k === 'lt' || k === 'rt') GP[k] = 1; else GP.b |= BIT[k]; };
  const up = () => { b.classList.remove('on'); if (k === 'lt' || k === 'rt') GP[k] = 0; else GP.b &= ~BIT[k]; };
  b.addEventListener('pointerdown', down);
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up);
  b.addEventListener('contextmenu', e => e.preventDefault());
});
function stick(el, kx, ky, clickBit){
  const knob = el.querySelector('i');
  let id = null, cx = 0, cy = 0, R = 1, t0 = 0;
  el.addEventListener('pointerdown', e => {
    e.preventDefault(); id = e.pointerId; el.setPointerCapture(id); el.classList.add('on');
    const r = el.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2; R = r.width * 0.36; t0 = performance.now();
    move(e);
  });
  const move = e => {
    if (e.pointerId !== id) return;
    let dx = (e.clientX - cx) / R, dy = (e.clientY - cy) / R;
    const d = Math.hypot(dx, dy); if (d > 1) { dx /= d; dy /= d; }
    GP[kx] = Math.abs(dx) < 0.06 ? 0 : +dx.toFixed(3); GP[ky] = Math.abs(dy) < 0.06 ? 0 : +dy.toFixed(3);
    knob.style.transform = `translate(${dx * R}px,${dy * R}px)`;
  };
  el.addEventListener('pointermove', move);
  const up = e => {
    if (e.pointerId !== id) return;
    // короткое касание без движения — нажатие стика (L3/R3)
    if (performance.now() - t0 < 180 && Math.abs(GP[kx]) < 0.2 && Math.abs(GP[ky]) < 0.2) { GP.b |= clickBit; setTimeout(() => { GP.b &= ~clickBit; }, 90); }
    id = null; GP[kx] = 0; GP[ky] = 0; knob.style.transform = ''; el.classList.remove('on');
  };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
}
stick($('#stickL'), 'lx', 'ly', BIT.ls);
stick($('#stickR'), 'rx', 'ry', BIT.rs);

// ================================================================ доступ из интернета
PANELS.settings = { open(){ send({t:'remote_get'}); } };
on('remote', m => {
  $('#remoteOn').checked = !!m.enabled;
  $('#remoteInfo').innerHTML = m.enabled
    ? `Статус: <b style="color:${m.url ? 'var(--green)' : 'var(--yellow)'}">${esc(m.status)}</b>${m.url ? '<br><small>' + esc(m.url) + '</small>' : ''}`
    : '';
});
on('hello', m => { if (m.remote) H.remote.forEach(f => f(m.remote)); });
$('#remoteOn').onchange = e => {
  vib(15);
  if (e.target.checked && !confirm('Включить доступ из интернета? ПК будет доступен через туннель Cloudflare (по секретному ключу).')) { e.target.checked = false; return; }
  send({t:'remote_set', on:e.target.checked});
};
