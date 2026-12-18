import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/700.css';
import '@fontsource/barlow-condensed/800.css';
import '@fontsource/manrope/400.css';
import '@fontsource/manrope/600.css';
import '@fontsource/manrope/700.css';
import '@fontsource/manrope/800.css';
import './style.css';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];

const STAGE_MS = 5200;
const STEPS = [
  {
    tag: 'NIGHT',
    title: 'The city’s quiet.<br><em>We’re not.</em>',
    copy: 'It’s 1:47am. Hotline is still hot.',
    cam: { pos: [0, 1.75, 10.2], look: [0, 2.1, 0] },
  },
  {
    tag: 'PIZZA',
    title: '9" £8. 12" £10.<br><em>16" £14.</em>',
    copy: 'Hotline Mighty Meaty. Hot & Spicy. Caribbean Dream.',
    cam: { pos: [-3.8, 2.65, 5.0], look: [-1.35, 1.8, 0.15] },
  },
  {
    tag: 'KEBAB',
    title: 'Doner & chips.<br><em>£6.50.</em>',
    copy: 'Lamb doner, chicken shish, falafel. The Easton Special £12.50.',
    cam: { pos: [3.8, 2.75, 4.8], look: [1.55, 1.8, 0.15] },
  },
  {
    tag: '2AM',
    title: 'Open till 02:00.<br><em>Every night.</em>',
    copy: '72 Stapleton Road, BS5 0RB. Order like you mean it.',
    cam: { pos: [0, 2.95, 11.0], look: [0, 2.0, 0] },
  },
];

const state = {
  stage: -1,
  stageTime: 0,
  playing: true,
  pointerX: 0,
  pointerY: 0,
  targetPos: new THREE.Vector3(...STEPS[0].cam.pos),
  targetLook: new THREE.Vector3(...STEPS[0].cam.look),
  currentLook: new THREE.Vector3(...STEPS[0].cam.look),
};

let scene, camera, renderer, clock;
let pizzaSpin, pizzaRoot, kebabRoot, neonMaterial, steam = [], embers, blocks = [];
let windowLights = [], openSign;
let elapsedAll = 0;
let toastTimer;

function mulberry32(a) {
  return function () {
    let t = a += 0x6D2B79F5;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function makeCanvasTexture(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  draw(ctx, w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function neonTexture(text, sub) {
  return makeCanvasTexture(2048, 640, (ctx, w, h) => {
    ctx.clearRect(0, 0, w, h);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '800 292px "Barlow Condensed", Arial Narrow, sans-serif';
    ctx.shadowColor = '#ff2b1f';
    ctx.shadowBlur = 55;
    ctx.fillStyle = 'rgba(255, 72, 45, .95)';
    ctx.fillText(text, w / 2, 285);
    ctx.shadowBlur = 17;
    ctx.fillStyle = '#ffe8d4';
    ctx.fillText(text, w / 2, 285);
    if (sub) {
      ctx.shadowColor = '#f2c218';
      ctx.shadowBlur = 28;
      ctx.font = '700 66px "Barlow Condensed", Arial Narrow, sans-serif';
      ctx.fillStyle = '#ffe9a8';
      ctx.fillText(sub, w / 2, 515);
    }
  });
}

function labelTexture(text, bg, fg) {
  return makeCanvasTexture(1024, 512, (ctx, w, h) => {
    ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = fg;
    ctx.font = '800 220px "Barlow Condensed", Arial Narrow, sans-serif';
    ctx.fillText(text, w / 2, h / 2 - 20);
    ctx.font = '700 54px "Barlow Condensed", Arial Narrow, sans-serif';
    ctx.fillStyle = 'rgba(255,255,255,.8)';
    ctx.fillText('KEBAB · PIZZA', w / 2, h / 2 + 140);
  });
}

function radialSpriteTexture() {
  return makeCanvasTexture(128, 128, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2);
    g.addColorStop(0, 'rgba(255, 226, 190, .55)');
    g.addColorStop(0.35, 'rgba(255, 190, 130, .18)');
    g.addColorStop(1, 'rgba(255, 190, 130, 0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  });
}

function buildPizza() {
  const root = new THREE.Group();
  root.position.set(-1.45, 0, 0.1);

  // takeaway box
  const boxMat = new THREE.MeshStandardMaterial({ color: 0xb91f2a, roughness: 0.62, metalness: 0.05 });
  const box = new THREE.Mesh(new RoundedBoxGeometry(3.35, 0.22, 3.35, 5, 0.08), boxMat);
  box.position.y = 0.18; box.castShadow = true; box.receiveShadow = true;
  root.add(box);

  // dark board
  const board = new THREE.Mesh(
    new THREE.CylinderGeometry(1.72, 1.72, 0.08, 64),
    new THREE.MeshStandardMaterial({ color: 0x161b1e, roughness: 0.28, metalness: 0.65 })
  );
  board.position.y = 0.55; board.castShadow = true; board.receiveShadow = true;
  root.add(board);
  const boardRing = new THREE.Mesh(
    new THREE.TorusGeometry(1.67, 0.035, 12, 64),
    new THREE.MeshStandardMaterial({ color: 0x2a7a72, roughness: 0.25, metalness: 0.6, emissive: 0x0b3a35, emissiveIntensity: 0.8 })
  );
  boardRing.rotation.x = Math.PI / 2; boardRing.position.y = 0.6;
  root.add(boardRing);

  // floating pizza
  const spin = new THREE.Group();
  spin.position.y = 1.28;
  spin.rotation.x = -0.2;
  root.add(spin);

  const crustMat = new THREE.MeshStandardMaterial({ color: 0xc08140, roughness: 0.68 });
  const cheeseMat = new THREE.MeshStandardMaterial({ color: 0xefc767, roughness: 0.58 });
  const sauceMat = new THREE.MeshStandardMaterial({ color: 0xa73428, roughness: 0.55 });
  const pepperoniMat = new THREE.MeshStandardMaterial({ color: 0x9d2828, roughness: 0.5 });
  const basilMat = new THREE.MeshStandardMaterial({ color: 0x2f6a32, roughness: 0.65 });
  const mushroomMat = new THREE.MeshStandardMaterial({ color: 0xd9c69a, roughness: 0.8 });

  const dough = new THREE.Mesh(new THREE.CylinderGeometry(1.52, 1.43, 0.14, 64), crustMat);
  dough.position.y = -0.1; dough.castShadow = true; spin.add(dough);
  const sauce = new THREE.Mesh(new THREE.CylinderGeometry(1.39, 1.39, 0.035, 64), sauceMat);
  sauce.position.y = -0.005; spin.add(sauce);
  const cheese = new THREE.Mesh(new THREE.CylinderGeometry(1.28, 1.28, 0.05, 64), cheeseMat);
  cheese.position.y = 0.035; cheese.castShadow = true; spin.add(cheese);
  const crust = new THREE.Mesh(new THREE.TorusGeometry(1.48, 0.135, 18, 80), crustMat);
  crust.rotation.x = Math.PI / 2; crust.position.y = -0.02; crust.castShadow = true; spin.add(crust);

  const rand = mulberry32(1987);
  const pepperoniGeo = new THREE.CylinderGeometry(0.145, 0.145, 0.04, 18);
  const placed = [];
  for (let i = 0; i < 26; i++) {
    let x, z, ok = false, guard = 0;
    while (!ok && guard++ < 200) {
      const a = rand() * Math.PI * 2, r = Math.sqrt(rand()) * 1.04;
      x = Math.cos(a) * r; z = Math.sin(a) * r;
      ok = placed.every(p => Math.hypot(p[0] - x, p[1] - z) > 0.24);
    }
    if (!ok) continue;
    placed.push([x, z]);
    const pep = new THREE.Mesh(pepperoniGeo, pepperoniMat);
    pep.position.set(x, 0.082, z);
    pep.rotation.y = rand() * Math.PI;
    pep.castShadow = true;
    spin.add(pep);
  }
  // basil leaves
  const leafGeo = new THREE.SphereGeometry(0.075, 8, 6);
  for (let i = 0; i < 22; i++) {
    const a = rand() * Math.PI * 2, r = Math.sqrt(rand()) * 1.12;
    const leaf = new THREE.Mesh(leafGeo, basilMat);
    leaf.scale.set(1.5, 0.25, 0.75);
    leaf.position.set(Math.cos(a) * r, 0.09, Math.sin(a) * r);
    leaf.rotation.y = rand() * Math.PI;
    spin.add(leaf);
  }
  // mushrooms
  const mushGeo = new THREE.ConeGeometry(0.08, 0.09, 8);
  for (let i = 0; i < 18; i++) {
    const a = rand() * Math.PI * 2, r = Math.sqrt(rand()) * 1.05;
    const m = new THREE.Mesh(mushGeo, mushroomMat);
    m.position.set(Math.cos(a) * r, 0.105, Math.sin(a) * r);
    m.rotation.z = rand() * 0.6;
    spin.add(m);
  }
  // a couple of fresh basil sprigs on top
  for (let i = 0; i < 4; i++) {
    const a = rand() * Math.PI * 2, r = 0.3 + rand() * 0.5;
    const sprig = new THREE.Group();
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.26, 6), basilMat);
    stem.position.y = 0.12; sprig.add(stem);
    for (let j = 0; j < 3; j++) {
      const l = new THREE.Mesh(leafGeo, basilMat);
      l.scale.set(1.4, 0.2, 0.7);
      l.position.set((j - 1) * 0.12, 0.24, 0.02 * j);
      l.rotation.z = (j - 1) * 0.5;
      sprig.add(l);
    }
    sprig.position.set(Math.cos(a) * r, 0.09, Math.sin(a) * r);
    spin.add(sprig);
  }

  root.userData.spin = spin;
  return root;
}

function buildKebab() {
  const root = new THREE.Group();
  root.position.set(1.55, 0, 0.15);

  const plate = new THREE.Mesh(
    new THREE.CylinderGeometry(1.1, 1.1, 0.09, 48),
    new THREE.MeshStandardMaterial({ color: 0xe6ded0, roughness: 0.45, metalness: 0.05 })
  );
  plate.position.y = 0.24; plate.castShadow = true; plate.receiveShadow = true;
  root.add(plate);

  const bread = new THREE.Mesh(
    new THREE.CylinderGeometry(0.93, 0.93, 0.08, 40),
    new THREE.MeshStandardMaterial({ color: 0xd39a55, roughness: 0.8 })
  );
  bread.position.y = 0.33; bread.castShadow = true;
  root.add(bread);

  // flatbread char spots
  const spotMat = new THREE.MeshStandardMaterial({ color: 0x8a572d, roughness: 0.9 });
  for (let i = 0; i < 12; i++) {
    const a = i * 1.7, r = 0.15 + (i % 4) * 0.18;
    const spot = new THREE.Mesh(new THREE.CircleGeometry(0.08, 12), spotMat);
    spot.rotation.x = -Math.PI / 2;
    spot.position.set(Math.cos(a) * r, 0.375, Math.sin(a) * r);
    root.add(spot);
  }

  // skewer
  const metal = new THREE.MeshStandardMaterial({ color: 0xbfc5c8, roughness: 0.22, metalness: 0.95 });
  const skewer = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 3.2, 12), metal);
  skewer.position.y = 1.75; skewer.castShadow = true;
  root.add(skewer);
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.03, 10, 24), metal);
  handle.rotation.x = Math.PI / 2; handle.position.y = 3.3;
  root.add(handle);

  // meat stack
  const rand = mulberry32(2026);
  const meatColors = [0x8c2b1d, 0xa33b25, 0x6f2118, 0xb14a2b];
  const meatMats = meatColors.map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.62 }));
  const chunkGeo = new THREE.DodecahedronGeometry(0.24, 1);
  for (let i = 0; i < 21; i++) {
    const m = new THREE.Mesh(chunkGeo, meatMats[i % meatMats.length]);
    m.position.set((rand() - 0.5) * 0.17, 0.56 + i * 0.105, (rand() - 0.5) * 0.17);
    m.scale.set(1.25 + rand() * 0.35, 0.85 + rand() * 0.25, 1.05 + rand() * 0.35);
    m.rotation.set(rand() * 2.5, rand() * 2.5, rand() * 2.5);
    m.castShadow = true;
    root.add(m);
  }
  // charred edges
  const charMat = new THREE.MeshStandardMaterial({ color: 0x3b1711, roughness: 0.85 });
  for (let i = 0; i < 12; i++) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.03, 0.22), charMat);
    b.position.set((rand() - 0.5) * 0.48, 0.58 + i * 0.18, (rand() - 0.5) * 0.35);
    b.rotation.y = rand() * Math.PI;
    root.add(b);
  }
  // grilled tomato + onion at the top
  const tomato = new THREE.Mesh(
    new THREE.SphereGeometry(0.21, 18, 12),
    new THREE.MeshStandardMaterial({ color: 0xc72d22, roughness: 0.45 })
  );
  tomato.scale.y = 0.75; tomato.position.y = 2.82; tomato.castShadow = true;
  root.add(tomato);
  const onion = new THREE.Mesh(
    new THREE.CylinderGeometry(0.15, 0.19, 0.16, 18),
    new THREE.MeshStandardMaterial({ color: 0xe8c18d, roughness: 0.75 })
  );
  onion.position.y = 3.03; onion.castShadow = true;
  root.add(onion);

  // chips on the plate
  const chipMat = new THREE.MeshStandardMaterial({ color: 0xf0c35a, roughness: 0.75 });
  for (let i = 0; i < 20; i++) {
    const c = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.06, 0.34), chipMat);
    const a = rand() * Math.PI * 2, r = 0.55 + rand() * 0.25;
    c.position.set(Math.cos(a) * r, 0.45 + rand() * 0.05, Math.sin(a) * r);
    c.rotation.set(rand() * 0.5, rand() * Math.PI, rand() * 0.4);
    c.castShadow = true;
    root.add(c);
  }

  return root;
}

function buildBackground() {
  // storefront wall
  const wallMat = new THREE.MeshStandardMaterial({ color: 0x0e141a, roughness: 0.82, metalness: 0.1 });
  const wall = new THREE.Mesh(new RoundedBoxGeometry(16, 5.4, 0.6, 5, 0.1), wallMat);
  wall.position.set(0, 2.7, -6.2);
  wall.receiveShadow = true;
  scene.add(wall);

  // warm window
  const winMat = new THREE.MeshBasicMaterial({ color: 0xffb15d, transparent: true, opacity: 0.75, toneMapped: false });
  const win = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 2.5), winMat);
  win.position.set(-3.9, 2.25, -5.88);
  scene.add(win);
  windowLights.push(win);

  // mullions
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x1a0f0b, roughness: 0.8 });
  for (let i = -1; i <= 1; i++) {
    const mullion = new THREE.Mesh(new THREE.BoxGeometry(0.09, 2.55, 0.08), frameMat);
    mullion.position.set(-3.9 + i * 1.38, 2.25, -5.8);
    scene.add(mullion);
  }
  const transom = new THREE.Mesh(new THREE.BoxGeometry(4.3, 0.09, 0.08), frameMat);
  transom.position.set(-3.9, 2.25, -5.8);
  scene.add(transom);

  // door
  const door = new THREE.Mesh(new RoundedBoxGeometry(1.55, 2.8, 0.12, 3, 0.05), frameMat);
  door.position.set(3.4, 1.4, -5.82);
  scene.add(door);
  const doorGlass = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 1.5), new THREE.MeshBasicMaterial({ color: 0xffc37d, transparent: true, opacity: 0.28, toneMapped: false }));
  doorGlass.position.set(3.4, 1.75, -5.75);
  scene.add(doorGlass);

  // awning
  const awning = new THREE.Mesh(new RoundedBoxGeometry(10.5, 0.28, 1.15, 4, 0.06), new THREE.MeshStandardMaterial({ color: 0x8e1420, roughness: 0.6 }));
  awning.position.set(-1.1, 4.75, -5.65);
  awning.rotation.x = -0.08;
  scene.add(awning);

  // neon sign
  const neon = new THREE.Mesh(
    new THREE.PlaneGeometry(9.6, 2.9),
    new THREE.MeshBasicMaterial({ map: neonTexture('HOTLINE', 'KEBAB · PIZZA · OPEN TILL 02:00'), transparent: true, toneMapped: false, depthWrite: false })
  );
  neon.position.set(-0.3, 3.35, -5.55);
  scene.add(neon);
  neonMaterial = neon.material;

  // small OPEN sign in the window
  openSign = new THREE.Mesh(
    new THREE.PlaneGeometry(1.25, 0.48),
    new THREE.MeshBasicMaterial({ map: neonTexture('OPEN', ''), transparent: true, toneMapped: false, depthWrite: false })
  );
  openSign.position.set(-5.2, 1.55, -5.76);
  scene.add(openSign);

  // distant building blocks (the "TJS building blocks" language)
  const rand = mulberry32(22);
  const blockColors = [0x4c1c1a, 0x1c3b39, 0x3b2a18, 0x1c2933];
  for (let i = 0; i < 14; i++) {
    const size = 0.25 + rand() * 0.55;
    const geo = new THREE.BoxGeometry(size, size, size);
    const mat = new THREE.MeshStandardMaterial({
      color: blockColors[i % blockColors.length], roughness: 0.35, metalness: 0.45,
      transparent: true, opacity: 0.55,
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.set((rand() - 0.5) * 13, 1.4 + rand() * 4.6, -4.2 - rand() * 4.2);
    m.rotation.set(rand() * 2, rand() * 2, rand() * 2);
    scene.add(m);
    blocks.push({ mesh: m, speed: 0.1 + rand() * 0.35, baseY: m.position.y });
  }

  // star dust
  const starGeo = new THREE.BufferGeometry();
  const starCount = 420;
  const starPos = new Float32Array(starCount * 3);
  for (let i = 0; i < starCount; i++) {
    starPos[i * 3] = (rand() - 0.5) * 34;
    starPos[i * 3 + 1] = 1 + rand() * 16;
    starPos[i * 3 + 2] = -7 - rand() * 15;
  }
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
    color: 0xffd6a0, size: 0.025, transparent: true, opacity: 0.55,
    depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true,
  }));
  scene.add(stars);

  // steam sprites
  const steamTex = radialSpriteTexture();
  for (let i = 0; i < 18; i++) {
    const mat = new THREE.SpriteMaterial({
      map: steamTex, transparent: true, opacity: 0,
      depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const s = new THREE.Sprite(mat);
    const nearPizza = i % 2 === 0;
    s.position.set(nearPizza ? -1.4 : 1.55, 1.5 + rand() * 1.5, nearPizza ? 0.1 : 0.15);
    const base = s.position.clone();
    s.scale.setScalar(0.5 + rand() * 0.55);
    scene.add(s);
    steam.push({ sprite: s, base, phase: rand() * 2, rate: 0.22 + rand() * 0.18, size: s.scale.x });
  }
}

function buildScene() {
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x05080c);
  scene.fog = new THREE.FogExp2(0x05080c, 0.023);

  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  $('#scene-wrap').appendChild(renderer.domElement);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 100);
  camera.position.set(...STEPS[0].cam.pos);
  camera.lookAt(...STEPS[0].cam.look);

  // floor
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(44, 44),
    new THREE.MeshStandardMaterial({ color: 0x0b1116, roughness: 0.3, metalness: 0.65, envMapIntensity: 0.7 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // circular stage
  const stage = new THREE.Mesh(
    new THREE.CylinderGeometry(4.3, 4.3, 0.18, 64),
    new THREE.MeshStandardMaterial({ color: 0x10181f, roughness: 0.3, metalness: 0.7 })
  );
  stage.position.y = 0.08;
  stage.receiveShadow = true;
  scene.add(stage);
  const stageRing = new THREE.Mesh(
    new THREE.TorusGeometry(4.25, 0.045, 12, 120),
    new THREE.MeshStandardMaterial({ color: 0x2a7a72, roughness: 0.25, metalness: 0.7, emissive: 0x0e4b45, emissiveIntensity: 1.2 })
  );
  stageRing.rotation.x = Math.PI / 2;
  stageRing.position.y = 0.2;
  scene.add(stageRing);

  // subtle grid
  const grid = new THREE.GridHelper(36, 36, 0x1f5d58, 0x122e2d);
  grid.position.y = 0.16;
  grid.material.transparent = true;
  grid.material.opacity = 0.22;
  scene.add(grid);

  buildBackground();
  pizzaRoot = buildPizza();
  kebabRoot = buildKebab();
  scene.add(pizzaRoot);
  scene.add(kebabRoot);
  pizzaSpin = pizzaRoot.userData.spin;

  // lights
  scene.add(new THREE.HemisphereLight(0x8fc7ff, 0x1a0b08, 1.7));
  scene.add(new THREE.AmbientLight(0xffe7cc, 0.35));

  const key = new THREE.SpotLight(0xff3b2f, 520, 40, 0.62, 0.65, 1.5);
  key.position.set(-6.2, 8.5, 6.6);
  key.target.position.set(-1.4, 1.5, 0.1);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -0.0006;
  scene.add(key); scene.add(key.target);

  const warm = new THREE.SpotLight(0xffb24a, 470, 35, 0.6, 0.7, 1.5);
  warm.position.set(6.4, 7.4, 5.6);
  warm.target.position.set(1.55, 1.5, 0.1);
  warm.castShadow = true;
  warm.shadow.mapSize.set(1024, 1024);
  warm.shadow.bias = -0.0006;
  scene.add(warm); scene.add(warm.target);

  const fill = new THREE.PointLight(0x4fe0d2, 90, 18, 2);
  fill.position.set(0, 6.5, 2.5);
  scene.add(fill);

  const neonLeft = new THREE.PointLight(0xff3024, 90, 16, 2);
  neonLeft.position.set(-4.8, 3.4, -4.2);
  scene.add(neonLeft);

  const neonRight = new THREE.PointLight(0xffb12a, 90, 16, 2);
  neonRight.position.set(4.8, 3.4, -4.2);
  scene.add(neonRight);

  // floating embers
  const emberGeo = new THREE.BufferGeometry();
  const count = 150;
  const pos = new Float32Array(count * 3);
  const rand = mulberry32(8);
  for (let i = 0; i < count; i++) {
    pos[i * 3] = (rand() - 0.5) * 12;
    pos[i * 3 + 1] = 0.8 + rand() * 5;
    pos[i * 3 + 2] = (rand() - 0.5) * 8;
  }
  emberGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  embers = new THREE.Points(emberGeo, new THREE.PointsMaterial({
    color: 0xffa24d, size: 0.03, transparent: true, opacity: 0.65,
    depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  scene.add(embers);

  clock = new THREE.Clock();
  setupUI();
  setStage(0);
  animate();
}

function setupUI() {
  $('#playBtn').addEventListener('click', () => restartAd());
  $('#replayBtn').addEventListener('click', () => restartAd());
  $$('.step').forEach(btn => {
    btn.addEventListener('click', () => {
      const i = Number(btn.dataset.step);
      setStage(i);
      state.stageTime = 0;
      state.playing = true;
      updateStageUI(i);
    });
  });

  const wrap = $('#scene-wrap');
  wrap.addEventListener('pointerdown', (e) => {
    if (e.target.closest('button, a')) return;
    wrap.classList.add('is-dragging');
    wrap.setPointerCapture?.(e.pointerId);
  });
  wrap.addEventListener('pointerup', (e) => {
    wrap.classList.remove('is-dragging');
  });
  wrap.addEventListener('pointermove', (e) => {
    const x = e.clientX / window.innerWidth - 0.5;
    const y = e.clientY / window.innerHeight - 0.5;
    state.pointerX = x;
    state.pointerY = y;
  });
  wrap.addEventListener('pointerleave', () => {
    state.pointerX = 0; state.pointerY = 0;
  });

  window.addEventListener('resize', onResize);
}

function onResize() {
  if (!camera || !renderer) return;
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
}

function updateStageUI(i) {
  const s = STEPS[i];
  $('#stepCount').textContent = `0${i + 1} / 04`;
  $('#stepTag').textContent = s.tag;
  $('#stageTitle').innerHTML = s.title;
  $('#stageCopy').textContent = s.copy;
  $$('.step').forEach((btn, idx) => btn.classList.toggle('is-active', idx === i));
  state.targetPos.set(...s.cam.pos);
  state.targetLook.set(...s.cam.look);
}

function setStage(i) {
  const next = ((i % STEPS.length) + STEPS.length) % STEPS.length;
  if (next === state.stage) return;
  state.stage = next;
  updateStageUI(next);
}

function restartAd() {
  state.stageTime = 0;
  state.playing = true;
  setStage(0);
  flash('ADVERT REPLAYED');
}

function flash(msg) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('is-on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('is-on'), 1600);
}

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  elapsedAll += dt;
  state.stageTime += dt;

  if (state.stageTime >= STAGE_MS / 1000) {
    state.stageTime = 0;
    setStage(state.stage + 1);
  }
  const progress = Math.min(1, state.stageTime / (STAGE_MS / 1000));
  const bar = $('#stageProgress');
  if (bar) bar.style.width = `${progress * 100}%`;

  // camera glide
  const k = 1 - Math.exp(-dt * 1.9);
  camera.position.lerp(state.targetPos, k);
  state.currentLook.lerp(state.targetLook, k);
  camera.position.x += state.pointerX * 0.55 * dt * 4;
  camera.position.y += -state.pointerY * 0.35 * dt * 4;
  camera.lookAt(state.currentLook);

  // food motion
  if (pizzaSpin) {
    pizzaSpin.rotation.y += dt * 0.38;
    pizzaSpin.position.y = 1.28 + Math.sin(elapsedAll * 1.4) * 0.035;
  }
  if (kebabRoot) {
    kebabRoot.rotation.y += dt * 0.24;
  }
  // neon flicker
  if (neonMaterial) {
    const f = 0.93 + Math.sin(elapsedAll * 13.0) * 0.035 + Math.sin(elapsedAll * 3.7) * 0.025;
    neonMaterial.opacity = f;
  }
  // floating blocks
  blocks.forEach((b, i) => {
    b.mesh.rotation.x += dt * b.speed;
    b.mesh.rotation.y += dt * b.speed * 0.7;
    b.mesh.position.y = b.baseY + Math.sin(elapsedAll * 0.6 + i) * 0.16;
  });
  // embers drift
  if (embers) {
    embers.rotation.y += dt * 0.02;
    embers.position.y = Math.sin(elapsedAll * 0.25) * 0.1;
  }
  // steam
  steam.forEach((s, i) => {
    const t = (elapsedAll * s.rate + s.phase) % 1;
    s.sprite.position.y = s.base.y + t * 1.85;
    s.sprite.position.x = s.base.x + Math.sin(elapsedAll * 0.7 + i) * 0.12;
    s.sprite.material.opacity = Math.sin(t * Math.PI) * 0.22;
    s.sprite.scale.setScalar(s.size * (0.8 + t * 0.8));
  });

  renderer.render(scene, camera);
}

async function boot() {
  try {
    await Promise.all([
      document.fonts.load('800 200px "Barlow Condensed"'),
      document.fonts.load('700 100px "Barlow Condensed"'),
      document.fonts.load('400 16px Manrope'),
      document.fonts.load('700 16px Manrope'),
    ]);
    await document.fonts.ready;
  } catch (e) {
    // Fonts are local; a failure here is non-fatal.
  }
  buildScene();
  requestAnimationFrame(() => {
    document.body.classList.add('is-ready');
  });
  // pause-ish on hidden tab
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) state.playing = false;
    else { clock.getDelta(); state.playing = true; }
  });
}

boot();
