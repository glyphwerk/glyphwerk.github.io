const cfg = JSON.parse(document.getElementById('config').textContent), T = cfg.text;
const $ = id => document.getElementById(id), fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => o[k]);
const worker = new Worker(cfg.root + 'patcher/worker.js');
let games = [], game, lang, version, rom = null, match = null, saved = null, job = 0;

const ask = (m, transfer = []) => new Promise(ok => {
  const id = ++job, on = e => { if (e.data.id === id) { worker.removeEventListener('message', on); ok(e.data); } };
  worker.addEventListener('message', on);
  worker.postMessage({ ...m, id }, transfer);
});
const say = (text, kind = '') => { $('status').textContent = text; $('status').className = 'status ' + kind; };
const bases = () => version.patches.map(p => p[cfg.lang]).join(T.or);

// One count per chosen file: gw-rom, then gw-fail with the reason or gw-ok with the version.
const track = (what, more = '') => window.count(['gw', what, game.id, lang].join('-') + (more && '-' + more), true);
const fail = reason => { if (!rom.counted) { rom.counted = true; track('fail', reason); } };

function choices(box, name, items, pick) {
  box.replaceChildren(...items.map(([label, on, value, code]) => {
    const l = document.createElement('label'), i = document.createElement('input'), s = document.createElement('span');
    i.type = 'radio'; i.name = name; i.checked = on; i.onchange = () => pick(value);
    s.textContent = label; if (code) s.lang = code;
    l.append(i, s);
    return l;
  }));
}

function show() {
  const meta = cfg.games[game.id], versions = game.languages[lang];
  document.body.style.setProperty('--accent', meta.accent);
  document.body.style.setProperty('--stage', meta.deep);
  document.querySelectorAll('#games input').forEach(i => { i.checked = i.value === game.id; });
  choices($('langs'), 'lang', Object.keys(game.languages).map(l => [cfg.languages[l], l === lang, l, l]), l => { lang = l; version = game.languages[l][0]; show(); });
  choices($('versions'), 'version', versions.map(v => [v.version + ' (' + (meta.short + ' ' + v.of).trim() + (versions.length > 1 && v.current ? ', ' + T.newest : '') + ')', v === version, v]), v => { version = v; show(); });
  $('needs').textContent = T.needs + ' ' + bases();
  $('beta').hidden = meta.status !== 'beta';
  $('about').href = cfg.home + game.id + '/';
  $('notes').href = version.notes;
  $('own').hidden = game.id !== 'unbound';
  forget();
  check();
}

function forget() {
  if (saved) URL.revokeObjectURL(saved.url);
  saved = null; $('go').textContent = T.go;
}

function check() {
  match = null; $('go').disabled = true;
  if (!rom) return say('');
  if (rom.problem) { fail(rom.problem); return say(fill(T[rom.problem], { base: bases() }), 'bad'); }
  match = version.patches.find(p => p.source === rom.crc) || null;
  if (match) { $('go').disabled = false; return say(fill(T.fits, { base: match[cfg.lang] }), 'good'); }
  // The file may fit the other version of this game, or it is a finished translation, or it belongs to another game.
  const same = game.languages[lang].find(v => v.patches.some(p => p.source === rom.crc));
  if (same) { version = same; return show(); }
  let known = '', reason = '';
  for (const g of games) for (const v of Object.values(g.languages).flat()) for (const p of v.patches) {
    const name = cfg.games[g.id].name;
    if (p.target === rom.crc) { known = fill(T.already, { game: name, version: v.version }); reason = 'already'; }
    else if (p.source === rom.crc && !known) { known = fill(T.other, { game: name }); reason = 'other'; }
  }
  const c = rom.code, base = cfg.games[game.id].code;
  const why = base === 'BPR' && c.startsWith('BPG') ? 'leaf' : c === 'BPRE' && base === 'BPR' && rom.rev === 1 ? 'rev1' : c === base + 'E' ? 'changed' : c.startsWith(base) ? 'local' : 'nogba';
  fail(reason || why);
  say(known || fill(T[why], { base: bases() }), 'bad');
}

async function choose(file) {
  if (!file) return;
  forget(); match = null; $('name').textContent = file.name; $('go').disabled = true;
  say(T.checking);
  rom = await ask({ file });
  if (game) { track('rom'); check(); }
}

function save() {
  const a = document.createElement('a');
  a.href = saved.url; a.download = saved.name; document.body.append(a); a.click(); a.remove();
}

async function go() {
  if (saved) return save();
  const p = match, name = cfg.games[game.id].name.replace('é', 'e') + ' ' + lang.toUpperCase() + ' ' + version.version + '.gba';
  $('go').disabled = true; say(T.working);
  let patch;
  try {
    const r = await fetch(cfg.root + 'patcher/patches/' + p.file);
    if (!r.ok) throw Error(r.status);
    patch = await r.arrayBuffer();
  } catch { if (p === match) { $('go').disabled = false; say(T.net, 'bad'); track('fail', 'net'); } return; }
  if (p !== match) return;
  const res = await ask({ patch, target: p.target }, [patch]);
  if (p !== match) return;
  $('go').disabled = false;
  if (res.problem) { track('fail', 'broken'); return say(T.broken, 'bad'); }
  saved = { name, url: URL.createObjectURL(new Blob([res.rom], { type: 'application/octet-stream' })) };
  save(); track('ok', version.version);
  $('go').textContent = T.again;
  say(fill(T.done, { file: name }), 'good');
}

function select(id) {
  game = games.find(g => g.id === id) || games[0];
  lang = game.languages[cfg.lang] ? cfg.lang : Object.keys(game.languages)[0];
  version = game.languages[lang].find(v => v.current) || game.languages[lang][0];
  show();
}

document.querySelectorAll('#games input').forEach(i => { i.onchange = () => { history.replaceState(null, '', '#' + i.value); if (games.length) select(i.value); }; });
$('file').onchange = e => choose(e.target.files[0]);
$('go').onclick = go;
const drop = $('drop');
['dragover', 'dragenter'].forEach(n => drop.addEventListener(n, e => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach(n => drop.addEventListener(n, e => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', e => choose(e.dataTransfer.files[0]));
addEventListener('hashchange', () => { if (games.length) select(location.hash.slice(1)); });

say(T.loading);
fetch(cfg.root + 'patcher/patches.json', { cache: 'no-cache' }).then(r => r.json())
  .then(d => { games = d; select(location.hash.slice(1)); })
  .catch(() => say(T.failed, 'bad'));
