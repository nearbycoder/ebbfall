// The page is a map and you are driving on it. Everything here is decoration: without it the page is still a readable page.
const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, TAU = Math.PI * 2, rnd = (a, b) => a + Math.random() * (b - a);
const HZ = 0.7002;                       // how much height shows on screen, same as the game's camera
let u = 64, vw = innerWidth, vh = innerHeight, dpr = 1;

// ---- ground strips, loaded a little before you reach them
const ground = $('#ground');
for (let i = 0; i < 28; i++) { const im = new Image(); im.loading = i < 4 ? 'eager' : 'lazy'; im.decoding = 'async'; im.alt = ''; im.style.top = `calc(${i * 8} * var(--u))`; im.src = `img/ground_${String(i).padStart(2, '0')}.webp`; ground.append(im); }

const cv = $('#field'), X = cv.getContext('2d');
function size() { u = parseFloat(getComputedStyle(ground.firstChild).width) / 40; vw = document.documentElement.clientWidth; vh = innerHeight; dpr = Math.min(2, devicePixelRatio || 1); cv.width = vw * dpr; cv.height = vh * dpr; cv.style.width = vw + 'px'; cv.style.height = vh + 'px'; measure(); settle(); }
addEventListener('resize', size);

// ---- pictures
const cache = new Map();
function pic(n) { let i = cache.get(n); if (!i) { i = new Image(); i.decoding = 'async'; i.src = `img/${n}.webp`; cache.set(n, i); } return i; }
const ok = i => i.complete && i.naturalWidth > 0;
const [UNITS, PROPS] = await Promise.all(['units.json', 'props.json'].map(f => fetch(f).then(r => r.json())));

// map units to screen pixels
const px = x => vw / 2 + (x - 20) * u, py = s => s * u - scrollY, seen = (s, r) => { const y = py(s); return y > -r * u && y < vh + r * u; };

/** One heading frame from an 8 x 4 sheet, turned the last few degrees so movement looks continuous. h in radians, anticlockwise, 0 = east. */
function frame(name, part, x, s, h, z = 0, alpha = 1, k = 1) {
  const im = pic(`${name}_${part}`); if (!ok(im)) return; const d = UNITS[name], c = d[part] || d.hull, cols = 8, cell = im.naturalWidth / cols, f = ((Math.round(h / TAU * 32) % 32) + 32) % 32, rest = h - f / 32 * TAU, w = c.cell * u * k;
  X.save(); X.globalAlpha = alpha; X.translate(px(x), py(s) - z * HZ * u - c.lift * u * k); X.rotate(-Math.atan2(Math.sin(rest), Math.cos(rest))); X.drawImage(im, f % cols * cell, (f / cols | 0) * cell, cell, cell, -w / 2, -w / 2, w, w); X.restore();
}
function mount(name, x, s, h) { const m = UNITS[name].mount, c = Math.cos(h), n = Math.sin(h); return [x + m[0] * c - m[1] * n, s - (m[0] * n + m[1] * c), m[2]]; }
function machine(o) {
  const n = o.n; if (n == 'petrel') { const b = Math.sin(T * 1.7) * .12; frame(n, 'shadow', o.x + 1.5, o.s + 1.4, o.h, 0, .55); frame(n, 'hull', o.x, o.s, o.h, 2.3 + b); const r = pic('petrel_rotor'); if (ok(r)) { const R = UNITS.petrel.rotor, c = r.naturalWidth / 8, w = R.cell * u, f = (T * 24 | 0) % 8; X.drawImage(r, f * c, 0, c, r.naturalHeight, px(o.x) - w / 2, py(o.s) - (2.3 + b + R.mount[2]) * HZ * u - w / 2, w, w * r.naturalHeight / c); } return; }
  frame(n, 'shadow', o.x, o.s, o.h, 0, .72); frame(n, 'hull', o.x, o.s, o.h, o.hop || 0); const [mx, ms, mz] = mount(n, o.x, o.s, o.h), kick = o.kick || 0; frame(n, 'turret', mx - Math.cos(o.t) * kick, ms + Math.sin(o.t) * kick, o.t, mz + (o.hop || 0));
}
const turn = (a, b, m) => { const d = Math.atan2(Math.sin(b - a), Math.cos(b - a)); return a + clamp(d, -m, m); };

// ---- the road, the same line the map was built from
const ROAD = [[21, -8], [20, 4], [18, 14], [22, 26], [17, 36], [22, 45], [17, 54], [22.5, 63], [17.5, 72], [22, 81], [20, 90], [20, 104], [25, 113], [27.5, 122], [25, 133], [31, 141], [34.5, 149], [34.5, 160], [29, 167.5], [21, 172], [20, 182], [20, 192], [20, 232]];
function roadX(s) { let i = 0; while (i < ROAD.length - 2 && ROAD[i + 1][1] < s) i++; const p = ROAD[Math.max(0, i - 1)], a = ROAD[i], b = ROAD[i + 1], q = ROAD[Math.min(ROAD.length - 1, i + 2)], t = clamp((s - a[1]) / (b[1] - a[1]), 0, 1), m0 = (b[0] - p[0]) / (b[1] - p[1]) * (b[1] - a[1]), m1 = (q[0] - a[0]) / (q[1] - a[1]) * (b[1] - a[1]), t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * a[0] + (t3 - 2 * t2 + t) * m0 * .6 + (3 * t2 - 2 * t3) * b[0] + (t3 - t2) * m1 * .6; }

// ---- machines
const GUN = { kestrel: { cd: .13, v: 60, r: .7, dmg: 1, snd: 0, fl: 1.1 }, bulwark: { cd: .62, v: 44, r: 1.7, dmg: 5, fl: 3, kick: .34 }, lamprey: { cd: .3, v: 50, r: .9, dmg: 2, fl: 1.3 }, sandpiper: { cd: .24, v: 40, r: 1.1, dmg: 2, fl: 1.4 }, anvil: { cd: .95, v: 22, r: 2.6, dmg: 9, fl: 2.4, lob: 5 }, petrel: { cd: .14, v: 60, r: .8, dmg: 1, fl: 1.1 } };
const SPEED = { kestrel: 15, bulwark: 10, lamprey: 10, sandpiper: 13, anvil: 9.5, petrel: 16 };
const me = { n: 'bulwark', x: roadX(15.5), s: 15.5, h: -1.3, t: -1.3, v: 0, cd: 0, kick: 0, hop: 0 };
const parked = $$('.rig').map((el, i) => { const n = el.dataset.rig, left = el.classList.contains('left'), s = parseFloat(el.style.getPropertyValue('--s')) + 2.1; const o = { n, el, x: left ? 16.2 : 23.8, s: s, home: [0, 0], h: left ? -.5 : -2.6, t: left ? -.5 : -2.6, spin: 0, gone: false, left }; o.x = roadX(s) + (left ? -3.9 : n == 'anvil' ? 3 : 3.9); if (n == 'bulwark') o.gone = true; o.home = [o.x, o.s]; return o; });
const foes = [{ n: 'tollgun', x: 13.4, s: 89.4, h: .7, t: 1, hp: 9 }, { n: 'bailiff', x: 10, s: 104, h: .2, t: 0, hp: 5, loop: [[10, 104], [15, 109], [12, 113], [8, 108]] }, { n: 'bailiff', x: 27, s: 108.5, h: 2.6, t: 2, hp: 5, loop: [[27, 108.5], [31, 110], [33, 114], [28, 113]] }, { n: 'assessor', x: 15, s: 101, h: 1.2, t: 1.2, hp: 13 }];
for (const f of foes) { f.max = f.hp; f.cd = rnd(1, 4); f.leg = 0; }
const marrow = { n: 'old_marrow', x: 12.4, s: 123, hp: 70, hit: 0, dead: false };
const things = [['crates', 14, 24], ['tyre_stack', 25.4, 30.5], ['crates2', 12.2, 39], ['barrel', 25.2, 51], ['barrel', 26.4, 51.8], ['crates', 12.8, 61.5], ['tyre_stack', 26.8, 69], ['barrel', 13, 72.4], ['crates2', 26.6, 79.4], ['barrel', 26, 88.6], ['barrel', 27.2, 89.2], ['auth_crate', 12.4, 96.2], ['auth_crate2', 14.2, 97.2], ['auth_barrier', 20, 92.2], ['barrel', 23.4, 95.6], ['auth_crate', 25, 107.4], ['barrel', 30.6, 127], ['barrel', 31.5, 127.8], ['tyre_stack', 29, 138.6], ['crates', 5.2, 171.6], ['barrel', 10, 187], ['crates2', 28.8, 188.4]].map(([n, x, s]) => ({ n, x, s, hp: n == 'barrel' ? 1 : n == 'auth_barrier' ? 4 : 3, dead: false, boom: n == 'barrel' }));
const marks = [], tracks = [], shells = [], bits = [], fx = []; let lastTrack = [0, 0], shake = 0, T = 0;

// ---- effects
const ANIM = { fireball: [6, 36, 30], smoke_a: [8, 16, 10], dust: [4, 16, 16], splash: [4, 16, 18] };
const spawn = (n, x, s, size, o = {}) => fx.length < 90 && fx.push({ n, x, s, size, t: -(o.delay || 0), z: 0, vz: 0, a: 1, rot: 0, ...o });
function boom(x, s, r) {
  const wet = s > shore(x); if (wet) { spawn('splash', x, s, r * 2.6); spawn('splash', x + .4, s + .2, r * 1.6, { delay: .08 }); return; }
  spawn('fireball', x, s, r * 2.9, { rot: rnd(-.3, .3) }); spawn('dust', x, s, r * 3.2, { a: .75 }); if (r > 1.2) { spawn('smoke_a', x, s, r * 2.6, { delay: .25, z: .6, vz: 1.1, a: .7 }); spawn('smoke_a', x - .3, s, r * 2.2, { delay: .5, z: .9, vz: 1.4, a: .5 }); }
  if (marks.length > 90) marks.shift(); marks.push({ n: r > 1 ? 'fx_crater' : 'fx_scorch', x, s, r: r * rnd(.85, 1.1), a: rnd(0, TAU) }); if (!calm) shake = Math.max(shake, Math.min(.16, r * .06));
}
const scatter = (x, s, n, kind, v = 6) => { for (let i = 0; i < n && bits.length < 160; i++) { const a = rnd(0, TAU), k = rnd(.3, 1) * v; bits.push({ kind, f: i % 8, x, s, z: .3, vx: Math.cos(a) * k, vs: Math.sin(a) * k, vz: rnd(3, 8), r: rnd(0, TAU), vr: rnd(-9, 9), size: rnd(.22, .5), t: rnd(3, 7) }); } };

// ---- a word from the Authority
const paper = $('#dispatch'), words = $('span', paper); let owed = 0, typing = 0, hush = 0; const said = new Set();
function dispatch(key, text, fine = 0) { if (key && said.has(key)) return; if (key) said.add(key); owed += fine; const full = text + (owed ? ` You owe ${owed.toLocaleString('en')}.` : ''); clearInterval(typing); clearTimeout(hush); let i = 0; paper.classList.add('on'); words.textContent = calm ? full : ''; if (!calm) typing = setInterval(() => { words.textContent = full.slice(0, i += 2); if (i >= full.length) clearInterval(typing); }, 26); hush = setTimeout(() => paper.classList.remove('on'), 3400 + full.length * 46); }
const SAY = { barrel: ['That barrel was registered.', 15], crates: ['Those crates had feelings. We checked.', 10], crates2: ['Destruction of packaging is a two-form offence.', 10], tyre_stack: ['Littering, with tyres.', 5], auth_crate: ['That was stationery. You monster.', 60], auth_crate2: ['Our biscuits were in that one.', 85], auth_barrier: ['You have passed a toll. You have not paid a toll. We have noticed the difference.', 120], bailiff: ['One Bailiff, returned to sender.', 250], assessor: ['The Assessor has completed its assessment. You scored highly.', 600], tollgun: ['The toll gun is closed for lunch.', 400] };

function hurt(o, d) {
  o.hp -= d; o.flash = .09; if (o.hp > 0 || o.dead) return; o.dead = true; const big = UNITS[o.n], w = SAY[o.n]; boom(o.x, o.s, o.boom ? 2 : big ? 2.1 : 1.1);
  scatter(o.x, o.s, big ? 16 : 7, o.n.startsWith('auth') || big ? 'fx_shard' : 'fx_scrap', big ? 8 : 5); if (big) spawn('smoke_a', o.x, o.s, 3, { delay: .4, z: 1, vz: 1.5, a: .8 });
  if (o.boom) for (const t of things) if (!t.dead && t !== o && Math.hypot(t.x - o.x, t.s - o.s) < 2.8) setTimeout(() => hurt(t, 5), rnd(90, 220)); if (w) dispatch(o.n, w[0], w[1]);
}
function impact(x, s, g) {
  boom(x, s, g.r); if (g.safe) return; for (const t of things) if (!t.dead && Math.hypot(t.x - x, t.s - s) < g.r + .55) hurt(t, g.dmg); for (const f of foes) if (!f.dead && Math.hypot(f.x - x, f.s - s) < g.r + 1) hurt(f, g.dmg);
  if (!marrow.dead && Math.abs(x - marrow.x) < 6.5 && Math.abs(s - marrow.s + 1.5) < 4.6) { marrow.hp -= g.dmg; marrow.hit = .12; scatter(x, s, 4, 'fx_scrap'); if (marrow.hp <= 0) { marrow.dead = true; for (let i = 0; i < 16; i++) setTimeout(() => boom(marrow.x + rnd(-6, 6), marrow.s - rnd(0, 4), rnd(1.4, 3)), i * 170); dispatch('mdead', 'You switched it off. Nobody told us it had a switch.', 48000); } else dispatch('marrow', 'Old Marrow did not feel that. Please continue if it helps.', 5); }
}
function muzzle(o, z = 0) { const m = (UNITS[o.n].muzzles || [])[o.side = ((o.side || 0) + 1) % UNITS[o.n].muzzles.length] || [1, 0, 0], [x, s, h] = o.n == 'petrel' ? [o.x, o.s, 2.6] : mount(o.n, o.x, o.s, o.h), c = Math.cos(o.t), n = Math.sin(o.t); return [x + m[0] * c - m[1] * n, s - (m[0] * n + m[1] * c), h + m[2] + z]; }
function fire(o, tx, ts, g) { const [x, s, z] = muzzle(o), d = Math.hypot(tx - x, ts - s); fx.push({ n: 'muzzle', x, s, z, size: g.fl, rot: -o.t, t: 0, f: Math.random() * 3 | 0, life: .065 }); if (g.fl > 1.8) spawn('smoke_a', x + Math.cos(o.t) * .6, s - Math.sin(o.t) * .6, 1.1, { z, a: .35 }); o.kick = g.kick || .06; shells.push({ x, s, z, tx, ts, x0: x, s0: s, z0: z, t: 0, T: Math.max(.05, d / g.v), g }); }

// ---- pointer
const mouse = { x: 24, s: 22, on: false, down: false, cx: 0, cy: 0 };
const place = e => { mouse.cx = e.clientX; mouse.cy = e.clientY; mouse.on = e.pointerType != 'touch' || e.type == 'pointerdown'; };
addEventListener('pointermove', place, { passive: true });
addEventListener('pointerdown', e => { if (e.button) return; place(e); if (e.target == film) { if (calm) return; dispatch('film', 'Please do not shoot the film. The man in the third row is trying to watch it.', 35); } if (e.target.closest('a,button')) { if (e.pointerType == 'mouse') dispatch('link', 'Please do not shoot the links.'); return; } const r = $$('.rig').find(q => q.contains(e.target)); const wx = (e.clientX - vw / 2) / u + 20, ws = (e.clientY + scrollY) / u, p = parked.find(o => !o.gone && Math.hypot(o.x - wx, o.s - ws) < 2.2); if (p) { take(p); return; } if (r && e.pointerType == 'touch') { const q = parked.find(o => o.el == r && !o.gone); if (q) { take(q); return; } } mouse.down = e.pointerType != 'touch'; shoot(wx, ws); });
addEventListener('pointerup', () => mouse.down = false); addEventListener('blur', () => mouse.down = false);
let first = true;
function shoot(x, s) { if (s < 15 || me.cd > 0) return; const g = GUN[me.n]; if (Math.abs(Math.atan2(Math.sin(aim() - me.t), Math.cos(aim() - me.t))) > .5) me.t = turn(me.t, aim(), 2); me.cd = g.cd; fire(me, x, s, g); if (first) { first = false; dispatch('first', 'Discharging a weapon on a web page: 40 credits. Thank you for your cooperation.', 40); } }
/** Swap rigs the way the game does: yours stays where it stops, theirs becomes you. */
function take(p) { for (const o of parked) if (o.n == me.n) { o.gone = false; o.x = me.x; o.s = me.s; o.h = me.h; o.back = 1; } Object.assign(me, { n: p.n, x: p.x, s: p.s, h: p.h, t: p.t, v: 0, cd: .25 }); p.gone = true; spawn('dust', p.x, p.s, 4, { a: .7 }); }
const aim = () => { const [x, s] = me.n == 'petrel' ? [me.x, me.s - 1.6] : mount(me.n, me.x, me.s, me.h); return Math.atan2(-(mouse.s - s), mouse.x - x); };

// ---- shoreline: the same curve as the map, breathing
let tide = 0; const shore = x => 196.4 + (Math.sin((x + 16) * .17) * 2.2 + Math.sin((x + 16) * .43 + 1) * .9) * -1 * -1 - tide;

// never stop on top of words: where a block of text crosses the road, wait above or below it
let blocks = []; const measure = () => blocks = $$(vw <= 820 ? '.mark' : '.mark.wide').map(e => { const r = e.getBoundingClientRect(); return [(r.top + scrollY) / u - 2.4, (r.bottom + scrollY) / u + 2.4]; }); const settle = () => { if (vw > 820) return; for (const o of parked) if (!o.back) { const r = o.el.getBoundingClientRect(); o.s = (r.bottom + scrollY) / u + (o.n == 'petrel' ? 4.2 : 2); o.x = roadX(o.s) > 20 ? 17.7 : 22.3; } };
const park = g => { for (const [a, b] of blocks) if (g > a && g < b) return g < (a + b) / 2 ? a : b; return g; };
function drive(dt) {
  const goal = park(clamp((scrollY + vh * .60) / u, 15.5, 193.5 - tide * .6)), far = goal - me.s; if (Math.abs(far) > 26) { me.s = goal - Math.sign(far) * 13; me.x = roadX(me.s); me.v = SPEED[me.n]; me.h = -Math.sign(far) * Math.PI / 2; }
  const gate = things.find(t => t.n == 'auth_barrier'); let end = goal; if (!gate.dead && me.n != 'petrel' && me.s < 89 && goal > 88) { end = 88; if (goal > 93 && me.cd <= 0 && me.s > 84) { me.t = turn(me.t, Math.atan2(me.s - gate.s, gate.x - me.x), .5); me.cd = GUN[me.n].cd; fire(me, gate.x, gate.s, GUN[me.n]); } }
  const d = end - me.s, dir = Math.sign(d), want = Math.abs(d) < .35 ? 0 : Math.min(SPEED[me.n] * (1 + Math.max(0, Math.abs(d) - 7) * .16), Math.abs(d) * 2.4 + 1); let h = me.h;
  if (want) { const look = me.s + dir * Math.min(3.2, Math.abs(d) + .8); h = Math.atan2(-(look - me.s), roadX(look) - me.x); me.h = turn(me.h, h, dt * (me.n == 'kestrel' ? 5.2 : 3.6)); } const off = Math.cos(h - me.h), v = want * Math.max(0, off); me.v = lerp(me.v, v, 1 - Math.exp(-dt * 5)); if (me.v < .02) me.v = 0;
  me.x += Math.cos(me.h) * me.v * dt; me.s -= Math.sin(me.h) * me.v * dt;
  if (me.v > .5 && me.n != 'petrel' && me.n != 'sandpiper' && !blocks.some(([a, b]) => me.s > a + 1.6 && me.s < b - 1.6) && Math.hypot(me.x - lastTrack[0], me.s - lastTrack[1]) > .19) { lastTrack = [me.x, me.s]; if (tracks.length > 900) tracks.shift(); tracks.push([me.x, me.s, me.h, me.n == 'kestrel' || me.n == 'anvil' ? .36 : .5]); }
  if (me.v > 5 && Math.random() < dt * me.v * 1.1) { const wet = me.s > shore(me.x); spawn(wet ? 'splash' : 'dust', me.x - Math.cos(me.h) * 1.5 + rnd(-.5, .5), me.s + Math.sin(me.h) * 1.5, rnd(1.2, 2.1), { a: wet ? .5 : .42 }); }
  if (me.v > 2) me.hop = Math.abs(Math.sin(me.s * 3.1)) * .02 * me.v / 10; mouse.x = (mouse.cx - vw / 2) / u + 20; mouse.s = (mouse.cy + scrollY) / u;
  const idle = !mouse.on || mouse.s < 14, t = idle ? nearest() : aim(); me.t = turn(me.t, t, dt * 5); me.cd -= dt; me.kick *= Math.exp(-dt * 9); if (mouse.down && me.cd <= 0) shoot(mouse.x, mouse.s);
}
function nearest() { let b = null, bd = 13; for (const o of [...foes, ...things]) if (!o.dead) { const d = Math.hypot(o.x - me.x, o.s - me.s); if (d < bd) { bd = d; b = o; } } return b ? Math.atan2(me.s - b.s, b.x - me.x) : me.h; }

function live(dt) {
  for (const o of parked) if (!o.gone && seen(o.s, 4)) { const over = Math.hypot(o.x - mouse.x, o.s - mouse.s) < 2.2 && mouse.on; o.spin = lerp(o.spin, over ? 4.2 : 0, 1 - Math.exp(-dt * 4)); o.h += o.spin * dt * (o.left ? -1 : 1); if (o.spin > 2 && Math.random() < dt * 9) spawn('dust', o.x - Math.cos(o.h), o.s + Math.sin(o.h), 1.5, { a: .4 }); o.t = turn(o.t, mouse.on ? Math.atan2(o.s - mouse.s, mouse.x - o.x) : o.h, dt * 2.6); o.kick = 0; }
  for (const f of foes) if (!f.dead && seen(f.s, 6)) {
    f.t = turn(f.t, Math.atan2(f.s - me.s, me.x - f.x), dt * 1.7); f.kick = (f.kick || 0) * Math.exp(-dt * 9); f.flash = (f.flash || 0) - dt;
    if (f.loop) { const p = f.loop[f.leg], a = Math.atan2(f.s - p[1], p[0] - f.x); f.h = turn(f.h, a, dt * 2); const c = Math.max(.15, Math.cos(a - f.h)) * 3.2; f.x += Math.cos(f.h) * c * dt; f.s -= Math.sin(f.h) * c * dt; if (Math.hypot(p[0] - f.x, p[1] - f.s) < 1) f.leg = (f.leg + 1) % f.loop.length; }
    f.cd -= dt; if (f.cd < 0 && !calm && Math.hypot(me.x - f.x, me.s - f.s) < 13 && f.n != 'x') { f.cd = rnd(1.8, 3.6); fire(f, me.x + rnd(-2.4, 2.4), me.s + rnd(-2.2, 2.2), { v: 17, r: .8, fl: f.n == 'bailiff' ? 1 : 2, kick: .2, safe: true }); }
  }
  for (let i = shells.length; i--;) { const b = shells[i]; b.t += dt / b.T; if (b.t >= 1) { shells.splice(i, 1); impact(b.tx, b.ts, b.g); } else { b.x = lerp(b.x0, b.tx, b.t); b.s = lerp(b.s0, b.ts, b.t); b.z = b.z0 * (1 - b.t) + (b.g.lob || .4) * 4 * b.t * (1 - b.t); } }
  for (let i = bits.length; i--;) { const b = bits[i]; b.t -= dt; if (b.t < 0) { bits.splice(i, 1); continue; } if (b.z > 0 || b.vz > 0) { b.vz -= 22 * dt; b.z += b.vz * dt; b.x += b.vx * dt; b.s += b.vs * dt; b.r += b.vr * dt; if (b.z <= 0) { b.z = 0; if (b.vz < -3) { b.vz *= -.35; b.vx *= .5; b.vs *= .5; b.vr *= .5; } else b.vz = 0; } } }
  for (let i = fx.length; i--;) { const f = fx[i]; f.t += dt; f.z += f.vz * dt || 0; const a = ANIM[f.n]; if (f.t > (f.life || (a ? a[1] / a[2] : .1))) fx.splice(i, 1); }
  tide = lerp(tide, calm ? 0 : Math.sin(T * .55) * .55 + (scrollY + vh > 222 * u ? 1.6 : 0), 1 - Math.exp(-dt * .8)); shake *= Math.exp(-dt * 8); marrow.hit -= dt;
}

const sprite = (im, x, s, w, h, rot = 0, z = 0, a = 1) => { if (!ok(im)) return; X.save(); X.globalAlpha = a; X.translate(px(x), py(s) - z * HZ * u); if (rot) X.rotate(rot); X.drawImage(im, -w / 2, -h / 2, w, h); X.restore(); };
function drawFx(f) { const z = py(f.s) - f.z * HZ * u, w = f.size * u; if (f.n == 'muzzle') { const im = pic('fx_muzzle'); if (!ok(im)) return; const h = im.naturalHeight / 3; X.save(); X.translate(px(f.x), z); X.rotate(f.rot); X.globalCompositeOperation = 'lighter'; X.drawImage(im, 0, f.f * h, im.naturalWidth, h, 0, -w * .25, w, w * .5); X.restore(); return; } if (f.t < 0) return; const im = pic('fx_' + f.n); if (!ok(im)) return; const [c, n, r] = ANIM[f.n], k = im.naturalWidth / c, i = Math.min(n - 1, f.t * r | 0); X.save(); X.globalAlpha = f.a * (f.n == 'smoke_a' ? clamp(1.3 - f.t * r / n * 1.3, 0, 1) : 1); X.translate(px(f.x), z - w * .18); if (f.rot) X.rotate(f.rot); X.drawImage(im, i % c * k, (i / c | 0) * k, k, k, -w / 2, -w / 2, w, w); X.restore(); }

function draw() {
  X.setTransform(dpr, 0, 0, dpr, 0, 0); X.clearRect(0, 0, vw, vh); const top = scrollY / u - 8, bot = (scrollY + vh) / u + 8; if (shake > .003) X.translate(rnd(-1, 1) * shake * u, rnd(-1, 1) * shake * u);
  ground.style.transform = shake > .003 ? `translate(${rnd(-1, 1) * shake * u * .7}px,${rnd(-1, 1) * shake * u * .7}px)` : ''; X.save(); const hero = Math.max(0, py(11)); X.beginPath(); X.rect(-99, hero, vw + 198, vh + 99); X.clip();
  X.fillStyle = 'rgba(48,34,22,.17)'; for (const [x, s, h, w] of tracks) if (s > top && s < bot) { X.save(); X.translate(px(x), py(s)); X.rotate(-h); for (const k of [-1, 1]) { X.fillRect(-.105 * u, (k * .74 - w * .5) * u, .21 * u, w * u); X.fillRect(-.05 * u, (k * .74 - w * .5) * u, .085 * u, w * u); } X.restore(); }
  for (const m of marks) if (m.s > top && m.s < bot) sprite(pic(m.n), m.x, m.s, m.r * 2.1 * u, m.r * 2.1 * u, m.a, 0, .85);
  if (bot > 200) { const p = PROPS.ferry_constancy_float, x = 58 - ((T * .55 + 14) % 76), y = 209.5 + Math.sin(T * .5) * .12; for (let i = 0; i < 9; i++) sprite(pic('fx_foam'), x + 17 + i * 2.1, y + 4.2 + Math.sin(i * 2.4 + T * .7) * (.5 + i * .22), (3 + i * .7) * u, (2.2 + i * .5) * u, i, 0, .34 * (1 - i / 9)); sprite(pic('p_ferry_constancy_float'), x, y - p.lift, p.w * u, p.h * u, Math.sin(T * .31) * .008); }
  const list = []; for (const t of things) if (!t.dead && t.s > top && t.s < bot) list.push([t.s, () => { const p = PROPS[t.n], j = t.flash > 0 ? rnd(-.05, .05) : 0; t.flash = (t.flash || 0) - .016; sprite(pic(`p_${t.n}_shadow`), t.x, t.s - p.lift, p.sw * u, p.sh * u, 0, 0, .7); sprite(pic(`p_${t.n}`), t.x + j, t.s - p.lift, p.w * u, p.h * u); }]);
  for (const o of parked) if (!o.gone && o.s > top && o.s < bot) list.push([o.n == 'petrel' ? 999 : o.s, () => machine(o)]); for (const f of foes) if (f.s > top && f.s < bot) list.push([f.s, () => { if (f.dead) { const w = UNITS[f.n].wreck; sprite(pic(f.n + '_wreck'), f.x, f.s - w.lift, w.cell * u, w.cell * u); } else if (f.n == 'tollgun') { const c = UNITS.tollgun.hull; sprite(pic('tollgun_hull'), f.x, f.s - c.lift, c.cell * u, c.cell * u); const [x, s, z] = mount('tollgun', f.x, f.s, 0); frame('tollgun', 'turret', x - Math.cos(f.t) * (f.kick || 0), s + Math.sin(f.t) * (f.kick || 0), f.t, z); } else machine(f); }]);
  if (marrow.s > top - 8 && marrow.s < bot + 8) list.push([marrow.s, () => { const d = UNITS.old_marrow, w = d.hull.cell * u, j = marrow.hit > 0 ? rnd(-.04, .04) : 0; if (marrow.dead) { const k = d.wreck; sprite(pic('old_marrow_wreck'), marrow.x, marrow.s - k.lift, k.cell * u, k.cell * u); return; } const sh = pic('old_marrow_shadow'), hu = pic('old_marrow_hull'), wh = pic('old_marrow_wheel'); if (ok(sh)) { const c = sh.naturalWidth / 2, sw = d.shadow.cell * u; X.save(); X.globalAlpha = .7; X.drawImage(sh, 0, 0, c, sh.naturalHeight, px(marrow.x) - sw / 2, py(marrow.s) - d.shadow.lift * u - sw / 2, sw, sw); X.restore(); } const wheel = () => { if (!ok(wh)) return; const c = wh.naturalWidth / 12, m = d.wheel.mounts[0], ww = d.wheel.cell * u, f = calm ? 0 : (T * 9 | 0) % 12; X.drawImage(wh, f * c, 0, c, c, px(marrow.x + m[0] + j) - ww / 2, py(marrow.s) - m[2] * HZ * u - ww / 2, ww, ww); }; if (ok(hu)) { const c = hu.naturalWidth / 2; X.drawImage(hu, 0, 0, c, hu.naturalHeight, px(marrow.x + j) - w / 2, py(marrow.s) - d.hull.lift * u - w / 2, w, w); } wheel(); if (!calm && Math.random() < .10) spawn('dust', marrow.x + 5.6 + rnd(-.7, .7), marrow.s + .6, rnd(1.4, 2.4), { a: .5 }); }]);
  list.push([me.n == 'petrel' ? 1000 : me.s, () => machine(me)]); list.sort((a, b) => a[0] - b[0]); for (const l of list) l[1]();
  for (const b of bits) { const im = pic(b.kind); if (ok(im) && b.s > top && b.s < bot) { const c = im.naturalWidth / 8, w = b.size * u * 1.5; X.save(); X.globalAlpha = clamp(b.t, 0, 1); X.translate(px(b.x), py(b.s) - b.z * HZ * u); X.rotate(b.r); X.drawImage(im, b.f * c, 0, c, im.naturalHeight, -w / 2, -w / 2, w, w); X.restore(); } }
  for (const b of shells) { const a = Math.atan2(b.ts - b.s0, b.tx - b.x0), L = (b.g.r > 1.5 ? .9 : .55) * u, x = px(b.x), y = py(b.s) - b.z * HZ * u, g = X.createLinearGradient(x - Math.cos(a) * L, y - Math.sin(a) * L, x, y); g.addColorStop(0, 'rgba(255,150,60,0)'); g.addColorStop(1, '#fff3cf'); X.strokeStyle = g; X.lineWidth = b.g.r > 1.5 ? 5 : 3; X.lineCap = 'round'; X.beginPath(); X.moveTo(x - Math.cos(a) * L, y - Math.sin(a) * L); X.lineTo(x, y); X.stroke(); }
  for (const f of fx) if (f.s > top && f.s < bot) drawFx(f);
  for (const b of gulls) { const im = pic('fx_gull'), c = 64, w = .95 * u, f = b.glide > 0 ? 2 : (T * 10 + b.p | 0) % 8; if (ok(im) && b.s > top && b.s < bot) { X.save(); X.translate(px(b.x), py(b.s)); X.rotate(b.a); X.globalAlpha = .95; X.drawImage(im, f % 4 * c, (f / 4 | 0) * c, c, c, -w / 2, -w / 2, w, w); X.restore(); } } X.restore();
}
const gulls = Array.from({ length: 9 }, (_, i) => ({ x: rnd(4, 36), s: 180 + rnd(0, 34), a: rnd(0, TAU), p: i * 3, glide: rnd(-1, 2), w: rnd(-.4, .4) }));
function flock(dt) { for (const b of gulls) { b.glide -= dt; if (b.glide < -1.6) b.glide = rnd(1, 3); b.w = clamp(b.w + rnd(-1, 1) * dt, -.6, .6); b.a += b.w * dt; const scare = Math.hypot(b.x - me.x, b.s - me.s) < 5 ? 2 : 1; b.x += Math.cos(b.a) * 2.6 * scare * dt; b.s += Math.sin(b.a) * 2.6 * scare * dt; if (b.x < -2 || b.x > 42 || b.s < 172 || b.s > 218) b.a = Math.atan2(196 - b.s, 20 - b.x) + rnd(-.4, .4); } }

// ---- flags: real cloth pictures bent in slices, with the word painted on before it bends
const cloths = $$('.flag').map(a => { const c = document.createElement('canvas'), small = a.classList.contains('lesser'); a.prepend(c); return { a, c, g: c.getContext('2d'), im: pic('cloth_' + a.dataset.cloth), text: $('span', a).textContent, small, t: rnd(0, 9), face: null, hot: 0 }; });
function face(f) { const im = f.im; if (!ok(im)) return null; const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d'); g.drawImage(im, 0, 0); g.globalCompositeOperation = 'destination-over'; g.fillStyle = f.small ? '#cdbb95' : '#8d2c19'; g.fillRect(c.width * .06, c.height * .24, c.width * (f.small ? .82 : .70), c.height * .52); g.globalCompositeOperation = 'source-atop'; g.fillStyle = f.small ? '#4a1a0c' : '#fff6de'; g.font = `900 ${c.height * .60}px Shoulders`; g.textBaseline = 'middle'; g.shadowColor = f.small ? 'transparent' : 'rgba(40,8,0,.55)'; g.shadowBlur = 8; g.fillText(f.text.toUpperCase(), c.width * .08, c.height * .53, c.width * (f.small ? .84 : .68)); return c; }
function cloth(f, dt) { const b = f.a.getBoundingClientRect(); if (b.bottom < -80 || b.top > vh + 80) return; f.face ??= document.fonts.check('900 40px Shoulders') ? face(f) : null; if (!f.face) return; const w = f.a.clientWidth, h = f.a.clientHeight, k = dpr, W = w * 1.16, H = h * 1.4; if (f.c.width != (W * k | 0)) { f.c.width = W * k | 0; f.c.height = H * k | 0; } f.hot = lerp(f.hot, f.a.matches(':hover,:focus-visible') ? 1 : 0, 1 - Math.exp(-dt * 8)); f.t += dt * (calm ? 0 : 2.2 + f.hot * 2.4); const g = f.g, N = 70, im = f.face, sw = im.width / N; g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'source-over'; const dw = w / N; for (let i = 0; i < N; i++) { const q = i / N, y = Math.sin(f.t * 1.6 - q * 6.4) * h * .085 * q + Math.sin(f.t * 2.7 - q * 11) * h * .02 * q + q * h * .05; g.drawImage(im, i * sw, 0, sw + 1, im.height, w * .06 + i * dw, h * .18 + y, dw + .8, h); } g.globalCompositeOperation = 'source-atop'; const s = g.createLinearGradient(w * .06, 0, w * 1.06, 0); for (let i = 0; i <= 24; i++) { const q = i / 24, l = Math.cos(f.t * 1.6 - q * 6.4) * Math.min(1, q * 2.2); s.addColorStop(q, l > 0 ? `rgba(20,8,4,${(l * .40).toFixed(3)})` : `rgba(255,240,214,${(-l * (.20 + f.hot * .14)).toFixed(3)})`); } g.fillStyle = s; g.fillRect(0, 0, W, H); }

// ---- the sea, in a small shader: the shoreline of the map, breathing, with light on it
const water = (() => {
  const c = $('#water'), gl = c.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false }); if (!gl) return null;
  const F = `precision highp float;uniform vec2 R;uniform vec4 V;uniform float T,D;
  float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
  float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
  float w(vec2 p){float a=0.,k=.5;for(int i=0;i<5;i++){a+=k*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+vec2(T*.10,T*.16);k*=.5;}return a;}
  void main(){vec2 q=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/R*V.zw+V.xy;float x=q.x+16.;float wob=(n(q*.9)-.5)*1.3+(n(q*3.1)-.5)*.35;float sl=196.4+sin(x*.17)*2.2+sin(x*.43+1.)*.9-D+wob;float d=q.y-sl;
  if(d<-.9){gl_FragColor=vec4(0);return;}
  vec2 p=q*vec2(.55,.95);float e=.06,a=w(p),gx=w(p+vec2(e,0))-a,gy=w(p+vec2(0,e))-a;vec3 N=normalize(vec3(-gx*5.,-gy*5.,1.));float dep=clamp(d/7.5,0.,1.);
  vec3 col=mix(vec3(.50,.49,.39),vec3(.17,.27,.27),smoothstep(0.,1.,dep));col=mix(col,vec3(.085,.215,.235),smoothstep(.5,1.6,d/13.));
  float sky=pow(clamp(N.y*.5+.55+N.x*.35,0.,1.),2.2);col+=vec3(.30,.38,.38)*sky*.55;float gl1=pow(clamp(dot(N,normalize(vec3(-.42,.50,.76))),0.,1.),60.);float path=exp(-pow((q.x-27.+(n(q*.35)-.5)*9.)/6.,2.));col+=vec3(1.,.86,.62)*gl1*(.7+path*.7);vec2 gq=q*vec2(8.,13.)+vec2(T*.12,0.),gi=floor(gq),gf=fract(gq)-.5;float hr=h(gi);float tw=smoothstep(.90-.16*path,1.,hr)*pow(.5+.5*sin(T*(1.6+3.*h(gi+7.))+hr*90.),5.)*smoothstep(.46,.0,length(gf*vec2(1.,1.5)))*smoothstep(.36,.72,n(q*1.1+vec2(T*.12,-T*.08)));col+=vec3(1.,.90,.70)*tw*(.4+path*1.2)*smoothstep(2.,9.,d);
  float f1=smoothstep(.34,.0,abs(d-.12-.1*sin(T*.9+q.x)))*smoothstep(.30,.62,n(q*4.3+T*.12)+.22);float f2=smoothstep(.16,.0,abs(d-1.25-.35*sin(T*.55+q.x*.4)))*smoothstep(.5,.78,n(q*3.2-T*.1)+.12);float foam=clamp(f1+f2*.65,0.,1.);
  col=mix(col,vec3(.95,.94,.88),foam);float al=smoothstep(-.06,.12,d)*mix(.62,1.,smoothstep(0.,1.6,d));al=max(al,f1*step(-.5,d));float wet=smoothstep(-.9,-.1,d)*(1.-smoothstep(-.06,.12,d))*.34;gl_FragColor=mix(vec4(vec3(.10,.07,.045)*wet,wet),vec4(col,1.)*al,step(.001,al)*smoothstep(0.,.2,al));}`;
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) console.warn(gl.getShaderInfoLog(o)); return o; }, p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}')); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, F)); gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const l = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0); const U = k => gl.getUniformLocation(p, k), uR = U('R'), uV = U('V'), uT = U('T'), uD = U('D');
  return () => { if (scrollY + vh < 186 * u) return; const w = vw, h = 42 * u, q = Math.min(1, dpr) * (vw > 1500 ? .7 : .85); if (c.width != (w * q | 0) || c.height != (h * q | 0)) { c.width = w * q | 0; c.height = h * q | 0; } gl.viewport(0, 0, c.width, c.height); gl.uniform2f(uR, c.width, c.height); gl.uniform4f(uV, 20 - vw / 2 / u, 186, vw / u, 42); gl.uniform1f(uT, calm ? 4 : T); gl.uniform1f(uD, tide); gl.drawArrays(gl.TRIANGLES, 0, 3); };
})();

// ---- the picture house: the film only runs while somebody is looking, and only loads when they get there
const film = $('.film'), reels = $$('.reels button');
function show(id) {
  for (const b of reels) b.setAttribute('aria-pressed', b.dataset.reel == id); if (film.dataset.id == id) return; film.dataset.id = id; film.classList.remove('on'); film.poster = `clips/${id}.webp`; film.src = `clips/${id}.mp4`;
  film.setAttribute('aria-label', 'A clip of the game: ' + reels.find(b => b.dataset.reel == id).textContent); if (calm) { film.controls = true; film.classList.add('on'); } else film.play().catch(() => film.classList.add('on'));
}
for (const b of reels) b.addEventListener('click', () => show(b.dataset.reel));
film.addEventListener('playing', () => film.classList.add('on')); film.addEventListener('error', () => film.classList.remove('on'));
new IntersectionObserver(([e]) => { if (!e.isIntersecting) { film.pause(); return; } if (!film.dataset.id) show('storm'); else if (!calm) film.play().catch(() => {}); }, { rootMargin: '15%' }).observe(film);

const pennant = $('.pennant');
let last = 0;
function loop(t) { const dt = Math.min(.05, (t - last) / 1000 || .016); last = t; T += dt; drive(dt); live(dt); flock(dt); draw(); water?.(); for (const f of cloths) cloth(f, dt); if (me.s > 191) dispatch('sea', 'This part of the page is closed. The sea is... one moment, please.'); pennant.hidden = scrollY < vh * .8 || scrollY + vh > 216 * u; requestAnimationFrame(loop); }
for (const n of ['bulwark_hull', 'bulwark_turret', 'bulwark_shadow', 'fx_fireball', 'fx_muzzle', 'fx_dust', 'fx_smoke_a', 'fx_crater']) pic(n);
size(); document.fonts.ready.then(() => { measure(); settle(); }); document.fonts.load('900 40px Shoulders'); requestAnimationFrame(loop);
Object.assign(window, { __site: { me, foes, things, marrow, shoot, take, dispatch } });
