// Grain de peau : une texture répétable calculée au démarrage (relief + pente).
// Ses versions réduites évitent tout scintillement quand le visage est petit.
import * as THREE from 'three';

const SIZE = 512;

function random(seed) {
  let s = seed;
  return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;
}

export function skinHeight(size = SIZE) {
  const height = new Float32Array(size * size), next = random(77);
  // Bruit de valeurs périodique, en plusieurs tailles.
  const noise = (cells, amount) => {
    const grid = Float32Array.from({ length: cells * cells }, () => next() - .5);
    const at = (x, y) => grid[((y + cells) % cells) * cells + ((x + cells) % cells)];
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const u = x / size * cells, v = y / size * cells, i = Math.floor(u), j = Math.floor(v);
      const a = (u - i) ** 2 * (3 - 2 * (u - i)), b = (v - j) ** 2 * (3 - 2 * (v - j));
      height[y * size + x] += amount * ((at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b);
    }
  };
  noise(9, .9); noise(19, .8); noise(41, .55); noise(90, .3);
  // Pores : petits creux doux, de tailles et de profondeurs inégales.
  for (let k = 0; k < 2600; k++) {
    const cx = next() * size, cy = next() * size, r = 2 + next() * 3.4, depth = .25 + next() * .5;
    const reach = Math.ceil(r * 2.2);
    for (let dy = -reach; dy <= reach; dy++) for (let dx = -reach; dx <= reach; dx++) {
      const x = (Math.floor(cx) + dx + size) % size, y = (Math.floor(cy) + dy + size) % size;
      height[y * size + x] -= depth * Math.exp(-(dx * dx + dy * dy) / (r * r));
    }
  }
  return height;
}

export function skinTexture() {
  const height = skinHeight(), data = new Uint8Array(SIZE * SIZE * 4);
  const at = (x, y) => height[((y + SIZE) % SIZE) * SIZE + ((x + SIZE) % SIZE)];
  const byte = (v) => Math.max(0, Math.min(255, Math.round(v * 127 + 128)));
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    const i = (y * SIZE + x) * 4;
    data[i] = byte((at(x + 1, y) - at(x - 1, y)) * 2.4);
    data[i + 1] = byte((at(x, y + 1) - at(x, y - 1)) * 2.4);
    data[i + 2] = byte(at(x, y) * .55);
    data[i + 3] = 255;
  }
  const texture = new THREE.DataTexture(data, SIZE, SIZE);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}
