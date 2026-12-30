// Un buste : une identité tirée du témoignage, un regard, une respiration.
import * as THREE from 'three';
import { clayMaterial, eyeMaterial, headRotation, neckUniforms, shadowMaterial } from './clay.js';
import { blendEmotion } from './expression.js';
import { IdentityBake } from './sculpture.js';

const HAIR_BY_VOICE = {
  female: ['carre', 'chignon', 'haut', 'boucles', 'carre', 'rond', 'court', 'meche'],
  male: ['court', 'meche', 'court', 'boucles', 'chauve', 'court'],
};

export function seededRandom(text) {
  let h = 2166136261;
  for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => {
    h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909);
    return ((h ^= h >>> 16) >>> 0) / 4294967296;
  };
}

// Teintes d'iris, tirées au sort sans lien avec le message.
const IRIS = [[.082, .050, .033], [.062, .039, .028], [.108, .070, .044], [.098, .078, .052], [.092, .096, .080], [.086, .104, .118]];

// Deux âges : la trentaine, et la cinquantaine-soixantaine.
export const AGES = ['trentaine', 'cinquantaine'];

// L'identité dépend de l'identifiant et de la voix, jamais de l'émotion.
export function makeIdentity(id, voice, group = null) {
  const random = seededRandom(id);
  for (let i = 0; i < 4; i++) random();
  const spread = () => (random() + random() + random() - 1.5) / 1.5;
  const male = voice === 'male';
  const older = group ? group === 'cinquantaine' : random() < .5;
  const age = older ? .80 + random() * .45 : random() * .12;
  const traits = {
    faceWide: spread() * .9 + (male ? .2 : 0), faceLong: spread() * .9 + (male ? .3 : 0),
    jawWide: spread() * .6 + (male ? .8 : -.1), chinStrong: spread() * .55 + (male ? .5 : -.05),
    cheekbones: spread() * .8 + .3, cheekFull: spread() * .8 + (older ? -.15 : .15),
    browRidge: spread() * .4 + (male ? .75 : 0), eyesDeep: spread() * .5 + (male ? .2 : 0), eyesWide: spread() * .8,
    noseLong: spread() * .95 + (male ? .35 : 0) + (older ? .3 : 0), noseWide: spread() * 1.1 + (male ? .3 : .05),
    noseBridge: spread() * 1.0 + (male ? .2 : 0), noseUp: spread() * .9 - (older ? .3 : 0),
    lipsFull: spread() * .8 + (male ? -.15 : .15), mouthWide: spread() * .9 + (male ? .3 : .1),
    skullTall: spread() * .8, skullBack: spread(), earsBig: random() * .7 + (older ? .5 : 0), neckThick: spread() * .4 + (male ? 1 : 0),
    age, handA: spread(), handB: spread(), handC: spread(),
  };
  const styles = [...(HAIR_BY_VOICE[voice] || HAIR_BY_VOICE.female), ...(male && older ? ['chauve', 'court'] : [])];
  const hair = styles[Math.floor(random() * styles.length)];
  traits.crop = hair === 'chauve' ? 0 : ['court', 'chignon', 'haut'].includes(hair) ? 1 : .45;
  return {
    traits, hair, age: older ? AGES[1] : AGES[0], iris: IRIS[Math.floor(random() * IRIS.length)],
    seed: random() * 40, lid: .04 + random() * .05 + (older ? .05 : 0), tilt: spread() * .045,
    scale: 1 + spread() * .03 + (male ? .03 : 0),
  };
}

const clamp = THREE.MathUtils.clamp;
const damp = THREE.MathUtils.damp;
const tmp = new THREE.Vector3();
const euler = new THREE.Euler();

export class Bust {
  constructor(sculpture, index, group = null) {
    this.ageGroup = group;
    this.sculpture = sculpture;
    this.index = index;
    // body recentre le modèle : l'échelle et la respiration partent du milieu du buste.
    this.group = new THREE.Group();
    this.body = new THREE.Group();
    this.middle = (sculpture.bottom + sculpture.top) / 2;
    this.body.position.y = -this.middle;
    this.group.add(this.body);
    this.shared = {
      ...neckUniforms(sculpture),
      uCrop: { value: 1 }, uLids: { value: 0 }, uAge: { value: 0 }, uGrain: { value: .3 }, uAwake: { value: 0 },
      uIris: { value: new THREE.Vector3() }, uFace: { value: new THREE.Vector3(sculpture.nose[1], sculpture.chin, sculpture.nose[2]) },
      uEye: { value: new THREE.Vector4(...sculpture.eye.center, sculpture.eye.radius) }, uPresence: { value: 0 }, uWarmth: { value: .4 }, uSeed: { value: 0 },
    };
    const add = (geometry, kind) => {
      const bake = kind === 'mouth' ? null : new IdentityBake(geometry);
      const uniforms = { ...this.shared, ...bake?.uniforms };
      const mesh = new THREE.Mesh(geometry, clayMaterial(kind, uniforms));
      if (bake) {
        mesh.customDepthMaterial = shadowMaterial(uniforms);
        mesh.castShadow = mesh.receiveShadow = true;
      }
      mesh.userData.bake = bake;
      mesh.frustumCulled = false;
      this.body.add(mesh);
      return mesh;
    };
    this.head = add(sculpture.head, 'head');
    this.teeth = add(sculpture.teeth, 'mouth');
    this.tongue = add(sculpture.tongue, 'mouth');
    this.hair = Object.fromEntries(Object.entries(sculpture.hair).map(([k, g]) => {
      const mesh = add(g, 'hair');
      mesh.visible = false;
      return [k, mesh];
    }));

    // Les yeux tournent réellement dans leurs orbites.
    this.skull = new THREE.Group();
    this.skull.position.copy(this.shared.uPivot.value);
    this.body.add(this.skull);
    const sphere = Bust.sphere ||= new THREE.SphereGeometry(1, 48, 32).rotateX(Math.PI / 2);
    this.eyes = [1, -1].map((side) => {
      const eye = new THREE.Mesh(sphere, eyeMaterial(this.shared));
      eye.scale.setScalar(sculpture.eye.radius);
      eye.userData.side = side;
      eye.receiveShadow = true;
      this.skull.add(eye);
      return eye;
    });

    this.traits = {};
    this.values = {};
    this.targets = {};
    this.look = new THREE.Vector2();
    this.lookGoal = new THREE.Vector2();
    this.jitter = new THREE.Vector2();
    this.headAngles = this.shared.uHead.value;
    this.phase = Math.random() * 100;
    this.nextBlink = 1 + Math.random() * 4;
    this.blinkAt = -1;
    this.nextSaccade = 0;
    this.time = Math.random() * 50;
    this.slot = new THREE.Vector3();
    this.forward = 0;       // 0 = à sa place, 1 = avancé pour parler
    this.awake = 0;         // paupières
    this.presence = 0;      // lumière reçue
    this.goal = { awake: 0, presence: .2, warmth: .3, forward: 0, energy: 0 };
    this.morphing = 1;
  }

  become(message, instant = false) {
    this.message = message;
    this.identity = makeIdentity(message.id, message.voice_gender, this.ageGroup);
    this.from = { ...this.traits };
    this.morphing = instant ? 1 : 0;
    this.previousHair = this.currentHair;
    this.currentHair = this.hair[this.identity.hair] || null;   // court et chauve : pas de coque
    if (instant) this.previousHair = null;
    this.shared.uSeed.value = this.identity.seed;
    this.shared.uIris.value.fromArray(this.identity.iris);
    this.#applyIdentity(this.morphing);
  }

  #applyIdentity(t) {
    const ease = t * t * (3 - 2 * t);
    for (const [name, value] of Object.entries(this.identity.traits)) {
      // Au milieu du passage, l'argile redevient presque anonyme.
      const from = this.from[name] ?? value;
      this.traits[name] = THREE.MathUtils.lerp(from, value, ease) * (1 - .6 * Math.sin(Math.PI * ease));
    }
    this.shared.uCrop.value = this.traits.crop;
    this.shared.uAge.value = this.traits.age;
    this.shared.uGrain.value = .26 + .16 * this.traits.age;
    this.head.userData.bake.update(this.traits);
    for (const mesh of [this.teeth, this.tongue]) {
      const dictionary = mesh.geometry.userData.targets;
      for (const name in this.traits) {
        const i = dictionary[`id_${name}`];
        if (i !== undefined) mesh.morphTargetInfluences[i] = this.traits[name];
      }
    }
    for (const mesh of Object.values(this.hair)) mesh.visible = false;
    const show = (mesh, amount) => {
      if (!mesh || amount <= 0.01) return;
      mesh.visible = true;
      mesh.userData.bake.update({ ...this.traits, collapse: 1 - amount });
    };
    if (t < 1) show(this.previousHair, clamp(1 - ease * 2.2, 0, 1));
    if (t >= 1 || ease > .45) show(this.currentHair, t >= 1 ? 1 : clamp((ease - .45) / .5, 0, 1));

    const { eye, eyeFields } = this.sculpture;
    this.eyes.forEach((mesh, k) => {
      mesh.position.set(eye.center[0] * mesh.userData.side, eye.center[1], eye.center[2]).sub(this.shared.uPivot.value);
      for (const name in eyeFields) {
        const field = eyeFields[name][k];
        mesh.position.x += field[0] * this.traits[name];
        mesh.position.y += field[1] * this.traits[name];
        mesh.position.z += field[2] * this.traits[name];
      }
      mesh.userData.z = mesh.position.z - .0009;
    });
  }

  // Point du monde à regarder.
  lookAt(point) {
    tmp.copy(point).sub(this.group.position);
    tmp.y -= (this.sculpture.eye.center[1] - this.middle) * this.group.scale.x;
    const flat = Math.max(.15, tmp.z);
    this.lookGoal.set(Math.atan2(tmp.x, flat), Math.atan2(tmp.y, Math.hypot(tmp.x, flat)));
  }

  update(dt, face) {
    this.time += dt;
    const t = this.time, g = this.goal;
    if (this.morphing < 1) {
      this.morphing = Math.min(1, this.morphing + dt / 3.2);
      this.#applyIdentity(this.morphing);
    }
    this.awake = damp(this.awake, g.awake, g.awake > this.awake ? 2.2 : 1.1, dt);
    this.presence = damp(this.presence, g.presence, 2.4, dt);
    this.forward = damp(this.forward, g.forward, 2.6, dt);
    this.shared.uPresence.value = this.presence;
    this.shared.uWarmth.value = damp(this.shared.uWarmth.value, g.warmth, 2, dt);

    // Micro-saccades : un regard fixe est un regard mort.
    if (t > this.nextSaccade) {
      this.jitter.set((Math.random() - .5) * .04, (Math.random() - .5) * .022);
      this.nextSaccade = t + .35 + Math.random() * 1.7;
    }
    const calm = this.awake;
    const wantX = clamp(this.lookGoal.x, -.95, .95) * calm, wantY = (clamp(this.lookGoal.y, -.45, .45)) * calm;
    this.look.x = damp(this.look.x, wantX, 16, dt);
    this.look.y = damp(this.look.y, wantY, 16, dt);

    // Les yeux partent d'abord, la tête suit.
    const p = this.phase, sleep = 1 - calm;
    const speak = g.energy;
    const nod = Math.sin(t * 2.1 + p) * .5 + Math.sin(t * 3.3 + p * 2) * .5;
    this.headAngles.y = damp(this.headAngles.y, wantX * .40 + Math.sin(t * .31 + p) * .022 + speak * Math.sin(t * 1.3 + p) * .045, 2.6, dt);
    this.headAngles.x = damp(this.headAngles.x, -wantY * .36 + sleep * .17 + Math.sin(t * .43 + p * 1.7) * .012 + speak * nod * .055, 2.6, dt);
    this.headAngles.z = damp(this.headAngles.z, this.identity.tilt * (1 + sleep) + Math.sin(t * .23 + p) * .014 + (face.tilt || 0) + speak * Math.sin(t * .9 + p) * .03, 2, dt);
    this.skull.rotation.copy(headRotation(euler, this.headAngles));

    const eyeX = clamp(this.look.x - this.headAngles.y + this.jitter.x * calm, -.62, .62);
    const eyeY = clamp(this.look.y + this.headAngles.x * calm + this.jitter.y * calm, -.34, .30);
    for (const eye of this.eyes) eye.rotation.set(-eyeY - sleep * .1, eyeX, 0, 'YXZ');

    // Clignements, parfois doubles.
    if (this.blinkAt < 0 && t > this.nextBlink) this.blinkAt = t;
    let blink = 0;
    if (this.blinkAt >= 0) {
      const k = (t - this.blinkAt) / .19;
      if (k >= 1) { this.blinkAt = -1; this.nextBlink = t + (Math.random() < .16 ? .12 : 2.2 + Math.random() * 4.2); }
      else blink = k < .38 ? k / .38 : 1 - (k - .38) / .62;
    }

    const goal = this.targets;
    for (const k in goal) goal[k] = 0;
    goal.mouthSmileLeft = goal.mouthSmileRight = (.22 + .12 * this.traits.age) * calm;  // compense la bouche tombante du modèle
    goal.cheekSquintLeft = goal.cheekSquintRight = .10 * calm;
    blendEmotion(face.scores || {}, (face.strength ?? .7) * calm, goal);
    for (const k in face.mouth || {}) goal[k] = (goal[k] || 0) + face.mouth[k];
    if (eyeY > 0) goal.eyeLookUpLeft = goal.eyeLookUpRight = eyeY * 1.9;
    else goal.eyeLookDownLeft = goal.eyeLookDownRight = -eyeY * 1.9;
    goal.browInnerUp = (goal.browInnerUp || 0) + speak * (.10 + .08 * Math.sin(t * 1.9 + p)) + Math.max(0, eyeY) * .4;

    for (const k in goal) {
      const mouth = face.mouth && (k in face.mouth || k.startsWith('viseme_') || k === 'jawOpen');
      this.values[k] = damp(this.values[k] || 0, goal[k], mouth ? 26 : 5, dt);
    }
    const rest = this.identity.lid + .10 * clamp(-eyeY * 2, 0, 1);  // paupière au repos : jamais de regard fixe et rond
    const lids = clamp(Math.max(blink, sleep * .98, rest), 0, 1);
    // La paupière glisse en ligne droite : l'œil recule un peu pour rester dessous.
    for (const eye of this.eyes) eye.position.z = eye.userData.z - lids * .0042;
    this.shared.uLids.value = lids;
    this.shared.uAwake.value = 1 - clamp((lids - .5) * 2.4, 0, 1);
    this.#write(lids);
    this.teeth.visible = this.tongue.visible = this.forward > .02 || (this.values.jawOpen || 0) > .02;

    // Respiration et position.
    const breath = Math.sin(t * (1.05 + speak * .3) + p);
    this.group.position.set(this.slot.x, this.slot.y + breath * .0011 - sleep * .004, this.slot.z + this.forward * (this.slot.z < -.08 ? .04 : .16));
    // Au fond, on s'avance à peine (pour ne pas traverser le voisin) mais on grandit un peu.
    this.group.scale.setScalar(this.identity.scale * (1 + breath * .0016 + (this.slot.z < -.08 ? this.forward * .05 : 0)));
    this.group.rotation.y = this.headAngles.y * .16;
  }

  dispose() {
    for (const mesh of [this.head, ...Object.values(this.hair)]) mesh.userData.bake.dispose();
    this.body.traverse((o) => { o.material?.dispose(); o.customDepthMaterial?.dispose(); });
  }

  #write(lids) {
    for (const mesh of [this.head, this.teeth, this.tongue]) {
      const dictionary = mesh.geometry.userData.targets, influences = mesh.morphTargetInfluences;
      for (const name in this.values) {
        const i = dictionary[name];
        if (i !== undefined) influences[i] = Math.abs(this.values[name]) < .002 ? 0 : this.values[name];
      }
      for (const name of ['eyeBlinkLeft', 'eyeBlinkRight']) {
        const i = dictionary[name];
        if (i !== undefined) influences[i] = Math.max(this.values[name] || 0, lids);
      }
    }
  }
}
