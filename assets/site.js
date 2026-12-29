/* labs.morcatt.com. Everything here is an extra: without it the pages show all the apps, one under the other. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const wish = matchMedia('(prefers-reduced-motion: reduce)'), small = () => innerWidth <= 860;
const root = document.documentElement, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
/* Still when the system asks for less motion, or when the visitor pressed the button in the footer */
let paused = false; try { paused = localStorage.getItem('still') === '1'; } catch (e) {}
const calm = { get matches() { return wish.matches || paused; } };
const mouse = { x: innerWidth * .4, y: innerHeight * .4, on: false, fast: 0, moved: 0 };
/* Where things are on the page, measured once and again only when the page changes size */
const spots = new Map();
const place = el => {
  let b = spots.get(el);
  if (!b) { const r = el.getBoundingClientRect(); b = { left: r.left, top: r.top + scrollY, width: r.width, height: r.height }; spots.set(el, b); }
  const top = b.top - scrollY; return { left: b.left, top, width: b.width, height: b.height, right: b.left + b.width, bottom: top + b.height };
};
new ResizeObserver(() => spots.clear()).observe(document.body);
addEventListener('resize', () => spots.clear());
const loops = [];                       /* each one draws its own part and skips it when out of view */

$$('[data-lang]').forEach(a => a.addEventListener('click', () => { try { localStorage.setItem('lang', a.dataset.lang); } catch (e) {} }));

/* ---------- One app at a time ---------- */
const slabs = scene => {
  const items = $$('.slab', scene), cap = $('.cap', scene);
  const mark = () => items.forEach(s => { s.style.setProperty('--n', s.dataset.slot); const front = s.dataset.slot === '0', b = $('.pick', s); b.hidden = front; $('img', s).toggleAttribute('data-front', front); });
  items.forEach(s => {
    const img = $('img', s), b = document.createElement('button');
    b.type = 'button'; b.className = 'pick'; b.setAttribute('aria-label', scene.dataset.front + ': ' + img.alt);
    b.addEventListener('click', () => {
      const old = items.find(o => o.dataset.slot === '0'), focused = document.activeElement === b, panel = scene.closest('.panel');
      panel.classList.add('still');
      old.dataset.slot = s.dataset.slot; s.dataset.slot = '0'; cap.textContent = img.alt; mark();
      if (focused) $('.pick', old).focus({ preventScroll: true });
    });
    s.append(b);
  });
  mark();
};
$$('.scene').forEach(slabs);

const list = $('.tabs');
let select = () => {}, current = 0;
if (list) {
  const tabs = $$('.tab', list), panels = $$('.panel'), shelf = $('.shelf');
  list.setAttribute('role', 'tablist');
  panels.forEach((p, i) => {
    p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', tabs[i].id);
    tabs[i].setAttribute('role', 'tab'); tabs[i].setAttribute('aria-controls', p.id);
    $$('.txt > *', p).forEach((el, n) => el.style.setProperty('--n', n));
  });
  select = (i, way) => {
    const n = tabs.length; i = (i + n) % n;
    if (i === current && panels[i].classList.contains('on')) return;
    way = way || (i > current ? 1 : -1);
    const old = panels[current], next = panels[i];
    next.classList.remove('still'); old.classList.remove('still');
    if (!old.classList.contains('on')) way = 1;
    next.style.setProperty('--side', way);
    $$('*', next).forEach(el => el.style.transition = 'none'); next.offsetWidth; $$('*', next).forEach(el => el.style.transition = '');
    old.style.setProperty('--side', -way);
    old.classList.remove('on'); next.classList.add('on');
    current = i;
    tabs.forEach((t, k) => { t.setAttribute('aria-selected', k === i); t.tabIndex = k === i ? 0 : -1; });
  };
  const go = (i, way) => { select(i, way); history.replaceState(null, '', '#' + panels[current].id); cats.forEach(c => c.wink()); };
  tabs.forEach((t, i) => t.addEventListener('click', e => { e.preventDefault(); go(i); }));
  list.addEventListener('keydown', e => {
    if (!e.target.classList.contains('tab')) return;
    const to = { ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (to === undefined) { if (e.key === ' ') { e.preventDefault(); e.target.click(); } return; }
    e.preventDefault(); go(to, e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0); tabs[current].focus({ preventScroll: true });
  });
  if (tabs.length > 1) {
    const row = document.createElement('div'); row.className = 'tabs'; list.before(row); list.className = ''; list.style.display = 'contents';
    [[-1, 'prev', 'M14 5l-7 7 7 7'], [1, 'next', 'M10 5l7 7-7 7']].forEach(([d, k, path]) => {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'turn'; b.setAttribute('aria-label', list.dataset[k]);
      b.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
      b.addEventListener('click', () => go(current + d, d)); d < 0 ? row.append(b, list) : row.append(b);
    });
  }
  let sx = null, sy = 0, swiped = false;
  $$('.scene').forEach(s => {
    s.addEventListener('pointerdown', e => { sx = e.pointerType === 'mouse' ? null : e.clientX; sy = e.clientY; swiped = false; });
    s.addEventListener('pointerup', e => { if (sx === null) return; const dx = e.clientX - sx; if (Math.abs(dx) > 44 && Math.abs(dx) > Math.abs(e.clientY - sy)) { swiped = true; go(current + (dx < 0 ? 1 : -1), dx < 0 ? 1 : -1); } sx = null; });
    s.addEventListener('click', e => { if (swiped) { e.stopPropagation(); e.preventDefault(); swiped = false; } }, true);
  });
  const fromHash = () => { const i = panels.findIndex(p => '#' + p.id === location.hash); if (i > -1) { select(i); shelf.scrollIntoView({ behavior: 'instant' }); } };
  shelf.classList.add('tabbed');
  panels.forEach(p => { p.style.scrollMarginTop = p.getBoundingClientRect().top - shelf.getBoundingClientRect().top - 56 + 'px'; });   /* a link to an app lands on the title of the section */
  select(0); fromHash(); addEventListener('hashchange', fromHash);
  addEventListener('load', () => requestAnimationFrame(fromHash), { once: true });   /* after the browser's own jump */
  $$('.drop a').forEach((a, i) => a.addEventListener('click', e => {
    e.preventDefault(); go(i); shelf.scrollIntoView({ behavior: calm.matches ? 'instant' : 'smooth' }); tabs[i].focus({ preventScroll: true });
  }));
}

/* The screens lean a little towards the pointer, or sway on their own on a phone */
const worlds = $$('.lean').map(el => ({ el, x: 0, y: 0 }));
loops.push(t => {
  worlds.forEach(w => {
    const p = w.el.closest('.panel'); if (p && p.closest('.tabbed') && !p.classList.contains('on')) return;
    const r = place(w.el.parentNode.parentNode); if (r.bottom < 0 || r.top > innerHeight || !r.width) return;
    const tx = mouse.on ? clamp((mouse.x - r.left - r.width / 2) / innerWidth, -.6, .6) * 26 : Math.sin(t * .7) * 5;
    const ty = mouse.on ? clamp((mouse.y - r.top - r.height / 2) / innerHeight, -.6, .6) * -14 : Math.cos(t * .5) * 2;
    w.x += (tx - w.x) * .08; w.y += (ty - w.y) * .08;
    w.el.style.setProperty('--ry', w.x.toFixed(2) + 'deg'); w.el.style.setProperty('--rx', w.y.toFixed(2) + 'deg');
  });
});

/* ---------- The cat ----------
   top/bot: upper and lower eyelid, pupil: its width, ear: turn, smile/oh: mouth. */
const MOODS = {
  calm:      { top: 36, bot: 32, pupil: 15, ear: 0, smile: 8, oh: 0, tilt: 0 },
  curious:   { top: 44, bot: 36, pupil: 25, ear: 7, smile: 9, oh: 0, tilt: 5 },
  surprised: { top: 50, bot: 44, pupil: 31, ear: -9, smile: 2, oh: 13, tilt: 0 },
  happy:     { top: 34, bot: -20, pupil: 24, ear: 3, smile: 17, oh: 0, tilt: -4 },
  sleepy:    { top: 5, bot: 32, pupil: 10, ear: -14, smile: 6, oh: 0, tilt: 3 },
  asleep:    { top: -24, bot: 27, pupil: 8, ear: -20, smile: 6, oh: 0, tilt: 7 }
};
const lid = (top, bot) => `M-48 0Q0 ${-top * 2} 48 0Q0 ${bot * 2} -48 0Z`;
const cats = $$('[data-cat]').map(svg => {
  const p = {}; $$('[data-p]', svg).forEach(el => p[el.dataset.p] = el);
  const s = { ...MOODS.calm }, look = { x: 0, y: 0 };
  let blink = 0, nextBlink = 2, winkUntil = 0, shock = 0, now = 0, box = null;
  const draw = (l, r) => {
    const a = [[p.lidl, p.rimt, p.pupl, p.pl, l, 1], [p.lidr, p.rims, p.pupr, p.pr, r, -1]];
    a.forEach(([clip, rim, pup, el, k, side]) => {
      const top = s.top * (1 - k) - 16 * k, bot = s.bot * (1 - k) + 18 * k, d = lid(top.toFixed(1), bot.toFixed(1));
      clip.setAttribute('d', d); rim.setAttribute('d', d);
      pup.setAttribute('transform', `translate(${(look.x * 21 + side * Math.max(0, .5 - Math.abs(look.x)) * look.near * 14).toFixed(1)} ${(look.y * 15).toFixed(1)})`);
      el.setAttribute('rx', s.pupil.toFixed(1));
    });
    p.mouth.setAttribute('d', `M466 390v8M466 398q-6 ${s.smile} -18 ${s.smile}t-${(8 + s.smile * .7).toFixed(1)} -${(s.smile * .8).toFixed(1)}M466 398q6 ${s.smile} 18 ${s.smile}t${(8 + s.smile * .7).toFixed(1)} -${(s.smile * .8).toFixed(1)}`);
    p.oh.setAttribute('rx', Math.max(0, s.oh * .8).toFixed(1)); p.oh.setAttribute('ry', Math.max(0, s.oh).toFixed(1));
    p.oh.style.display = s.oh < 1.5 ? 'none' : ''; p.mouth.style.opacity = s.oh > 4 ? 0 : 1;
    p.face.setAttribute('transform', `translate(${(look.x * 15).toFixed(1)} ${(look.y * 11).toFixed(1)})`);
    p.earl.setAttribute('transform', `translate(${(look.x * -5).toFixed(1)} ${(look.y * -4).toFixed(1)}) rotate(${s.ear.toFixed(1)} 372 270)`);
    p.earr.setAttribute('transform', `translate(${(look.x * -5).toFixed(1)} ${(look.y * -4).toFixed(1)}) rotate(${(-s.ear).toFixed(1)} 560 270)`);
    p.head.setAttribute('transform', `translate(${(look.x * 6).toFixed(1)} ${(look.y * 5).toFixed(1)}) rotate(${(s.tilt + look.x * 4).toFixed(2)} 466 440)`);
    p.whl.setAttribute('transform', `rotate(${(s.smile * .5 - s.oh * .5).toFixed(1)} 352 394)`); p.whr.setAttribute('transform', `rotate(${(s.oh * .5 - s.smile * .5).toFixed(1)} 580 394)`);
  };
  look.near = 0; draw(0, 0);
  /* the head's place inside the drawing: x 290-642, y 175-460 */
  const view = svg.viewBox.baseVal, head = () => { const k = box.width / view.width; return { left: box.left + (290 - view.x) * k, right: box.left + (642 - view.x) * k, top: box.top + (175 - view.y) * k, bottom: box.top + (460 - view.y) * k }; };
  const inside = h => { return mouse.x > h.left && mouse.x < h.right && mouse.y > h.top && mouse.y < h.bottom; };
  loops.push(t => {
    now = t; box = place(svg); if (box.bottom < 0 || box.top > innerHeight) return;
    const h = head(), cx = (h.left + h.right) / 2, cy = h.top + (h.bottom - h.top) * .55;
    const idle = t - mouse.moved, wander = !mouse.on && idle > 3;
    let tx = (mouse.x - cx) / (innerWidth * .34), ty = (mouse.y - cy) / (innerHeight * .38);
    if (wander) { tx = Math.sin(t * .45) * .9; ty = Math.sin(t * .31) * .5; }
    const len = Math.hypot(tx, ty); if (len > 1) { tx /= len; ty /= len; }
    look.x += (tx - look.x) * .14; look.y += (ty - look.y) * .14; look.near = clamp(1 - len * 2.4, 0, 1);
    if (mouse.fast > 95) shock = t + .7;
    let mood = 'calm';
    if (mouse.on && idle > 16) mood = 'asleep'; else if (mouse.on && idle > 8) mood = 'sleepy';
    else if (t < shock) mood = 'surprised'; else if (mouse.on && inside(h)) mood = 'happy';
    else if (mouse.over) mood = 'curious';
    if (paused) { mood = 'asleep'; look.x = look.y = look.near = 0; }      /* the page is frozen: the cat sleeps, and wakes up when it thaws */
    svg.dataset.mood = mood;
    const to = MOODS[mood], k = paused ? 1 : mood === 'surprised' ? .3 : mood === 'sleepy' || mood === 'asleep' ? .04 : .13;
    for (const key in to) s[key] += (to[key] - s[key]) * k;
    if (t > nextBlink) { blink = t; nextBlink = t + 2.4 + Math.random() * 3.6; }
    const b = t - blink, shut = b < .2 && mood !== 'happy' && mood !== 'asleep' ? Math.sin(b / .2 * Math.PI) : 0;
    draw(shut, Math.max(shut, t < winkUntil ? 1 : 0));
    if (p.tail) {
      const v = mood === 'happy' ? 2.4 : 1.1, a = Math.sin(t * v), c = Math.cos(t * v);
      p.tail.setAttribute('d', `M330 640C170 650 ${(140 + a * 8).toFixed(1)} ${(470 + a * 6).toFixed(1)} ${(246 + a * 16).toFixed(1)} ${(438 - c * 10).toFixed(1)}`);
      let d = 'M280 760'; for (let i = 0; i <= 10; i++) d += `L${300 + i * 32} ${(560 + Math.sin(i * .7 + t * 2) * 7 + (i / 10 - .5) * look.x * 40).toFixed(1)}`;
      p.fluid.setAttribute('d', d + 'L640 760Z');
      [...p.bubbles.children].forEach((o, i) => { const q = (t * .22 + i * .27) % 1, x = [400, 482, 452, 520][i]; o.setAttribute('cy', (720 - q * 150).toFixed(1)); o.setAttribute('cx', (x + (460 - x) * q * .5).toFixed(1)); });
    }
  });
  return { wink() { winkUntil = now + .32; }, svg };
});

/* ---------- Liquid (WebGL) ---------- */
const breathe = () => new Promise(ok => setTimeout(ok, 0));          /* lets the page answer between two heavy steps */
async function program(canvas, fs, opt) {
  await breathe(); const g = canvas.getContext('webgl', opt); if (!g) return null; await breathe();
  const pr = g.createProgram();
  for (const [type, src] of [[g.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'], [g.FRAGMENT_SHADER, fs]]) {
    const o = g.createShader(type); g.shaderSource(o, src); g.compileShader(o); g.attachShader(pr, o);
  }
  g.linkProgram(pr);
  /* let the driver compile in the background instead of holding the page */
  const later = g.getExtension('KHR_parallel_shader_compile');
  if (later) while (!g.isContextLost() && !g.getProgramParameter(pr, later.COMPLETION_STATUS_KHR)) await new Promise(ok => setTimeout(ok, 30));
  if (!g.getProgramParameter(pr, g.LINK_STATUS)) return null;
  await breathe(); g.useProgram(pr); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer());
  g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  const at = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(at); g.vertexAttribPointer(at, 2, g.FLOAT, false, 0, 0);
  const u = {};
  return { g, u: n => u[n] ?? (u[n] = g.getUniformLocation(pr, n)), tex(img, unit) {
    g.activeTexture(g.TEXTURE0 + unit); g.bindTexture(g.TEXTURE_2D, g.createTexture());
    g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, img);
    for (const w of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, w, g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR);
  } };
}
const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
const SMIN = 'float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}';

/* When the apps come near, the screens of all of them load, so none opens out empty. */
if ($('.shelf')) {
  const near = new IntersectionObserver(seen => {
    if (!seen.some(s => s.isIntersecting)) return;
    near.disconnect(); $$('.shelf img[loading=lazy]').forEach(i => { i.loading = 'eager'; });
  }, { rootMargin: '100px' });
  near.observe($('.shelf'));
}

/* First screen: every app is a drop. They run from the pointer and stick to each other. */
const N = Math.min(16, $$('.drop').length) || 1, SEA = `precision highp float;uniform vec2 R;uniform float T,L;uniform vec3 D[${N}];uniform vec3 S[8];uniform vec4 M;uniform float G;uniform sampler2D A;${SMIN}
float surf(float x){return L+sin(x*.006+T*.9)*9.+sin(x*.013-T*1.3)*5.+M.w*exp(-pow((x-M.x)/150.,2.))*sin((x-M.x)*.03-T*6.);}
float map(vec2 p){float d=1e4;for(int i=0;i<${N};i++){vec2 q=p-D[i].xy;float a=atan(q.y,q.x);float r=D[i].z*(1.+.022*sin(a*3.+T*1.4+float(i))+.016*sin(a*2.-T*1.9+float(i)*2.));d=smin(d,length(q)-r,46.);}
for(int i=0;i<8;i++)d=smin(d,length(p-S[i].xy)-S[i].z,30.);d=smin(d,length(p-M.xy)-M.z,70.);return smin(d,surf(p.x)-p.y,70.);}
vec3 bg(vec2 p){float g=exp(-pow(length((p-vec2(R.x*.72,L-R.y*.35))/vec2(R.x*.42,R.y*.5)),2.)*1.6);return mix(vec3(.0784,.0863,.102),vec3(.09,.25,.18),g*.55);}
void main(){vec2 p=vec2(gl_FragCoord.x,R.y*G-gl_FragCoord.y)/G;vec3 c=bg(p);float d=map(p),dp=p.y-surf(p.x);
if(d<1.5){vec2 e=vec2(1.5,0.);vec2 gr=vec2(map(p+e.xy)-map(p-e.xy),map(p+e.yx)-map(p-e.yx))/3.;
float th=clamp(-d/46.,0.,1.),z=sqrt(1.-(1.-th)*(1.-th));vec3 nn=normalize(vec3(gr*(1.-th),z+.05));
vec3 b=bg(p-nn.xy*34.*(1.-z))*1.35+vec3(.02,.09,.06)*(1.2-.7*z);float pool=smoothstep(-40.,60.,dp);
vec3 deep=mix(vec3(.10,.40,.27),vec3(.0784,.0863,.102),smoothstep(0.,R.y*.5,dp));deep=mix(deep,vec3(.16,.62,.42),exp(-max(dp,0.)/34.)*.75);
float ca=sin(p.x*.021+T*.7+sin(p.y*.03+T)*1.6)*sin(p.y*.034-T*.5+p.x*.008);deep+=vec3(.05,.16,.11)*pow(max(ca,0.),3.)*exp(-max(dp,0.)/200.);c=mix(b,deep,pool);
for(int i=0;i<${N};i++){vec2 l=(p-D[i].xy)/D[i].z;float rr=length(l);if(rr<1.15){vec2 w=l*(1.+.30*rr*rr)*.5+.5;vec4 t=texture2D(A,(vec2(mod(float(i),4.),floor(float(i)/4.))+clamp(w,0.,1.))/4.);
float inb=step(0.,w.x)*step(w.x,1.)*step(0.,w.y)*step(w.y,1.);c=mix(c,t.rgb*1.02,t.a*inb*(1.-pool));}}
c+=vec3(.36,.95,.66)*pow(1.-clamp(nn.z,0.,1.),2.4)*(.72-.4*pool);
c+=vec3(.95,1.,.97)*pow(max(dot(nn,normalize(vec3(-.45,-.62,.66))),0.),42.)*.8*(1.-pool*.7);
c+=vec3(.12,.5,.33)*pow(max(dot(nn,normalize(vec3(.5,.7,.5))),0.),9.)*.55*(1.-pool);c=mix(bg(p),c,smoothstep(1.2,-.6,d));}
else c+=vec3(.2,.8,.5)*exp(-d/26.)*.10;gl_FragColor=vec4(c,1.);}`;
const hero = $('.hero');
if (hero) {
  const canvas = $('#sea'), stage = $('.stage'), cat = $('.cat', hero), els = $$('.drop');
  let sea = null, W = 0, H = 0, dpr = 1, base = 0, level = 0, neck = [0, 0], drops = [], last = '', start = null;
  const layout = () => {
    W = root.clientWidth; const h = hero.getBoundingClientRect(), top = h.top + scrollY, c = cat.getBoundingClientRect(), n = els.length;
    if (sea) { H = canvas.clientHeight; dpr = Math.min(devicePixelRatio || 1, small() ? 1 : 1.35); canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); sea.g.viewport(0, 0, canvas.width, canvas.height); }
    const per = n > 6 ? Math.ceil(n / Math.ceil(n / 5)) : n, rows = Math.ceil(n / per);
    const words = $$('.say h1, .say p').flatMap(e => { const g = document.createRange(); g.selectNodeContents(e); return [...g.getClientRects()]; });
    const wordsRight = Math.max(0, ...words.map(q => q.right)), wordsEnd = Math.max(0, ...words.map(q => q.bottom)) + scrollY;
    drops = els.map((el, i) => {
      let x, y, r;
      if (small()) { const s = stage.getBoundingClientRect().top + scrollY; r = 54; x = W * (i % 2 ? .74 : .26); y = s + 76 + Math.floor(i / 2) * 216 + (i % 2) * 22; }
      else {
        const x0 = W < 1180 ? W * .34 : W / 2 - 20, x1 = Math.min(W - 120, W / 2 + 560), col = i % per, k = per > 1 ? col / (per - 1) : .5;
        r = clamp(Math.min(W * .052, h.height * .085), 54, 76) * (rows > 1 ? .8 : 1);
        y = top + h.height * (.36 - .17 * Math.sin(Math.PI * k * .92) + (col === 0 && n > 1 ? .10 : 0) - (col === per - 1 && n > 1 ? .05 : 0) + Math.floor(i / per) * .25); x = x0 + (x1 - x0) * k;
        if (x - 75 < wordsRight + 16) y = Math.max(y, wordsEnd + r + 34);       /* a drop never sits on the title, in any language */
      }
      el.style.setProperty('--d', r * 2 + 'px');
      const o = drops[i]; return { hx: x, hy: y, x: o ? o.x : calm.matches ? x : c.left + c.width * .53, y: o ? o.y : calm.matches ? y : c.top + scrollY + c.height * .5, vx: 0, vy: 0, r };
    });
    const box = els[0].offsetParent; base = box ? box.getBoundingClientRect().top + scrollY : 0;
    level = h.bottom + scrollY - (small() ? 40 : innerHeight * .07); neck = [c.left + c.width * .523, c.top + scrollY + c.height * .48]; last = '';
  };
  const blob = { x: -999, y: -999, r: 0, v: 0 };
  let odd = false;
  const step = t => {
    const sy = scrollY; if (sy > hero.offsetHeight + innerHeight) { if (last !== 'off') { canvas.style.visibility = 'hidden'; last = 'off'; } return; }
    if (last === 'off') canvas.style.visibility = ''; last = 'on';
    if (start === null) start = t; const on = mouse.on && !small();
    blob.v = blob.v * .92 + mouse.fast * .02; blob.r += ((on ? Math.min(28, 8 + blob.v * .9) : 0) - blob.r) * .12; blob.x += (mouse.x - blob.x) * .16; blob.y += (mouse.y - blob.y) * .16;
    drops.forEach((d, i) => {
      if (calm.matches) { d.x = d.hx; d.y = d.hy; }
      else if (t - start > i * .1) {
        d.vx += (d.hx + Math.cos(t * .6 + i * 2.1) * 6 - d.x) * .04; d.vy += (d.hy + Math.sin(t * .8 + i * 1.7) * 9 - d.y) * .04;
        if (on) { const dx = d.x - blob.x, dy = d.y - sy - blob.y, l = Math.hypot(dx, dy) || 1, f = Math.max(0, 1 - l / (d.r * 2.1)) * (mouse.over ? .25 : 1); d.vx += dx / l * f; d.vy += dy / l * f; }
        d.vx *= .84; d.vy *= .84; d.x += d.vx; d.y += d.vy;
      }
      els[i].style.transform = `translate(${d.x.toFixed(1)}px,${(d.y - d.r - base).toFixed(1)}px)`;
    });
    root.classList.add('set'); if (!sea) return;
    if (small() && !calm.matches && (odd = !odd)) return;                 /* half the frames are enough on a phone */
    canvas.style.transform = `translateY(${sy}px)`;                      /* it scrolls with the page, so the names never lag behind their drops */
    const g = sea.g, D = new Float32Array(N * 3), S = new Float32Array(24), lv = level - sy;
    drops.slice(0, N).forEach((d, i) => D.set([d.x, d.y - sy, d.r], i * 3));
    for (let i = 0; i < 8; i++) { const q = (t * .11 + i / 8) % 1; S.set([neck[0] + Math.sin(i * 2.4 + t * .9 + q * 4) * (18 + q * 40), neck[1] - q * (small() ? 84 : 170) - sy, (5 + i * 5 % 9) * Math.sin(Math.PI * Math.min(1, q * 1.02))], i * 3); }
    g.uniform2f(sea.u('R'), W, H); g.uniform1f(sea.u('G'), dpr); g.uniform1f(sea.u('T'), t); g.uniform1f(sea.u('L'), lv);
    g.uniform3fv(sea.u('D'), D); g.uniform3fv(sea.u('S'), S); g.uniform4f(sea.u('M'), blob.x, blob.y, blob.r, on && Math.abs(blob.y - lv) < 160 ? blob.v * .5 : 0); g.uniform1i(sea.u('A'), 0); g.drawArrays(g.TRIANGLES, 0, 3);
  };
  loops.push(step);
  layout(); addEventListener('resize', () => { layout(); if (calm.matches) paint(); });
  const wake = async () => {
    try {
      const icons = await Promise.all($$('.drop .icon').slice(0, N).map(async i => [await load(i.currentSrc || i.src), i.classList.contains('square')]));
      await breathe();
      const at = document.createElement('canvas'), cell = 128; at.width = at.height = cell * 4; const x = at.getContext('2d');
      icons.forEach(([im, square], i) => { const l = i % 4 * cell + cell / 4, t = (i / 4 | 0) * cell + cell / 4; x.save(); x.beginPath(); x.roundRect(l, t, cell / 2, cell / 2, square ? 3 : 15); x.clip(); x.drawImage(im, l, t, cell / 2, cell / 2); x.restore(); });
      const made = await program(canvas, SEA, { alpha: false, antialias: false, powerPreference: 'low-power' }); if (!made) return;
      made.tex(at, 0); await breathe(); sea = made; root.classList.add('gl'); layout(); odd = true; step(calm.matches ? 1 : seconds());
      canvas.addEventListener('webglcontextlost', () => { sea = null; root.classList.remove('gl'); });
    } catch (e) { sea = null; }
  };
  const idle = window.requestIdleCallback || (f => setTimeout(f, 200));
  const ready = () => idle(wake); document.readyState === 'complete' ? ready() : addEventListener('load', ready);
}

/* A page for one app: the dark theme flows over the light one, from below and under the pointer */
const POUR = `precision highp float;uniform vec2 R;uniform float T,L,Q;uniform vec3 B[14];uniform sampler2D A,C;${SMIN}
float map(vec2 p){float d=L+sin(p.x*.011+T*1.1)*8.+sin(p.x*.023-T*1.6)*4.-p.y;for(int i=0;i<14;i++)if(B[i].z>.5)d=smin(d,length(p-B[i].xy)-B[i].z,60.);return d;}
void main(){vec2 p=vec2(gl_FragCoord.x,-gl_FragCoord.y)/Q+vec2(0.,R.y);float d=map(p);vec2 e=vec2(1.5,0.);vec2 g=vec2(map(p+e.xy)-map(p-e.xy),map(p+e.yx)-map(p-e.yx))/3.;
float th=clamp(-d/24.,0.,1.),z=sqrt(1.-(1.-th)*(1.-th));vec3 a=texture2D(A,p/R).rgb,b=texture2D(C,(p-g*(1.-z)*26.)/R).rgb;
b+=vec3(.3,.95,.62)*pow(1.-th,3.)*.55+vec3(1.)*pow(max(dot(normalize(vec3(g*(1.-th),z+.05)),normalize(vec3(-.4,-.7,.6))),0.),40.)*.7*(1.-th);
a*=1.-.22*exp(-max(d,0.)/16.);gl_FragColor=vec4(mix(a,b,smoothstep(1.,-1.,d)),1.);}`;
async function pour(f) {
  const im = $('img', f), c = document.createElement('canvas'), pair = await Promise.all([load(f.dataset.a), load(f.dataset.b)]).catch(() => null);
  if (!pair) return; const x = await program(c, POUR, { alpha: false, antialias: false }); if (!x) return;
  c.setAttribute('aria-hidden', 'true'); x.tex(pair[0], 0); x.tex(pair[1], 1); const g = x.g;
  let w, h, q, mx = 0, my = 0, on = false, sp = 0; const trail = Array.from({ length: 14 }, () => ({ x: 0, y: 9999, r: 0 }));
  const size = () => { w = im.clientWidth; h = im.clientHeight; q = Math.min(devicePixelRatio || 1, 1.5); c.width = w * q; c.height = h * q; c.style.height = h + 'px'; g.viewport(0, 0, c.width, c.height); };
  size(); im.after(c); addEventListener('resize', () => { size(); if (calm.matches) paint(); });
  f.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(), nx = e.clientX - r.left, ny = e.clientY - r.top; if (!on) trail.forEach(o => { o.x = nx; o.y = ny; }); sp = Math.min(60, sp + Math.hypot(nx - mx, ny - my)); mx = nx; my = ny; on = true; });
  f.addEventListener('pointerleave', () => on = false);
  loops.push(t => {
    const r = place(im); if (r.bottom < 0 || r.top > innerHeight) return;
    const B = new Float32Array(42); let px = mx, py = my; sp *= .94;
    trail.forEach((o, i) => { const k = .34 - i * .011; o.x += (px - o.x) * k; o.y += (py - o.y) * k; o.r += ((on ? w * .13 * (1 - i / 15) + (i ? 0 : sp * .2) : 0) - o.r) * .07; px = o.x; py = o.y; B.set([o.x, o.y, o.r], i * 3); });
    const v = 1 - (r.top + r.height / 2) / innerHeight;
    g.uniform2f(x.u('R'), w, h); g.uniform1f(x.u('Q'), q); g.uniform1f(x.u('T'), t); g.uniform1f(x.u('L'), h * (calm.matches ? .55 : clamp(1.15 - v * 1.05, .42, .95)));
    g.uniform3fv(x.u('B'), B); g.uniform1i(x.u('A'), 0); g.uniform1i(x.u('C'), 1); g.drawArrays(g.TRIANGLES, 0, 3);
  });
  if (calm.matches) paint();
}
const near = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { near.unobserve(e.target); pour(e.target); } }), { rootMargin: '200px' });
$$('.pour').forEach(f => near.observe(f));

/* ---------- Arriving at a part of the page through a link with # ---------- */
/* A drop falls at the end of the title, sends rings over that part and stays for a moment as the cursor from the logo */
let landing = 0;
const splash = (el, title) => {
  $$('.land').forEach(o => o.remove());
  const box = el.getBoundingClientRect(), wide = root.clientWidth, range = document.createRange();
  range.selectNodeContents(title);
  const line = [...range.getClientRects()].pop() || title.getBoundingClientRect();
  let end = box.bottom;
  if (el === title) { let n = el; while ((n = n.nextElementSibling) && !/^H[1-3]$/.test(n.tagName)) end = n.getBoundingClientRect().bottom; }
  const left = Math.max(6, box.left - 28), right = Math.min(wide - 6, box.right + 28), top = Math.min(box.top, line.top) - 24, tall = Math.min(end + 24 - top, innerHeight);
  const em = Math.min(line.height, 60), x = Math.min(line.right + em * .3, wide - em * .6 - 10) - left, y = line.bottom - em * .24 - top;
  const land = document.createElement('div'); land.className = 'land'; land.setAttribute('aria-hidden', 'true');
  land.style.cssText = `left:${left}px;top:${top + scrollY}px;width:${right - left}px;height:${tall}px;--x:${x}px;--y:${y}px;--em:${em}px;--far:${Math.hypot(Math.max(x, right - left - x), tall) / 120}`;
  land.innerHTML = '<p><i></i><i></i><i></i></p><b></b><u></u>';
  document.body.append(land);
  title.animate({ color: ['#3fd08a', '#3fd08a', getComputedStyle(title).color] }, { duration: 1100, delay: 330, easing: 'ease-out' });
  setTimeout(() => land.remove(), 2600);
};
const arrive = () => {
  let el = null; try { el = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) {}
  const turn = ++landing;
  if (!el || calm.matches || el.id === 'main' || el.matches('[lang]')) return;
  const title = el.matches('h1, h2, h3') ? el : $('h1, h2, h3', el), begun = seconds();
  if (!title) return;
  let last = -1, still = 0;
  const wait = () => {                   /* until the page stops moving, then only if the title is in view */
    if (turn !== landing || seconds() - begun > 5) return;
    still = scrollY === last && document.readyState === 'complete' ? still + 1 : 0; last = scrollY;
    if (still < 8) return requestAnimationFrame(wait);
    const r = title.getBoundingClientRect();
    if (r.bottom > 0 && r.top < innerHeight && !calm.matches) splash(el, title);
  };
  requestAnimationFrame(wait);
};

/* ---------- Pointer, focus and the one clock ---------- */
const seconds = () => performance.now() / 1000;
const point = (x, y) => { mouse.x = x; mouse.y = y; mouse.moved = seconds(); };
addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; mouse.on = true; mouse.fast = Math.max(mouse.fast, Math.hypot(e.movementX, e.movementY)); mouse.over = !!e.target.closest?.('a,button'); point(e.clientX, e.clientY); }, { passive: true });
addEventListener('pointerdown', e => { point(e.clientX, e.clientY); if (e.pointerType !== 'mouse') cats.forEach(c => { if (c.svg.contains(e.target)) c.wink(); }); }, { passive: true });
document.addEventListener('focusin', e => { if (!e.target.matches(':focus-visible')) return; const r = e.target.getBoundingClientRect(); point(r.left + r.width / 2, r.top + r.height / 2); });
root.addEventListener('pointerleave', () => { mouse.on = false; });
const paint = () => loops.forEach(f => f(calm.matches ? 1 : seconds()));
let running = false;
const tick = () => { if (calm.matches || document.hidden) { running = false; return; } paint(); mouse.fast *= .8; requestAnimationFrame(tick); };
const run = () => { if (calm.matches) paint(); else if (!running) { running = true; requestAnimationFrame(tick); } };
wish.addEventListener('change', run);
const stop = $('.stop');
if (stop) {
  const show = () => { root.classList.toggle('calm', paused); };
  stop.hidden = wish.matches; show();
  stop.addEventListener('click', () => { paused = !paused; try { localStorage.setItem('still', paused ? '1' : '0'); } catch (e) {} show(); run(); });
  stop.addEventListener('pointermove', e => { const r = stop.getBoundingClientRect(); stop.style.setProperty('--lean', ((e.clientX - r.left) / r.width - .5) * -44 + 'deg'); });
  stop.addEventListener('pointerleave', () => stop.style.setProperty('--lean', '0deg'));
}
 document.addEventListener('visibilitychange', run);
addEventListener('scroll', () => { if (calm.matches) paint(); }, { passive: true });
run();
const came = performance.getEntriesByType('navigation')[0];
if (!came || came.type !== 'back_forward') arrive();
addEventListener('hashchange', arrive);
document.addEventListener('click', e => { const a = e.target.closest?.('a[href^="#"]'); if (a && !e.defaultPrevented && a.hash === location.hash) arrive(); });
})();
