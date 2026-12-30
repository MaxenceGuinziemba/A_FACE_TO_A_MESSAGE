import * as THREE from 'three';
import { AGES, Bust } from './bust.js';
import { Director } from './director.js';
import { loadSculpture } from './sculpture.js';
import { Speech } from './speech.js';
import { createStage, fitStage } from './stage.js';
import { Visitors } from './visitor.js';

const params = new URLSearchParams(location.search);
const kiosk = params.has('kiosk');
const $ = (id) => document.getElementById(id);
const ui = { root: document.body, enter: $('enter'), caption: $('caption'), hint: $('hint'), status: $('status'), debug: $('debug'), eye: $('eye') };

const quality = { shadows: params.get('ombres') !== 'non', shadowSize: 4096 };
let pixelRatio = Math.min(devicePixelRatio, 2);
let stage, busts, director, layout;
const visitors = new Visitors();
const speech = new Speech(ui.caption);

async function loadMessages() {
  const response = await fetch('content/messages.json');
  if (!response.ok) throw new Error('Aucun témoignage. Lancez « python -m src.wall voices ».');
  return response.json();
}

function place() {
  layout = fitStage(stage, innerWidth, innerHeight, pixelRatio, Number(params.get('rangs')) || 0);
  if (director) director.halfWidth = stage.bounds.width / 2;
  return layout;
}

function assignSlots() {
  // Une légère irrégularité : un groupe debout, pas une vitrine.
  busts.forEach((bust, i) => {
    const slot = layout.slots[i];
    const wobble = (n) => (Math.sin((i + 1) * 12.9898 * n) * 43758.5453 % 1) * .5;
    bust.slot.set(slot.x + wobble(1) * .025, slot.y + wobble(2) * .03, slot.z + wobble(3) * .04);
  });
}

function placeCaption(bust) {
  const x = (bust.slot.x / (stage.bounds.width / 2) * .5 + .5) * innerWidth;
  const half = ui.caption.offsetWidth / 2, margin = innerWidth * .03;
  ui.caption.style.setProperty('--x', `${Math.round(THREE.MathUtils.clamp(x, half + margin, innerWidth - half - margin))}px`);
}

const raycaster = new THREE.Raycaster();
const ndc = new THREE.Vector2();
const ground = new THREE.Vector3();
function toScene(event) {
  ndc.set(event.clientX / innerWidth * 2 - 1, 1 - event.clientY / innerHeight * 2);
  raycaster.setFromCamera(ndc, stage.camera);
  return raycaster.ray.at(-raycaster.ray.origin.z / raycaster.ray.direction.z, ground);
}
const sphere = new THREE.Sphere();
function bustUnder(event) {
  toScene(event);
  let best = null, depth = Infinity;
  for (const bust of busts) {
    sphere.center.copy(bust.group.position).y += .045;
    sphere.radius = .125;
    const hit = raycaster.ray.intersectSphere(sphere, ground);
    if (hit && -hit.z < depth) { depth = -hit.z; best = bust; }
  }
  return best;
}

function listen() {
  const canvas = stage.renderer.domElement;
  addEventListener('pointermove', (e) => {
    const p = toScene(e);
    visitors.movePointer(p.x, p.y, director.time);
    canvas.style.cursor = bustUnder(e) ? 'pointer' : 'default';
  });
  canvas.addEventListener('pointerdown', (e) => {
    const p = toScene(e);
    visitors.movePointer(p.x, p.y, director.time);
    director.selected = -1;
    const bust = bustUnder(e);
    if (bust) director.speak(bust);
    else director.silence();
  });
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  addEventListener('keydown', (e) => {
    if (ui.enter.open || e.ctrlKey || e.metaKey || e.altKey) return;
    const move = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: layout.columns, ArrowUp: -layout.columns }[e.key];
    if (move) {
      e.preventDefault();
      director.selected = (Math.max(0, director.selected) + (director.selected < 0 ? 0 : move) + busts.length) % busts.length;
      const { x, y } = busts[director.selected].slot;
      visitors.movePointer(x, y, director.time);
    } else if ((e.key === 'Enter' || e.key === ' ') && director.selected >= 0) director.speak(busts[director.selected]);
    else if (e.key === 'Escape') director.silence();
    else if (e.key === 'f') document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
    else if (e.key === 'c') visitors.camera ? visitors.stopCamera() : openCamera();
    else if (e.key === 'd') ui.debug.hidden = !ui.debug.hidden;
  });
  let resizing;
  addEventListener('resize', () => {
    clearTimeout(resizing);
    resizing = setTimeout(() => { const n = busts.length; place(); if (layout.slots.length === n) assignSlots(); else populate(); }, 150);
  });
}

let sculpture, messages;
function populate() {
  director?.silence();
  busts?.forEach((b) => { stage.scene.remove(b.group); b.dispose(); });
  // Autant de trentenaires que de cinquantenaires, mêlés au hasard.
  const ages = layout.slots.map((_, i) => AGES[i % 2]);
  for (let i = ages.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [ages[i], ages[j]] = [ages[j], ages[i]]; }
  busts = layout.slots.map((_, i) => new Bust(sculpture, i, ages[i]));
  assignSlots();
  busts.forEach((b) => stage.scene.add(b.group));
  director = new Director({
    busts, messages, speech, visitors,
    onSpeak: (bust) => {
      ui.root.dataset.state = 'speaking';
      requestAnimationFrame(() => placeCaption(bust));
    },
    onSilence: () => { ui.root.dataset.state = 'open'; },
  });
  director.halfWidth = stage.bounds.width / 2;
}

function say(text, seconds = 6) {
  ui.status.textContent = text;
  clearTimeout(say.timer);
  if (seconds) say.timer = setTimeout(() => { ui.status.textContent = ''; }, seconds * 1000);
}

async function openCamera() {
  // Largeur réelle de l'écran en mètres : elle relie le visiteur à la scène.
  const width = Number(params.get('largeur')) || (innerWidth / innerHeight > 2.6 ? 4 : .34);
  try {
    say('La caméra s’ouvre…', 0);
    await visitors.startCamera(width, () => stage.bounds, params.get('suivi') === 'cpu' ? 'CPU' : 'GPU');
    say('');
  } catch (error) {
    console.error(error);
    const reason = { NotAllowedError: 'La caméra n’est pas autorisée.', NotFoundError: 'Aucune caméra trouvée.', NotReadableError: 'La caméra est utilisée par une autre application.' }[error.name]
      || 'Le suivi du visage n’a pas pu démarrer.';
    say(`${reason} Vous pouvez toucher un visage pour l’écouter.`, 8);
  }
}

async function open(withCamera) {
  ui.enter.close();
  ui.root.dataset.state = 'open';
  await speech.unlock();
  if (withCamera) await openCamera();
}

// Si la machine peine, on baisse la définition avant de sacrifier les ombres.
let slow = 0, frames = 0, spent = 0, fps = 0;
function watchSpeed(dt) {
  frames++; spent += dt;
  if (spent < 1) return;
  fps = frames / spent; frames = 0; spent = 0;
  if (document.hidden || params.has('fixe')) return;
  slow = fps < 40 ? slow + 1 : 0;
  if (slow < 3) return;
  slow = 0;
  if (pixelRatio > .75) { pixelRatio = Math.max(.75, pixelRatio * .8); place(); }
  else if (stage.renderer.shadowMap.enabled) {
    stage.renderer.shadowMap.enabled = false;
    stage.key.castShadow = false;
  }
}

// Un témoin discret dit si la caméra voit quelqu'un (absent en mode installation).
function showCamera() {
  const state = kiosk || !visitors.camera ? '' : visitors.people.length ? 'seen' : 'searching';
  if (ui.eye.dataset.state === state) return;
  ui.eye.dataset.state = state;
  ui.eye.textContent = { seen: 'Les visages vous voient', searching: 'Les visages vous cherchent' }[state] || '';
}

let before = 0, tick = 0;
function frame(now) {
  const dt = Math.min(.1, (now - before) / 1000 || .016);
  watchSpeed((now - before) / 1000);
  before = now;
  director.update(dt);
  ui.root.classList.toggle('visited', visitors.current(director.time).length > 0);
  if (director.speaker) placeCaption(director.speaker);
  // Les ombres bougent lentement : une image sur deux suffit.
  stage.renderer.shadowMap.needsUpdate = (tick++ & 1) === 0;
  stage.renderer.render(stage.scene, stage.camera);
  showCamera();
  if (!ui.debug.hidden) {
    const { speaker } = director;
    ui.debug.textContent = [
      `${fps.toFixed(0)} images/s, définition ${pixelRatio.toFixed(2)}, ${busts.length} bustes`,
      `caméra : ${visitors.camera ? `${visitors.people.length} visage(s), suivi ${visitors.device}` : 'coupée'}`,
      speaker ? `${speaker.message.id}, ${speaker.message.voice}, ${JSON.stringify(speaker.message.mood)}` : 'silence',
    ].join('\n');
  }
}

async function main() {
  stage = createStage($('scene'), quality);
  [sculpture, messages] = await Promise.all([loadSculpture('assets/bust.bin'), loadMessages()]);
  place();
  populate();
  listen();
  $('with-camera').addEventListener('click', () => open(true));
  $('without-camera').addEventListener('click', () => open(false));
  ui.enter.addEventListener('cancel', (e) => { e.preventDefault(); open(false); });
  stage.renderer.setAnimationLoop(frame);
  ui.root.dataset.state = 'closed';
  if (kiosk) open(params.get('kiosk') !== 'sans-camera');
  else ui.enter.showModal();
  window.wall = { get director() { return director; }, get busts() { return busts; }, speech, visitors, stage };
  window.ready = true;
}

main().catch((error) => {
  console.error(error);
  ui.root.dataset.state = 'error';
  say(/WebGL/i.test(error.message) ? 'Ce navigateur ne peut pas afficher la 3D (WebGL 2 indisponible).' : error.message, 0);
});
