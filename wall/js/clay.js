// La matière : une seule terre crue pour tout le monde. Aucune couleur de peau.
import * as THREE from 'three';
import { skinTexture } from './skin.js';

let skin = null;

const NOISE = /* glsl */`
  float hash31(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float vnoise(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(mix(hash31(i), hash31(i + vec3(1,0,0)), f.x), mix(hash31(i + vec3(0,1,0)), hash31(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash31(i + vec3(0,0,1)), hash31(i + vec3(1,0,1)), f.x), mix(hash31(i + vec3(0,1,1)), hash31(i + vec3(1,1,1)), f.x), f.y), f.z);
  }`;

// La tête pivote sur le cou dans le vertex shader : les épaules restent posées.
const NECK_PARS = /* glsl */`
  uniform vec3 uHead; uniform vec3 uPivot; uniform vec2 uNeck;
  mat3 neckRotation(float w) {
    vec3 a = uHead * w; vec3 c = cos(a), s = sin(a);
    mat3 rx = mat3(1., 0., 0., 0., c.x, s.x, 0., -s.x, c.x);
    mat3 ry = mat3(c.y, 0., -s.y, 0., 1., 0., s.y, 0., c.y);
    mat3 rz = mat3(c.z, s.z, 0., -s.z, c.z, 0., 0., 0., 1.);
    return ry * rx * rz;
  }`;
const IDENTITY_PARS = /* glsl */`
  uniform sampler2D uIdentity; uniform int uIdentityRows;
  vec3 identityDelta(int layer) { return texelFetch(uIdentity, ivec2(gl_VertexID % 256, gl_VertexID / 256 + layer * uIdentityRows), 0).xyz; }`;
const NECK_WEIGHT = 'smoothstep(uNeck.x, uNeck.y, position.y)';

export function headRotation(target, head) {
  return target.set(head.x, head.y, head.z, 'YXZ');
}

function addNeck(shader, uniforms) {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${NECK_PARS}${uniforms.uIdentity ? IDENTITY_PARS : ''}`)
    .replace('#include <begin_vertex>', `#include <begin_vertex>${uniforms.uIdentity ? '\ntransformed += identityDelta(0);' : ''}`)
    .replace('#include <project_vertex>', `transformed = neckRotation(${NECK_WEIGHT}) * (transformed - uPivot) + uPivot;\n#include <project_vertex>`);
}

export function neckUniforms(sculpture) {
  const [, , z] = sculpture.center;
  return {
    uHead: { value: new THREE.Vector3() },
    uPivot: { value: new THREE.Vector3(0, sculpture.chin - 0.005, z - 0.012) },
    uNeck: { value: new THREE.Vector2(sculpture.chin - 0.085, sculpture.chin + 0.012) },
  };
}

export function clayMaterial(kind, shared) {
  const material = new THREE.MeshStandardMaterial({
    color: 0xffffff, roughness: 0.82, metalness: 0,
    side: kind === 'head' ? THREE.DoubleSide : THREE.FrontSide,
  });
  material.shadowSide = THREE.FrontSide;
  material.onBeforeCompile = (shader) => {
    addNeck(shader, shared);
    const head = kind === 'head';
    if (head) shader.uniforms.uSkin = { value: skin ||= skinTexture() };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        varying vec3 vClay; ${head ? 'attribute float occlusion; attribute float brow; attribute float fade; attribute float scalp; attribute float lash; varying vec4 vMask; varying float vLash; varying mat3 vAxes; varying vec3 vFacing;' : ''}`)
      .replace('#include <morphnormal_vertex>', `#include <morphnormal_vertex>
        ${shared.uIdentity ? 'objectNormal += identityDelta(1);' : ''}
        objectNormal = neckRotation(${NECK_WEIGHT}) * objectNormal;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vClay = position; ${head ? "vMask = vec4(occlusion, brow, fade, scalp); vLash = lash; vAxes = normalMatrix * neckRotation(" + NECK_WEIGHT + "); vFacing = normal;" : ''}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uPresence, uWarmth, uSeed; varying vec3 vClay; ${head ? 'varying vec4 vMask; varying float vLash; varying mat3 vAxes; varying vec3 vFacing; uniform sampler2D uSkin; uniform float uGrain; uniform float uCrop, uLids, uAge; uniform vec3 uFace; uniform vec4 uEye;' : ''}
        ${NOISE}
        float gClay, gCavity;
        ${head ? `
        // Grain de peau projeté de face et de côté : pente (x, y, z) et relief.
        vec4 skinAt(vec3 p) {
          vec3 w = pow(abs(normalize(vFacing)), vec3(4.)); w /= w.x + w.y + w.z;
          vec2 shift = vec2(uSeed, uSeed * 1.7);
          vec3 f = texture2D(uSkin, p.xy * 21. + shift).xyz * 2. - 1., f2 = texture2D(uSkin, p.yx * 8.3 - shift).xyz * 2. - 1.;
          vec3 l = texture2D(uSkin, p.zy * 21. + shift).xyz * 2. - 1.;
          vec3 slope = vec3(f.xy, 0.) * w.z + vec3(0., l.y, l.x) * w.x + vec3(f2.y, f2.x, 0.) * .55 * (w.z + .4 * w.x);
          return vec4(slope, (f.z * w.z + l.z * w.x) * .6 + f2.z * .4);
        }
        // Rides : front, coin des yeux, entre les sourcils. Elles viennent avec l'âge.
        float wrinkles(vec3 p, out float zone) {
          vec3 e = vec3(abs(p.x), p.yz) - uEye.xyz;
          float wob = vnoise((p + uSeed) * 62.) - .5;
          float front = smoothstep(.026, .036, e.y) * (1. - smoothstep(.052, .064, e.y)) * smoothstep(.058, .030, abs(p.x)) * step(uEye.z - .03, p.z);
          float lines = pow(abs(sin((e.y + p.x * p.x * 2.2) * 400. + wob * 5.5 + uSeed)), 6.) * (.35 + .9 * vnoise(vec3(p.x * 60., p.y * 240., uSeed)));
          vec2 q = e.xy - vec2(.0145, .0005);
          float r = length(q), fan = smoothstep(.0045, .010, r) * (1. - smoothstep(.018, .028, r)) * smoothstep(-.2, .5, q.x / max(r, 1e-4));
          float rays = pow(abs(sin(atan(q.y, q.x) * 5.2 + wob * 1.6)), 5.);
          float between = smoothstep(.0085, .0045, abs(abs(p.x) - .0072)) * smoothstep(.006, .012, e.y) * (1. - smoothstep(.022, .031, e.y)) * step(uEye.z, p.z);
          float frown = pow(max(0., 1. - abs(abs(p.x) - .0072) / .0024), 2.);
          zone = front * lines * .62 + fan * rays * .46 + between * frown * .34;
          return zone;
        }` : ''}
        float clayHeight(vec3 p, float detail) {
          vec3 q = p + uSeed;
          ${head ? `
          // Le geste du sculpteur reste visible sur le buste, la peau sur le visage.
          float neck = 1. - smoothstep(uFace.y - .02, uFace.y + .012, p.y);
          float h = .45 + (vnoise(vec3(q.x * 95., q.y * 230. + q.x * 60., q.z * 95.)) - .5) * .5 * neck + (vnoise(q * 62.) - .5) * .22;
          float zone; h -= wrinkles(p, zone) * 1.25 * uAge;
          h += vMask.y * .5 * detail * (vnoise(vec3(p.x * 230. + sign(p.x) * p.y * 300., p.y * 420., 3.)) - .5);
          // Mèches tirées vers l'arrière, taillées à l'outil.
          float around = atan(p.x, p.y - 1.60) * 40. + vnoise(p * 38.) * 1.3;
          float strands = mix(abs(fract(around) - .5) * 2., .5, smoothstep(.13, .40, fwidth(around)));
          h = mix(h, strands * 1.05 + vnoise(vec3(around * 3., p.z * 30., 1.)) * .8, vMask.w * uCrop * .8);
          return h;` : `
          float tool = vnoise(vec3(q.x * 95., q.y * 230. + q.x * 60., q.z * 95.)) * .62 + vnoise(q * 62.) * .9;
          return tool * .45 + (vnoise(q * 1150.) * .16 + vnoise(q * 480.) * .22) * detail;`}
        }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float pixel = length(fwidth(vClay));
        float detail = 1. - smoothstep(.0007, .0021, pixel);
        gClay = clayHeight(vClay, detail);
        gCavity = ${head ? 'pow(clamp(vMask.x * 1.12, 0., 1.), 1.5)' : kind === 'mouth' ? '.10' : '1.'};
        ${head ? `{ vec3 e = vec3(abs(vClay.x), vClay.yz) - uEye.xyz;
          float socket = 1. - smoothstep(uEye.w * .95, uEye.w * 1.5, length(e * vec3(.85, 1., .6)));
          gCavity = mix(gCavity, max(gCavity, .86), socket * smoothstep(.35, .95, uLids)); }` : ''}
        vec3 raw = ${head ? 'mix(vec3(.262, .258, .250), vec3(.398, .392, .380), clamp(.52 + skinAt(vClay).w * .85 + (gClay - .45) * .5, 0., 1.))' : 'mix(vec3(.235, .238, .236), vec3(.405, .405, .395), clamp(gClay * .72, 0., 1.))'};
        ${head ? `{
          // Patine d'ocre très légère là où le sang affleure : lèvres, joues, nez, oreilles.
          vec3 f = vec3(abs(vClay.x), vClay.y, vClay.z);
          float lips = smoothstep(1.25, .55, length((f - vec3(0., uFace.x - .031, uFace.z - .013)) / vec3(.025, .0098, .022)));
          float cheeks = exp(-dot((f - vec3(.041, uFace.x - .006, uFace.z - .034)) / vec3(.016, .014, .03), (f - vec3(.041, uFace.x - .006, uFace.z - .034)) / vec3(.016, .014, .03)));
          float nose = exp(-dot((f - vec3(0., uFace.x, uFace.z)) / vec3(.012, .012, .02), (f - vec3(0., uFace.x, uFace.z)) / vec3(.012, .012, .02)));
          float mottling = vnoise((vClay + uSeed) * 85.) * .6 + vnoise((vClay + uSeed) * 210.) * .4;
          raw *= mix(vec3(1.), vec3(.94, .72, .64), lips * .62);
          raw *= mix(vec3(1.), vec3(1.05, .88, .82), clamp(cheeks * .75 + nose * .5, 0., 1.) * (.45 + .75 * mottling));
          raw *= .93 + .14 * mottling;
          raw *= mix(vec3(1.), vec3(.30, .27, .25), vLash * .88);
        }` : ''}
        raw *= .90 + .20 * fract(uSeed * 7.31);
        ${head ? 'raw *= (1. - .46 * vMask.y) * (1. - .30 * smoothstep(.15, .7, vMask.w) * uCrop);' : ''}
        ${kind === 'hair' ? 'raw *= .74;' : ''}${kind === 'mouth' ? 'raw *= .42;' : ''}
        diffuseColor.rgb = raw * mix(vec3(.34, .30, .29), vec3(1.), gCavity);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          float hx = dFdx(gClay), hy = dFdy(gClay);
          float strength = ${head ? '.00115' : '.00135'} * mix(.35, 1., detail);
          vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
          float det = dot(sx, r1);
          vec3 grad = sign(det) * (hx * r1 + hy * r2);
          ${head ? `vec4 grain = skinAt(vClay);
          normal = normalize(normal - vAxes * grain.xyz * uGrain * (1. - .7 * vMask.w * uCrop) * (1. - .5 * vLash));` : ''}
          normal = normalize(abs(det) * normal - strength * clamp(grad / max(abs(det), 1e-9), -900., 900.) * abs(det));
        }`)
      .replace('#include <opaque_fragment>', `
        outgoingLight *= uPresence * mix(vec3(.90, .98, 1.06), vec3(1.12, .99, .84), uWarmth) * mix(.55, 1., gCavity);
        #include <opaque_fragment>`)
      .replace('#include <dithering_fragment>', `#include <dithering_fragment>
        // Les épaules se perdent dans la nuit de la salle (#0b0e10).
        ${head ? 'gl_FragColor.rgb = mix(vec3(.0431, .0549, .0627), gl_FragColor.rgb, smoothstep(.0, .85, vMask.z));' : ''}`);
  };
  material.customProgramCacheKey = () => `clay-${kind}`;
  return material;
}

export function shadowMaterial(shared) {
  const material = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
  material.onBeforeCompile = (shader) => addNeck(shader, shared);
  material.customProgramCacheKey = () => `clay-shadow-${!!shared.uIdentity}`;
  return material;
}

// Les yeux : la seule chose humide et vivante de la sculpture.
export function eyeMaterial(shared) {
  const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.22, metalness: 0 });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vEye; varying vec3 vSocket;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvEye = normalize(position); vSocket = mat3(modelMatrix) * normalize(position);');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uPresence, uWarmth, uSeed, uAwake; uniform vec3 uIris; varying vec3 vEye; varying vec3 vSocket; ${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec3 dir = normalize(vEye);
        float angle = acos(clamp(dir.z, -1., 1.));
        float around = atan(dir.y, dir.x);
        float fibres = vnoise(vec3(cos(around) * 13., sin(around) * 13., angle * 5. + uSeed));
        vec3 white = vec3(.60, .575, .545) * (1. - .34 * smoothstep(.62, 1.25, angle));
        // Iris clair au bord de la pupille, cerné de sombre : c'est ce qui rend un regard lisible.
        vec3 iris = uIris * mix(1.25, .70, smoothstep(.20, .46, angle)) * (.86 + .28 * fibres);
        iris *= 1. - .78 * smoothstep(.43, .53, angle);
        vec3 eye = mix(iris, white, smoothstep(.515, .565, angle));
        eye = mix(vec3(.004), eye, smoothstep(.195, .235, angle));
        // Ombre de la paupière supérieure, douce.
        diffuseColor.rgb = eye * mix(.46, 1., smoothstep(.62, .12, vSocket.y));`)
      .replace('#include <opaque_fragment>', `
        // Deux reflets fixes, comme une fenêtre : sans eux, l'œil paraît éteint.
        vec3 mirror = reflect(-normalize(vViewPosition), normalize(vNormal));
        float glint = smoothstep(.9925, .9965, dot(mirror, normalize(vec3(-.36, .20, .91))))
                    + .10 * smoothstep(.985, .995, dot(mirror, normalize(vec3(.45, -.30, .84))));
        outgoingLight += vec3(1.5, 1.45, 1.35) * glint * uAwake;
        outgoingLight *= uPresence * mix(vec3(.90, .98, 1.06), vec3(1.12, .99, .84), uWarmth);
        #include <opaque_fragment>`);
  };
  material.customProgramCacheKey = () => 'clay-eye';
  return material;
}
