// Lit wall/assets/bust.bin et prépare les géométries partagées par tous les bustes.
import * as THREE from 'three';

const TYPES = { float32: Float32Array, uint16: Uint16Array, int16: Int16Array, uint8: Uint8Array };

export function computeNormals(position, index, out) {
  out.fill(0);
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i] * 3, b = index[i + 1] * 3, c = index[i + 2] * 3;
    const ux = position[b] - position[a], uy = position[b + 1] - position[a + 1], uz = position[b + 2] - position[a + 2];
    const vx = position[c] - position[a], vy = position[c + 1] - position[a + 1], vz = position[c + 2] - position[a + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    for (const k of [a, b, c]) { out[k] += nx; out[k + 1] += ny; out[k + 2] += nz; }
  }
  for (let i = 0; i < out.length; i += 3) {
    const l = Math.hypot(out[i], out[i + 1], out[i + 2]) || 1;
    out[i] /= l; out[i + 1] /= l; out[i + 2] /= l;
  }
  return out;
}

function buildGeometry(ref, read, bakeIdentity = false) {
  const position = read(ref.position), index = read(ref.index);
  const normal = computeNormals(position, index, new Float32Array(position.length));
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  for (const [name, attribute] of Object.entries(ref.attributes)) {
    geometry.setAttribute(name, new THREE.BufferAttribute(read(attribute), 1, true));
  }

  const names = [], positions = [], normals = [], identity = {};
  const moved = new Float32Array(position.length), movedNormal = new Float32Array(position.length);
  for (const morph of ref.morphs) {
    const ids = read(morph.index), delta = read(morph.delta);
    if (bakeIdentity && (morph.name.startsWith('id_') || morph.name === 'collapse')) {
      identity[morph.name.replace('id_', '')] = { ids, delta, scale: morph.scale };
      continue;
    }
    const dp = new Float32Array(position.length);
    for (let i = 0; i < ids.length; i++) {
      for (let k = 0; k < 3; k++) dp[ids[i] * 3 + k] = delta[i * 3 + k] * morph.scale;
    }
    for (let i = 0; i < position.length; i++) moved[i] = position[i] + dp[i];
    computeNormals(moved, index, movedNormal);
    const dn = new Float32Array(position.length);
    for (let i = 0; i < position.length; i++) dn[i] = movedNormal[i] - normal[i];
    names.push(morph.name);
    positions.push(new THREE.BufferAttribute(dp, 3));
    normals.push(new THREE.BufferAttribute(dn, 3));
  }
  if (positions.length) {
    geometry.morphAttributes.position = positions;
    geometry.morphAttributes.normal = normals;
    geometry.morphTargetsRelative = true;
  }
  geometry.userData.identity = identity;
  geometry.userData.targets = Object.fromEntries(names.map((name, i) => [name, i]));
  return geometry;
}

export async function loadSculpture(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} : ${response.status}. Lancez « python -m src.wall sculpt ».`);
  const buffer = await response.arrayBuffer();
  const headerLength = new DataView(buffer).getUint32(0, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, headerLength)));
  const base = 4 + headerLength;
  const read = (ref) => new TYPES[ref.type](buffer, base + ref.offset, ref.length);

  const hair = {};
  for (const [name, ref] of Object.entries(header.hair)) hair[name] = buildGeometry(ref, read, true);
  return {
    eye: header.eye,
    eyeFields: header.eyeFields,
    center: header.center,
    top: header.top,
    nose: header.nose,
    bottom: header.bottom,
    chin: header.chin,
    head: buildGeometry(header.head, read, true),
    teeth: buildGeometry(header.teeth, read),
    tongue: buildGeometry(header.tongue, read),
    hair,
  };
}

// Une personne = une petite texture (décalage + normale par sommet), calculée une fois.
const WIDTH = 256;
export class IdentityBake {
  constructor(geometry) {
    this.geometry = geometry;
    this.count = geometry.attributes.position.count;
    this.rows = Math.ceil(this.count / WIDTH);
    this.data = new Float32Array(WIDTH * this.rows * 2 * 4);
    this.texture = new THREE.DataTexture(this.data, WIDTH, this.rows * 2, THREE.RGBAFormat, THREE.FloatType);
    this.moved = new Float32Array(this.count * 3);
    this.normal = new Float32Array(this.count * 3);
    this.uniforms = { uIdentity: { value: this.texture }, uIdentityRows: { value: this.rows } };
  }

  update(traits) {
    const { position, normal } = this.geometry.attributes, { identity } = this.geometry.userData;
    const base = position.array, rest = normal.array, moved = this.moved, out = this.data;
    moved.set(base);
    for (const name in identity) {
      const amount = traits[name];
      if (!amount) continue;
      const { ids, delta, scale } = identity[name], k = amount * scale;
      for (let i = 0, j = 0; i < ids.length; i++, j += 3) {
        const v = ids[i] * 3;
        moved[v] += delta[j] * k; moved[v + 1] += delta[j + 1] * k; moved[v + 2] += delta[j + 2] * k;
      }
    }
    computeNormals(moved, this.geometry.index.array, this.normal);
    const shift = WIDTH * this.rows * 4;
    for (let i = 0; i < this.count; i++) for (let k = 0; k < 3; k++) {
      out[i * 4 + k] = moved[i * 3 + k] - base[i * 3 + k];
      out[shift + i * 4 + k] = this.normal[i * 3 + k] - rest[i * 3 + k];
    }
    this.texture.needsUpdate = true;
  }

  dispose() { this.texture.dispose(); }
}
