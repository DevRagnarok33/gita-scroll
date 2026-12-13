// The floating Gita on the home page: a three.js book whose cover opens and pages turn as the reader scrolls.
// Built with esbuild into app/home3d.js (npm run build). index.html loads it after the page has painted.
// Modes: "scroll" (sticky stage, GSAP ScrollTrigger scrubs one master timeline) and "still" (reduced motion: the final pose, no scroll motion).
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, BoxGeometry, PlaneGeometry, MeshStandardMaterial,
  CanvasTexture, SRGBColorSpace, DirectionalLight, AmbientLight, PointLight, Vector3, BufferGeometry,
  Float32BufferAttribute, Points, PointsMaterial, AdditiveBlending, PMREMGenerator, ACESFilmicToneMapping,
  BackSide, FrontSide, MathUtils, RepeatWrapping,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

const story = document.querySelector('.story');
const canvas = document.getElementById('book-canvas');
const STILL = document.documentElement.classList.contains('still3d');
const MOBILE = matchMedia('(max-width: 60rem)').matches;

// Seeded randomness, so the leather grain and the gold dust are the same on every load.
let seed = 47;
const rand = () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// --- Book size (world units): a tall hardback.
const W = 3, H = 4.1, T = 0.62, BOARD = 0.07, PAGES = 4;

// --- Textures, drawn on canvases with the site's own fonts.
const mk = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
const tex = (c, srgb = true) => { const t = new CanvasTexture(c); if (srgb) t.colorSpace = SRGBColorSpace; t.anisotropy = 8; return t; };
const DEV = '"Noto Serif Devanagari", "Nirmala UI", serif', SERIF = '"Sentient", Georgia, serif', SANS = '"Hanken Grotesk", system-ui, sans-serif';
const spaced = (g, text, x, y, px) => { // letter-spaced capitals, centred
  if ('letterSpacing' in g) { g.letterSpacing = px + 'px'; g.fillText(text, x + px / 2, y); g.letterSpacing = '0px'; return; }
  const chars = [...text], wids = chars.map(ch => g.measureText(ch).width), total = wids.reduce((a, b) => a + b, 0) + px * (chars.length - 1);
  let cx = x - total / 2; const al = g.textAlign; g.textAlign = 'left';
  chars.forEach((ch, i) => { g.fillText(ch, cx, y); cx += wids[i] + px; }); g.textAlign = al;
};
function wrap(g, text, x, y, maxW, lh) {
  const words = text.split(' '); let line = '', yy = y;
  for (const w of words) { const t = line ? line + ' ' + w : w; if (g.measureText(t).width > maxW && line) { g.fillText(line, x, yy); line = w; yy += lh; } else line = t; }
  if (line) g.fillText(line, x, yy); return yy + lh;
}

// The cover: oxblood leather, a gold frame, a lotus medallion with Om, the title in Devanagari.
// Drawn three times with the same strokes: colour, a metal mask (gold = metal) and a roughness map (gold = smooth).
function coverMaps() {
  const w = 1024, h = Math.round(1024 * H / W), c = mk(w, h), m = mk(w, h), r = mk(w, h);
  const g = c.getContext('2d'), mg = m.getContext('2d'), rg = r.getContext('2d');
  const base = g.createLinearGradient(0, 0, w * 0.7, h);
  base.addColorStop(0, '#73241f'); base.addColorStop(0.5, '#4d1515'); base.addColorStop(1, '#2c0b0c');
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 14000; i++) { g.fillStyle = rand() > 0.5 ? 'rgba(255,214,190,0.035)' : 'rgba(0,0,0,0.07)'; g.fillRect(rand() * w, rand() * h, 1 + rand() * 2.5, 1 + rand() * 2.5); }
  const glow = g.createRadialGradient(w * 0.35, h * 0.3, 40, w * 0.4, h * 0.4, w); glow.addColorStop(0, 'rgba(255,190,140,0.10)'); glow.addColorStop(1, 'rgba(0,0,0,0.25)');
  g.fillStyle = glow; g.fillRect(0, 0, w, h);
  mg.fillStyle = '#000'; mg.fillRect(0, 0, w, h);
  rg.fillStyle = '#c8c8c8'; rg.fillRect(0, 0, w, h);
  const gold = g.createLinearGradient(0, 0, w, h);
  gold.addColorStop(0, '#f8e7a8'); gold.addColorStop(0.3, '#c9973a'); gold.addColorStop(0.55, '#f2d27c'); gold.addColorStop(0.8, '#a8762a'); gold.addColorStop(1, '#e9c56a');
  const cx = w / 2, my = h * 0.40;
  const draw = (ctx, ink) => {
    ctx.strokeStyle = ink; ctx.fillStyle = ink; ctx.lineCap = 'round';
    ctx.lineWidth = 7; ctx.strokeRect(54, 54, w - 108, h - 108);
    ctx.lineWidth = 2; ctx.strokeRect(78, 78, w - 156, h - 156);
    for (const [x, y] of [[78, 78], [w - 78, 78], [78, h - 78], [w - 78, h - 78]]) {   // corner rosettes
      ctx.beginPath(); ctx.arc(x, y, 16, 0, Math.PI * 2); ctx.fill();
      for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * 30, y + Math.sin(a) * 30, 11, 4.5, a, 0, Math.PI * 2); ctx.fill(); }
    }
    ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(cx, my, 186, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(cx, my, 168, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 3;
    for (let k = 0; k < 16; k++) {   // lotus petals round the medallion
      const a = k * Math.PI / 8; ctx.save(); ctx.translate(cx + Math.cos(a) * 214, my + Math.sin(a) * 214); ctx.rotate(a + Math.PI / 2);
      ctx.beginPath(); ctx.moveTo(0, 26); ctx.quadraticCurveTo(15, 0, 0, -26); ctx.quadraticCurveTo(-15, 0, 0, 26); ctx.stroke(); ctx.restore();
    }
    for (let k = 0; k < 32; k++) { const a = k * Math.PI / 16 + Math.PI / 32; ctx.beginPath(); ctx.arc(cx + Math.cos(a) * 246, my + Math.sin(a) * 246, 3.2, 0, Math.PI * 2); ctx.fill(); }
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `400 200px ${DEV}`; ctx.fillText('ॐ', cx, my + 12);
    ctx.font = `400 118px ${DEV}`; ctx.fillText('श्रीमद्भगवद्गीता', cx, h * 0.705);
    ctx.lineWidth = 2.4; ctx.beginPath(); ctx.moveTo(cx - 250, h * 0.765); ctx.lineTo(cx - 28, h * 0.765); ctx.moveTo(cx + 28, h * 0.765); ctx.lineTo(cx + 250, h * 0.765); ctx.stroke();
    ctx.save(); ctx.translate(cx, h * 0.765); ctx.rotate(Math.PI / 4); ctx.fillRect(-9, -9, 18, 18); ctx.restore();
    ctx.font = `400 42px ${SERIF}`; spaced(ctx, 'BHAGAVAD GITA', cx, h * 0.815, 14);
    ctx.font = `400 34px ${DEV}`; ctx.fillText('७०० श्लोक  ·  १८ अध्याय', cx, h * 0.885);
  };
  draw(g, gold); draw(mg, '#ffffff'); draw(rg, '#3a3a3a');
  return { map: tex(c), metal: tex(m, false), rough: tex(r, false) };
}

function leather(w = 256, h = 256) {
  const c = mk(w, h), g = c.getContext('2d'); g.fillStyle = '#4a1414'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2600; i++) { g.fillStyle = rand() > 0.5 ? 'rgba(255,214,190,0.04)' : 'rgba(0,0,0,0.08)'; g.fillRect(rand() * w, rand() * h, 1 + rand() * 2, 1 + rand() * 2); }
  const t = tex(c); t.wrapS = t.wrapT = RepeatWrapping; return t;
}
function spineMap() {   // the spine: leather with gold bands and the title running down
  const w = 256, h = Math.round(256 * H / T * 0.5), c = mk(w, h), g = c.getContext('2d');
  g.fillStyle = '#521717'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 4000; i++) { g.fillStyle = rand() > 0.5 ? 'rgba(255,214,190,0.04)' : 'rgba(0,0,0,0.08)'; g.fillRect(rand() * w, rand() * h, 2, 2); }
  g.fillStyle = '#d4a94c';
  for (const y of [0.07, 0.1, 0.9, 0.93]) g.fillRect(0, h * y, w, 7);
  g.save(); g.translate(w / 2, h / 2); g.rotate(Math.PI / 2); g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = `400 120px ${DEV}`; g.fillText('श्रीमद्भगवद्गीता', 0, 0); g.restore();
  return tex(c);
}
function edgeMap(vertical) {   // page edges: fine cream lines
  const c = mk(512, 512), g = c.getContext('2d'); g.fillStyle = '#efe4cc'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 512; i += 3) { g.fillStyle = `rgba(120,95,60,${0.08 + rand() * 0.12})`; vertical ? g.fillRect(i, 0, 1, 512) : g.fillRect(0, i, 512, 1); }
  g.fillStyle = 'rgba(190,140,60,0.22)'; vertical ? (g.fillRect(0, 0, 512, 6), g.fillRect(0, 506, 512, 6)) : (g.fillRect(0, 0, 6, 512), g.fillRect(506, 0, 6, 512));
  return tex(c);
}
function paperBase(g, w, h) {
  const p = g.createLinearGradient(0, 0, w, 0); p.addColorStop(0, '#e9dcc0'); p.addColorStop(0.08, '#f5ecd8'); p.addColorStop(1, '#f2e7cf');
  g.fillStyle = p; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2200; i++) { g.fillStyle = `rgba(150,120,80,${rand() * 0.05})`; g.fillRect(rand() * w, rand() * h, 2, 2); }
  g.strokeStyle = 'rgba(150,46,30,0.55)'; g.lineWidth = 2; g.strokeRect(58, 58, w - 116, h - 116);
  g.lineWidth = 0.8; g.strokeRect(68, 68, w - 136, h - 136);
}
const PW = 1024, PH = Math.round(1024 * H / W);
function versePage(ref, sa, tl, en, head) {
  const c = mk(PW, PH), g = c.getContext('2d'); paperBase(g, PW, PH);
  g.textAlign = 'center'; g.fillStyle = '#8a3a26'; g.font = `400 30px ${DEV}`; g.fillText(head, PW / 2, 130);
  g.fillStyle = '#1e140c'; g.font = `400 54px ${DEV}`;
  let y = 330; for (const line of sa) { g.fillText(line, PW / 2, y); y += 92; }
  g.fillStyle = '#8a3a26'; g.font = `400 40px ${DEV}`; g.fillText(`॥ ${ref} ॥`, PW / 2, y + 10);
  g.fillStyle = '#6b5c4c'; g.font = `italic 400 27px ${SERIF}`; y = wrap(g, tl, PW / 2, y + 110, PW - 260, 42);
  g.strokeStyle = 'rgba(150,46,30,0.4)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(PW / 2 - 80, y + 6); g.lineTo(PW / 2 + 80, y + 6); g.stroke();
  g.fillStyle = '#2b2018'; g.font = `400 36px ${SERIF}`; wrap(g, en, PW / 2, y + 90, PW - 250, 56);
  return tex(c);
}
function headingPage(num, sa, en) {
  const c = mk(PW, PH), g = c.getContext('2d'); paperBase(g, PW, PH);
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#8a3a26'; g.font = `400 40px ${SERIF}`; if (num) spaced(g, `CHAPTER ${num}`, PW / 2, PH * 0.34, 10);
  g.fillStyle = '#1e140c'; g.font = `400 84px ${DEV}`; g.fillText(sa, PW / 2, PH * 0.47);
  g.fillStyle = '#4b3b2c'; g.font = `400 40px ${SERIF}`; g.fillText(en, PW / 2, PH * 0.56);
  g.strokeStyle = '#a0522d'; g.lineWidth = 2; g.beginPath(); g.arc(PW / 2, PH * 0.66, 26, 0, Math.PI * 2); g.stroke();
  g.beginPath(); g.arc(PW / 2, PH * 0.66, 8, 0, Math.PI * 2); g.fillStyle = '#a0522d'; g.fill();
  return tex(c);
}
function titlePage() {
  const c = mk(PW, PH), g = c.getContext('2d'); paperBase(g, PW, PH);
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#8a3a26'; g.font = `400 120px ${DEV}`; g.fillText('ॐ', PW / 2, PH * 0.26);
  g.fillStyle = '#1e140c'; g.font = `400 96px ${DEV}`; g.fillText('श्रीमद्भगवद्गीता', PW / 2, PH * 0.42);
  g.fillStyle = '#4b3b2c'; g.font = `400 40px ${SERIF}`; spaced(g, 'THE SONG OF GOD', PW / 2, PH * 0.51, 12);
  g.font = `400 34px ${SERIF}`; g.fillText('Seven hundred verses, one at a time', PW / 2, PH * 0.6);
  g.fillStyle = '#8a3a26'; g.font = `400 32px ${DEV}`; g.fillText('॥ श्रीकृष्णार्पणमस्तु ॥', PW / 2, PH * 0.8);
  return tex(c);
}
function endPaper() {
  const c = mk(PW, PH), g = c.getContext('2d');
  g.fillStyle = '#b4532a'; g.fillRect(0, 0, PW, PH);
  g.strokeStyle = 'rgba(255,214,150,0.28)'; g.lineWidth = 2;
  for (let y = 40; y < PH; y += 80) for (let x = (y / 80) % 2 ? 80 : 40; x < PW; x += 80) {
    g.beginPath(); for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2; g.ellipse(x + Math.cos(a) * 14, y + Math.sin(a) * 14, 12, 5, a, 0, Math.PI * 2); } g.stroke();
  }
  return tex(c);
}

// --- Scene
const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, MOBILE ? 1.75 : 2));
renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
const scene = new Scene();
const pmrem = new PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;
const camera = new PerspectiveCamera(32, 1, 0.1, 100);

const key = new DirectionalLight(0xffe2b8, 2.4); key.position.set(4, 6, 7);
const rim = new DirectionalLight(0xff9a4a, 1.6); rim.position.set(-6, 3, -5);
const fill = new PointLight(0xffd7a0, 6, 30, 1.6); fill.position.set(-3, -2, 6);
scene.add(key, rim, fill, new AmbientLight(0x2a1a12, 1.2));

const rig = new Group(); scene.add(rig);       // moves the book aside for the text column
const floater = new Group(); rig.add(floater);  // the idle bob and pointer tilt
const book = new Group(); floater.add(book);    // the scroll-driven pose

async function build() {
  // Canvas text needs the web fonts loaded first, or it falls back to system fonts.
  await Promise.all([
    document.fonts.load(`400 40px "Noto Serif Devanagari"`, 'श्रीमद्भगवद्गीता ॐ'),
    document.fonts.load(`400 40px "Sentient"`, 'BHAGAVAD'),
    document.fonts.load(`italic 400 40px "Sentient"`, 'karma'),
  ]).catch(() => {});

  const cov = coverMaps(), lea = leather(), endp = endPaper();
  const leatherMat = new MeshStandardMaterial({ map: lea, roughness: 0.62, metalness: 0.05 });
  const coverFront = new MeshStandardMaterial({ map: cov.map, metalnessMap: cov.metal, metalness: 1, roughnessMap: cov.rough, roughness: 1 });
  const endMat = new MeshStandardMaterial({ map: endp, roughness: 0.85 });

  // Back board: inside faces up (+z) towards the pages.
  const back = new Mesh(new BoxGeometry(W + 0.1, H + 0.14, BOARD), [leatherMat, leatherMat, leatherMat, leatherMat, endMat, leatherMat]);
  back.position.set(0.05, 0, -T / 2 + BOARD / 2);
  // Spine.
  const spine = new Mesh(new BoxGeometry(BOARD, H + 0.14, T), [leatherMat, new MeshStandardMaterial({ map: spineMap(), roughness: 0.6 }), leatherMat, leatherMat, leatherMat, leatherMat]);
  spine.position.set(-W / 2 - BOARD / 2 + 0.01, 0, 0);
  // Page block: the right, top and bottom edges show lines; its top face is the last page.
  const blockT = T - BOARD * 2 - 0.02;
  const edgeV = new MeshStandardMaterial({ map: edgeMap(true), roughness: 0.9 }), edgeH = new MeshStandardMaterial({ map: edgeMap(false), roughness: 0.9 });
  const lastPage = new MeshStandardMaterial({ roughness: 0.92, map: versePage('१८.७८', ['यत्र योगेश्वरः कृष्णो यत्र पार्थो धनुर्धरः।', 'तत्र श्रीर्विजयो भूतिर्ध्रुवा नीतिर्मतिर्मम॥'],
    'yatra yogeśvaraḥ kṛṣṇo yatra pārtho dhanur-dharaḥ, tatra śrīr vijayo bhūtir dhruvā nītir matir mama',
    'Wherever there is Krishna, the lord of Yoga, and Arjuna, the archer, there will be good fortune, victory, success and steady justice.', 'अध्याय १८ · मोक्षसंन्यासयोग') });
  const block = new Mesh(new BoxGeometry(W - 0.06, H, blockT), [edgeV, edgeV, edgeH, edgeH, lastPage, edgeV]);
  block.position.set(0, 0, 0.0);
  book.add(back, spine, block);

  // Front board on a hinge at the spine; its inside is the end paper.
  const coverHinge = new Group(); coverHinge.position.set(-W / 2, 0, T / 2 - BOARD / 2);
  const cover = new Mesh(new BoxGeometry(W + 0.1, H + 0.14, BOARD), [leatherMat, leatherMat, leatherMat, leatherMat, coverFront, endMat]);
  cover.position.x = (W + 0.1) / 2; coverHinge.add(cover); book.add(coverHinge);

  // Turning pages, each on its own hinge. Front = right-hand page before it turns; back = left-hand page after.
  const fronts = [titlePage(),
    versePage('२.४७', ['कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।', 'मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि॥'], 'karmaṇy-evādhikāras te mā phaleṣu kadācana, mā karma-phala-hetur bhūr mā te saṅgo ’stv akarmaṇi',
      'You have a right to do your work, but not to its results. Do not work only for the results, and do not stop working either.', 'अध्याय २ · सांख्ययोग'),
    versePage('६.५', ['उद्धरेदात्मनाऽऽत्मानं नात्मानमवसादयेत्।', 'आत्मैव ह्यात्मनो बन्धुरात्मैव रिपुरात्मनः॥'], 'uddhared ātmanātmānaṁ nātmānam avasādayet, ātmaiva hy ātmano bandhur ātmaiva ripur ātmanaḥ',
      'Lift yourself up by your own effort. Do not let yourself fall. You alone can be your own friend, and you alone can be your own enemy.', 'अध्याय ६ · ध्यानयोग'),
    versePage('१८.६६', ['सर्वधर्मान्परित्यज्य मामेकं शरणं व्रज।', 'अहं त्वा सर्वपापेभ्यो मोक्षयिष्यामि मा शुचः॥'], 'sarva-dharmān parityajya mām ekaṁ śaraṇaṁ vraja, ahaṁ tvā sarva-pāpebhyo mokṣayiṣyāmi mā śucaḥ',
      'Let go of all other duties and take shelter in Me alone. I will free you from all wrongs. Do not be afraid.', 'अध्याय १८ · मोक्षसंन्यासयोग')];
  const backs = [headingPage(2, 'सांख्ययोग', 'The Eternal Self'), headingPage(6, 'ध्यानयोग', 'Meditation'), headingPage(18, 'मोक्षसंन्यासयोग', 'Freedom through Surrender'),
    headingPage('', 'श्रीकृष्णार्पणमस्तु', 'Offered to Krishna')];
  const pw = W - 0.1, ph = H - 0.08, SEG = MOBILE ? 18 : 28;
  pages.length = 0;
  for (let i = 0; i < PAGES; i++) {
    const geo = new PlaneGeometry(pw, ph, SEG, 1); geo.translate(pw / 2, 0, 0);
    const bt = backs[i]; bt.wrapS = RepeatWrapping; bt.repeat.x = -1; bt.offset.x = 1;   // mirrored, so the back reads correctly
    const hinge = new Group();
    const zRight = blockT / 2 + 0.004 + (PAGES - i) * 0.0045;
    hinge.add(new Mesh(geo, new MeshStandardMaterial({ map: fronts[i], roughness: 0.92, side: FrontSide })),
              new Mesh(geo, new MeshStandardMaterial({ map: bt, roughness: 0.92, side: BackSide })));
    hinge.position.set(-W / 2 + 0.03, 0, zRight);
    book.add(hinge);
    pages.push({ hinge, geo, base: Float32Array.from(geo.attributes.position.array), zRight, zLeft: T / 2 + 0.006 + i * 0.0045, last: -1 });
  }
  hinges.cover = coverHinge;

  // Gold dust drifting round the book.
  const N = MOBILE ? 160 : 320, pos = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) { pos[i * 3] = (rand() - 0.5) * 16; pos[i * 3 + 1] = (rand() - 0.5) * 10; pos[i * 3 + 2] = (rand() - 0.5) * 8 - 1; }
  const dg = new BufferGeometry(); dg.setAttribute('position', new Float32BufferAttribute(pos, 3));
  const dot = mk(64, 64), dc = dot.getContext('2d'), rg = dc.createRadialGradient(32, 32, 0, 32, 32, 32);
  rg.addColorStop(0, 'rgba(255,230,170,1)'); rg.addColorStop(0.35, 'rgba(240,190,90,0.5)'); rg.addColorStop(1, 'rgba(240,190,90,0)'); dc.fillStyle = rg; dc.fillRect(0, 0, 64, 64);
  dust = new Points(dg, new PointsMaterial({ size: 0.075, map: tex(dot), transparent: true, depthWrite: false, blending: AdditiveBlending, opacity: 0.85 }));
  scene.add(dust);
}
const pages = [], hinges = {};
let dust = null;

// --- The pose the scroll controls. GSAP tweens these numbers; the render loop reads them.
const S = { camX: 0.55, camY: 0.55, camZ: 4.4, lookX: 0.25, lookY: 0.45, rotX: 0.06, rotY: -0.42, rotZ: 0.02, open: 0, pages: 0, shift: 0, lift: 0, glow: 0.4 };
const look = new Vector3();

function poseBook() {
  book.rotation.set(S.rotX, S.rotY, S.rotZ);
  book.position.set(S.shift * (W / 2 + 0.05), S.lift, 0);
  if (hinges.cover) hinges.cover.rotation.y = -S.open * (Math.PI - 0.02);
  for (let i = 0; i < pages.length; i++) {
    const p = pages[i], f = MathUtils.clamp(S.pages - i, 0, 1), e = f * f * (3 - 2 * f);
    p.hinge.rotation.y = -e * (Math.PI - 0.03);
    p.hinge.position.z = MathUtils.lerp(p.zRight, p.zLeft, e);
    // A turning page bows in the middle of its turn.
    const bend = Math.sin(e * Math.PI) * 0.32;
    if (Math.abs(bend - p.last) > 0.002) {
      const a = p.geo.attributes.position, b = p.base;
      for (let k = 0; k < a.count; k++) { const x = b[k * 3]; a.array[k * 3 + 2] = bend * Math.sin(Math.PI * x / (W - 0.1)) * (1 - x / (W - 0.1) * 0.35); }
      a.needsUpdate = true; p.geo.computeVertexNormals(); p.last = bend;
    }
  }
}

// Layout: on wide screens the picture is shifted right of the text column; on phones it is shifted up, above the text,
// and the camera backs off so the whole book fits the narrow frame. The shift is a view offset, so every pose stays framed.
let fit = 1;
function layout() {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h;
  const wide = camera.aspect > 1.05 && !MOBILE;
  camera.setViewOffset(w, h, wide ? -w * 0.2 : 0, wide ? 0 : h * 0.13, w, h);
  camera.updateProjectionMatrix();
  fit = wide ? 1 : Math.min(2.1, Math.max(1, 1.3 / camera.aspect));
}

// Pointer tilt, damped.
const ptr = { x: 0, y: 0, tx: 0, ty: 0 };
if (!STILL) addEventListener('pointermove', e => { ptr.tx = e.clientX / innerWidth - 0.5; ptr.ty = e.clientY / innerHeight - 0.5; }, { passive: true });

let visible = true, t0 = performance.now(), last = t0;
function frame(now) {
  const t = (now - t0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (!STILL) {
    const k = 1 - Math.exp(-4 * dt); ptr.x += (ptr.tx - ptr.x) * k; ptr.y += (ptr.ty - ptr.y) * k;
    floater.position.y = Math.sin(t * 0.9) * 0.08;
    floater.rotation.set(Math.sin(t * 0.6) * 0.025 + ptr.y * 0.12, Math.sin(t * 0.45) * 0.035 + ptr.x * 0.18, Math.sin(t * 0.5) * 0.012);
    if (dust) { dust.rotation.y = t * 0.02; dust.position.y = (t * 0.06) % 2 - 1; }
  }
  poseBook();
  camera.position.set(S.camX * fit, S.camY, S.camZ * fit);
  camera.lookAt(look.set(S.lookX, S.lookY, 0));
  key.intensity = 2.1 + S.glow * 0.6;
  renderer.render(scene, camera);
}

// --- One master timeline, scrubbed by scroll. 10 units long; the text steps fade in and out on the same playhead.
function timeline() {
  const steps = [...story.querySelectorAll('.step')];
  const tl = gsap.timeline({ defaults: { ease: 'power2.inOut' }, paused: true });
  tl.to(S, { camX: 0, camY: 0.1, camZ: 10.2, lookX: 0, lookY: 0, rotX: -0.08, rotY: 0.22, rotZ: 0, duration: 2.5 }, 0)
    .to(S, { open: 1, rotX: -0.6, rotY: 0, shift: 1, camY: 1.3, camZ: 10.8, duration: 2 }, 2.5)
    .to(S, { pages: PAGES, duration: 3.6, ease: 'none' }, 4.5)
    .to(S, { camX: 0.6, camY: 1.5, camZ: 11.6, rotY: -0.08, duration: 3.6, ease: 'sine.inOut' }, 4.5)
    .to(S, { rotX: -0.42, rotY: -0.2, rotZ: 0.05, camX: 0, camY: 0.6, camZ: 12.2, lift: 0.15, glow: 1, duration: 1.9 }, 8.1);
  const show = (el, at, out) => { tl.fromTo(el, { autoAlpha: 0, y: 28 }, { autoAlpha: 1, y: 0, duration: 0.6, ease: 'power2.out' }, at);
    if (out !== undefined) tl.to(el, { autoAlpha: 0, y: -28, duration: 0.5, ease: 'power2.in' }, out); };
  tl.fromTo(steps[0], { autoAlpha: 1, y: 0 }, { autoAlpha: 0, y: -28, duration: 0.5, ease: 'power2.in', immediateRender: false }, 1.6);
  show(steps[1], 2.6, 4.3); show(steps[2], 4.8, 7.7); show(steps[3], 8.4);
  tl.set({}, {}, 10);
  return tl;
}

async function start() {
  await build();
  layout(); addEventListener('resize', () => { layout(); if (STILL) frame(performance.now()); });
  const dots = [...document.querySelectorAll('.rail i')], count = document.querySelector('.rail b');
  const tl = timeline();
  if (STILL) {   // reduced motion: the open book, at rest
    tl.progress(1); frame(performance.now());
  } else {
    gsap.set(story.querySelectorAll('.step:not(:first-child)'), { autoAlpha: 0 });
    const st = ScrollTrigger.create({
      trigger: story, start: 'top top', end: 'bottom bottom', scrub: 0.8, animation: tl,
      onUpdate: self => { const n = Math.min(3, Math.floor(self.progress * 4 + 0.08)); dots.forEach((d, i) => d.classList.toggle('on', i <= n)); if (count) count.textContent = `0${n + 1}`; },
    });
    // As the page below rises in, the stage fades back so dark melts into paper instead of ending on an edge.
    const dis = document.querySelector('.dissolve');
    if (dis) gsap.fromTo(story.querySelector('.stage3d'), { autoAlpha: 1, y: 0 }, { autoAlpha: 0, y: () => -innerHeight * 0.12, ease: 'none', immediateRender: false,
      scrollTrigger: { trigger: dis, start: 'top bottom', end: 'top 25%', scrub: true, invalidateOnRefresh: true } });
    // Pause rendering when the stage is off screen.
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; renderer.setAnimationLoop(visible ? frame : null); }).observe(story);
    renderer.setAnimationLoop(frame);
    // For checking a pose by hand: __pose(0.5) jumps the timeline to halfway.
    window.__pose = p => { st.disable(false); tl.progress(p); frame(performance.now()); };
  }
  document.documentElement.classList.add('ready3d');
}

start().catch(err => { console.error(err); document.documentElement.classList.remove('will3d', 'still3d'); });
