import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { EMOTIONS, VISEMES, blendEmotion, blendVisemes } from '../wall/js/expression.js';
import { paginate } from '../wall/js/speech.js';
import { locate, scanWindows } from '../wall/js/visitor.js';

const words = (text) => text.split(' ').map((w, i) => [w, i * .3, i * .3 + .25]);
const bin = readFileSync(new URL('../wall/assets/bust.bin', import.meta.url));
const header = JSON.parse(bin.subarray(4, 4 + bin.readUInt32LE(0)).toString());
const shapes = new Set(header.head.morphs.map((m) => m.name));

test('chaque forme utilisée existe dans la sculpture', () => {
  for (const pose of [...Object.values(EMOTIONS), ...Object.values(VISEMES)]) {
    for (const name in pose) assert.ok(shapes.has(name), name);
  }
});

test('jamais d’yeux écarquillés, ni de sourire sur la tristesse', () => {
  for (const pose of Object.values(EMOTIONS)) assert.ok(!Object.keys(pose).some((k) => k.startsWith('eyeWide')));
  for (const dim of ['tristesse', 'indignation', 'urgence']) assert.ok(!('mouthSmileLeft' in EMOTIONS[dim]));
});

test('le mélange d’émotions garde l’intensité demandée', () => {
  const one = blendEmotion({ chaleur: .3 }, 1, {}), same = blendEmotion({ chaleur: .9 }, 1, {});
  assert.deepEqual(one, same);
  assert.deepEqual(blendEmotion({}, 1, {}), {});
});

test('la bouche se ferme dans le silence et s’ouvre sur la voyelle', () => {
  const track = [[0, .1, 'PP'], [.1, .4, 'aa'], [1.2, 1.4, 'aa']];
  const at = (t) => { const m = {}; blendVisemes(track, t, 0, 1, m); return m; };
  assert.ok(at(.25).viseme_aa > .3);
  assert.ok((at(.25).viseme_PP || 0) < .05);
  assert.deepEqual(at(.8), {});
  assert.ok(at(1.16).viseme_aa > 0, 'la bouche anticipe le son');
});

test('les pages gardent tous les mots, dans l’ordre, sans mot seul à la fin', () => {
  const text = 'Le matin je prépare du pain mais quand la lumière arrive sur la table de la cuisine je m’arrête un moment pour regarder la rue et j’attends que le café soit chaud, puis je sors le chien et les voisins me saluent.';
  const pages = paginate(words(text)).map((p) => p.map((w) => w[0]).join(' '));
  assert.equal(pages.join(' '), text);
  assert.ok(pages.length > 1 && pages.every((p) => p.length < 95 && p.length > 14), pages.join(' | '));
});

test('le balayage couvre toute la largeur de l’image', () => {
  const [full, ...tiles] = scanWindows(1280, 720);
  assert.equal(full.w, 1280);
  assert.equal(tiles[0].x, 0);
  assert.equal(tiles.at(-1).x + tiles.at(-1).w, 1280);
  tiles.slice(1).forEach((t, i) => assert.ok(t.x < tiles[i].x + tiles[i].w - 150, 'recouvrement'));
});

test('regarder la caméra, c’est viser le haut de l’écran, où qu’on soit', () => {
  const front = Float32Array.from([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  const left = locate({ cx: 300, cy: 360, size: 100 }, front, 1280, 720, .5);
  assert.ok(left.x > 0, 'à gauche dans l’image = à droite face à l’écran');
  assert.ok(Math.abs(left.aimX) < 1e-6 && Math.abs(left.aimY - .5) < 1e-6);
  assert.ok(Math.abs(left.z - 1280 * .78 * .145 / 100) < 1e-9);
});
