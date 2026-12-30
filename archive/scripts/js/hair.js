// ─── Procedural hair (18 unique styles) ───
// Dependencies: THREE.js (global)

function createHair(style, hairColorHex, emotionColor) {
  const g = new THREE.Group();
  const hc = new THREE.Color(hairColorHex);
  const hl = hc.clone().lerp(new THREE.Color(emotionColor), 0.1);
  const dk = hc.clone().multiplyScalar(0.7);

  const mat  = new THREE.MeshStandardMaterial({ color: hc, roughness: 0.78, metalness: 0.03, depthWrite: true });
  const matH = new THREE.MeshStandardMaterial({ color: hl, roughness: 0.72, metalness: 0.03, depthWrite: true });
  const matD = new THREE.MeshStandardMaterial({ color: dk, roughness: 0.82, metalness: 0.02, depthWrite: true });

  // yFloor: strands cannot go below this y in hair-local space
  // prevents hair from clipping through the face
  const yFloor = 0.0;

  function tube(points, radius, segs) {
    const clamped = points.map(p => [p[0], Math.max(p[1], yFloor), p[2]]);
    const curve = new THREE.CatmullRomCurve3(clamped.map(p => new THREE.Vector3(...p)));
    return new THREE.TubeGeometry(curve, segs || 12, radius, 8, false);
  }

  function addMesh(geo, material, pos, rot, scl) {
    const m = new THREE.Mesh(geo, material);
    if (pos) m.position.set(pos[0], Math.max(pos[1], yFloor), pos[2]);
    if (rot) m.rotation.set(...rot);
    if (scl) m.scale.set(...scl);
    m.renderOrder = 1;
    g.add(m);
    return m;
  }

  // Shared skull cap (base for most styles)
  function addCap(r, cutoff, yOff) {
    const geo = new THREE.SphereGeometry(r || 1.06, 24, 16, 0, Math.PI*2, 0, cutoff || Math.PI*0.52);
    addMesh(geo, mat, [0, yOff || 0.12, -0.03]);
  }

  if (style === 'flowing') {
    // ── Long wavy flowing hair (strands fall to sides and back, not face) ──
    addCap(1.1, Math.PI*0.42, 0.15);
    for (let i = 0; i < 14; i++) {
      const angle = (i / 14) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.85 + Math.random() * 0.2;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const len = 1.5 + Math.random() * 1.0;
      const wavAmp = 0.1 + Math.random() * 0.12;
      const wavFreq = 2 + Math.random() * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.1) {
        pts.push([
          sx * (1 + t * 0.1) + Math.sin(t * wavFreq * Math.PI) * wavAmp,
          0.2 - t * len,
          sz - t * 0.2 + Math.cos(t * wavFreq * Math.PI) * wavAmp * 0.3
        ]);
      }
      addMesh(tube(pts, 0.06 + Math.random() * 0.05, 16), i % 3 === 0 ? matH : mat);
    }
    addMesh(new THREE.SphereGeometry(0.8, 12, 10), mat, [0, -0.2, -0.7], null, [1.2, 1.0, 0.9]);

  } else if (style === 'afro') {
    // ── Big voluminous afro (centered above head, not covering face) ──
    addMesh(new THREE.IcosahedronGeometry(1.35, 2), mat, [0, 0.5, -0.2]);
    addMesh(new THREE.IcosahedronGeometry(1.4, 1), matH, [0, 0.55, -0.25], null, [1.0, 0.95, 1.0]);
    addMesh(new THREE.IcosahedronGeometry(1.2, 2), matD, [0, 0.4, -0.15], null, [1.05, 1.05, 1.0]);
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 1.5 + Math.PI * 0.25;
      const r = 1.15 + Math.random() * 0.15;
      addMesh(new THREE.SphereGeometry(0.25 + Math.random() * 0.15, 8, 6), i % 2 === 0 ? mat : matH,
        [Math.sin(a) * r, 0.5 + Math.random() * 0.3, -Math.abs(Math.cos(a)) * r * 0.6 - 0.1]);
    }

  } else if (style === 'buzzcut') {
    // ── Ultra-short buzz cut (masculine) ──
    // Tight cap barely above skull
    const capGeo = new THREE.SphereGeometry(1.04, 32, 20, 0, Math.PI*2, 0, Math.PI*0.5);
    addMesh(capGeo, mat, [0, 0.1, -0.02]);
    // Subtle texture bumps on top
    for (let i = 0; i < 20; i++) {
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.4;
      const r = 1.05;
      const bx = r * Math.sin(phi) * Math.cos(a);
      const by = r * Math.cos(phi) + 0.1;
      const bz = r * Math.sin(phi) * Math.sin(a) - 0.02;
      const bump = new THREE.SphereGeometry(0.04 + Math.random() * 0.03, 4, 4);
      addMesh(bump, matD, [bx, by, bz]);
    }
    // Hairline edges (very thin strips on sides)
    for (const s of [-1, 1]) {
      addMesh(new THREE.BoxGeometry(0.06, 0.4, 0.4), matD, [s * 0.98, 0.0, -0.15]);
    }

  } else if (style === 'braids') {
    // ── Box braids (fall to sides and back only) ──
    addCap(1.08, Math.PI*0.45, 0.18);
    const braidStarts = [
      [-0.8, 0.3, 0.0], [-0.9, 0.2, -0.3], [-0.7, 0.1, -0.6],
      [0.8, 0.3, 0.0], [0.9, 0.2, -0.3], [0.7, 0.1, -0.6],
      [-0.4, 0.4, -0.5], [0, 0.45, -0.6], [0.4, 0.4, -0.5],
      [-0.5, 0.15, -0.75], [0, 0.2, -0.8], [0.5, 0.15, -0.75],
      [-0.3, 0.5, -0.2], [0.3, 0.5, -0.2],
    ];
    for (let b = 0; b < braidStarts.length; b++) {
      const [bx, by, bz] = braidStarts[b];
      const braidLen = 1.6 + Math.random() * 0.8;
      const twist = 3 + Math.random() * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {
        const wobble = 0.05 * Math.sin(t * twist * Math.PI);
        pts.push([
          bx * (1 + t * 0.1) + wobble,
          by - t * braidLen,
          bz - t * 0.2 + wobble * 0.3
        ]);
      }
      addMesh(tube(pts, 0.065, 18), b % 3 === 0 ? matH : (b % 3 === 1 ? mat : matD));
      if (Math.random() > 0.5) {
        const tip = pts[pts.length - 1];
        const beadMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(emotionColor), roughness: 0.3, metalness: 0.4 });
        addMesh(new THREE.SphereGeometry(0.05, 6, 6), beadMat, tip);
      }
    }

  } else if (style === 'straight') {
    // ── Long straight hair with side part (sides + back only) ──
    addCap(1.08, Math.PI*0.42, 0.15);
    for (let i = 0; i < 18; i++) {
      const angle = (i / 18) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.9;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const sideFactor = sx > -0.2 ? 1.3 : 1.0;
      const len = (1.6 + Math.random() * 0.4) * sideFactor;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.1) {
        pts.push([
          sx * (1 + t * 0.05),
          0.2 - t * len,
          sz - t * 0.1
        ]);
      }
      addMesh(tube(pts, 0.055 + Math.random() * 0.03, 14), i % 4 === 0 ? matH : mat);
    }
    addMesh(new THREE.SphereGeometry(1.1, 16, 10, 0, Math.PI*2, 0, Math.PI*0.48),
      matH, [0, 0.18, -0.1], null, [1.0, 1.0, 1.05]);

  } else if (style === 'bun') {
    // ── High bun / chignon ──
    addCap(1.06, Math.PI*0.40, 0.12);
    for (let i = 0; i < 10; i++) {
      const angle = (i / 10) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.7;
      const pts = [
        [Math.sin(angle) * r, 0.1, -Math.abs(Math.cos(angle)) * r * 0.4],
        [Math.sin(angle) * r * 0.3, 0.7, -0.3],
        [0, 1.1, -0.35],
      ];
      addMesh(tube(pts, 0.05, 10), i % 2 === 0 ? mat : matD);
    }
    addMesh(new THREE.TorusGeometry(0.28, 0.15, 12, 16), mat, [0, 1.2, -0.35], [Math.PI*0.3, 0, 0]);
    addMesh(new THREE.SphereGeometry(0.25, 12, 10), matH, [0, 1.25, -0.38]);
    for (const s of [-1, 1]) {
      const pts = [
        [s * 0.75, 0.3, 0.1],
        [s * 0.82, -0.1, 0.0],
        [s * 0.75, -0.4, -0.05],
      ];
      addMesh(tube(pts, 0.025, 8), matH);
    }

  } else if (style === 'bob') {
    // ── Structured bob cut (sides + back, short bangs stay above eyes) ──
    addCap(1.1, Math.PI*0.42, 0.15);
    for (let i = 0; i < 20; i++) {
      const angle = (i / 20) * Math.PI * 1.7 + Math.PI * 0.15;
      const r = 0.9;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const len = 0.9 + Math.abs(sz) * 0.3;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.12) {
        const curl = t > 0.7 ? (t - 0.7) * 1.2 : 0;
        pts.push([
          sx * (1 - curl * 0.2),
          0.2 - t * len,
          sz - t * 0.05 + curl * 0.1
        ]);
      }
      addMesh(tube(pts, 0.05, 10), i % 3 === 0 ? matH : mat);
    }
    // Short bangs (stay above eyebrow level, z clamped forward but high)
    for (let i = 0; i < 6; i++) {
      const bx = -0.4 + (i / 5) * 0.8;
      const pts = [
        [bx, 0.6, 0.4],
        [bx + 0.03, 0.45, 0.5],
        [bx + 0.05, 0.35, 0.48],
      ];
      addMesh(tube(pts, 0.04, 8), i % 2 === 0 ? mat : matH);
    }

  } else if (style === 'dreads') {
    // ── Dreadlocks (fall to sides + back) ──
    addCap(1.06, Math.PI*0.45, 0.14);
    const lockRoots = [];
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.85 + Math.random() * 0.15;
      lockRoots.push([Math.sin(a) * r, 0.2 + Math.random() * 0.2, -Math.abs(Math.cos(a)) * r * 0.6]);
    }
    for (let i = 0; i < lockRoots.length; i++) {
      const [lx, ly, lz] = lockRoots[i];
      const len = 1.4 + Math.random() * 1.2;
      const thickness = 0.07 + Math.random() * 0.04;
      const twistAmp = 0.08 + Math.random() * 0.08;
      const twistFreq = 2 + Math.random() * 3;
      const gravity = 0.15 + Math.random() * 0.2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.07) {
        pts.push([
          lx * (1 - t * gravity) + Math.sin(t * twistFreq * Math.PI * 2) * twistAmp,
          ly - t * len,
          lz * (1 - t * gravity * 0.5) + Math.cos(t * twistFreq * Math.PI * 2) * twistAmp * 0.7
        ]);
      }
      addMesh(tube(pts, thickness, 20), i % 3 === 0 ? matH : (i % 3 === 1 ? mat : matD));
    }

  } else if (style === 'mohawk') {
    // ── Mohawk: shaved sides, tall central ridge ──
    // Shaved sides
    for (const s of [-1, 1]) {
      const sideGeo = new THREE.SphereGeometry(1.03, 16, 10,
        s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.5);
      addMesh(sideGeo, matD, [0, 0.1, -0.02], null, [1, 1, 1]);
    }
    // Central ridge — multiple overlapping spikes
    for (let i = 0; i < 12; i++) {
      const z = -0.6 + (i / 11) * 1.3;
      const height = 0.4 + Math.sin((i / 11) * Math.PI) * 0.5;
      const pts = [
        [0, 0.3, z],
        [0, 0.3 + height * 0.5, z - 0.05],
        [0, 0.3 + height, z - 0.1],
      ];
      addMesh(tube(pts, 0.12 - i * 0.003, 8), i % 2 === 0 ? mat : matH);
    }

  } else if (style === 'curly_short') {
    // ── Short curly hair ──
    addCap(1.07, Math.PI*0.40, 0.13);
    // Tight curls as small torus knots scattered on the scalp
    for (let i = 0; i < 35; i++) {
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.45;
      const r = 1.08;
      const cx = r * Math.sin(phi) * Math.cos(a);
      const cy = r * Math.cos(phi) + 0.12;
      const cz = r * Math.sin(phi) * Math.sin(a) - 0.02;
      const curlGeo = new THREE.TorusGeometry(0.06 + Math.random() * 0.04, 0.025, 6, 8);
      addMesh(curlGeo, i % 3 === 0 ? matH : mat, [cx, cy, cz],
        [Math.random() * Math.PI, Math.random() * Math.PI, 0]);
    }

  } else if (style === 'ponytail') {
    // ── High ponytail (gathered back, tail falls behind) ──
    addCap(1.08, Math.PI*0.42, 0.14);
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 1.5 + Math.PI * 0.25;
      const r = 0.6;
      const pts = [
        [Math.sin(a) * r, 0.1, -Math.abs(Math.cos(a)) * r * 0.4],
        [Math.sin(a) * r * 0.3, 0.6, -0.4],
        [0, 0.8, -0.6],
      ];
      addMesh(tube(pts, 0.04, 8), mat);
    }
    for (let i = 0; i < 10; i++) {
      const spread = (i / 10 - 0.5) * 0.35;
      const wavPhase = Math.random() * Math.PI * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {
        pts.push([
          spread + Math.sin(t * 3 + wavPhase) * 0.05,
          0.8 - t * 2.0,
          -0.6 - t * 0.6 + Math.cos(t * 2 + wavPhase) * 0.04
        ]);
      }
      addMesh(tube(pts, 0.04, 14), i % 3 === 0 ? matH : mat);
    }
    addMesh(new THREE.TorusGeometry(0.14, 0.04, 8, 12),
      new THREE.MeshStandardMaterial({ color: new THREE.Color(emotionColor), roughness: 0.3 }),
      [0, 0.75, -0.6], [Math.PI * 0.4, 0, 0]);

  } else if (style === 'cornrows') {
    // ── Cornrows: tight parallel rows front-to-back ──
    addCap(1.04, Math.PI * 0.42, 0.12);
    const numRows = 7;
    for (let r = 0; r < numRows; r++) {
      const rx = -0.55 + (r / (numRows - 1)) * 1.1;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {
        const ridgeY = Math.sin(t * 8 * Math.PI) * 0.012;
        pts.push([
          rx * (1 - t * 0.2),
          0.5 - t * 0.15 + ridgeY,
          0.3 - t * 1.2
        ]);
      }
      addMesh(tube(pts, 0.055, 18), r % 2 === 0 ? mat : matD);
    }
    for (let r = 0; r < numRows; r++) {
      const rx = -0.55 + (r / (numRows - 1)) * 1.1;
      const pts = [
        [rx * 0.8, 0.35, -0.9],
        [rx * 0.6, 0.0, -1.0],
        [rx * 0.5, -0.3, -0.95],
      ];
      addMesh(tube(pts, 0.04, 8), r % 2 === 0 ? matH : mat);
    }

  } else if (style === 'pixie') {
    // ── Pixie cut: very short, textured, feminine ──
    addCap(1.08, Math.PI*0.40, 0.14);
    for (let i = 0; i < 25; i++) {
      const a = Math.random() * Math.PI * 1.5 + Math.PI * 0.25;
      const phi = Math.random() * Math.PI * 0.4;
      const r = 1.06;
      const sx = r * Math.sin(phi) * Math.cos(a);
      const sy = r * Math.cos(phi) + 0.14;
      const sz = r * Math.sin(phi) * Math.sin(a);
      const len = 0.12 + Math.random() * 0.15;
      const dir = Math.random() > 0.5 ? 1 : -1;
      const pts = [
        [sx, sy, Math.min(sz, 0.3)],
        [sx + dir * 0.04, sy + len * 0.6, Math.min(sz + 0.02, 0.35)],
        [sx + dir * 0.06, sy + len, Math.min(sz + 0.04, 0.38)],
      ];
      addMesh(tube(pts, 0.03, 6), i % 3 === 0 ? matH : mat);
    }
    // Side-swept bang (stays above eyes)
    for (let i = 0; i < 5; i++) {
      const bx = -0.2 + i * 0.1;
      const pts = [
        [bx, 0.6, 0.35],
        [bx + 0.25, 0.5, 0.4],
        [bx + 0.4, 0.4, 0.38],
      ];
      addMesh(tube(pts, 0.035, 8), matH);
    }

  } else if (style === 'faux_hawk') {
    // ── Faux hawk: textured volume on top, faded sides ──
    // Faded sides
    for (const s of [-1, 1]) {
      addMesh(new THREE.SphereGeometry(1.03, 12, 8, s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.45),
        matD, [0, 0.08, -0.02]);
    }
    // Textured volume on top — taller than buzzcut, shorter than mohawk
    for (let i = 0; i < 18; i++) {
      const z = -0.5 + (i / 17) * 1.1;
      const height = 0.2 + Math.sin((i / 17) * Math.PI) * 0.3;
      const spread = 0.15 + Math.sin((i / 17) * Math.PI) * 0.1;
      const xOff = (Math.random() - 0.5) * spread;
      const pts = [
        [xOff, 0.25, z],
        [xOff * 0.8, 0.25 + height * 0.6, z],
        [xOff * 0.5, 0.25 + height, z - 0.05],
      ];
      addMesh(tube(pts, 0.06, 6), i % 3 === 0 ? matH : mat);
    }

  } else if (style === 'twists') {
    // ── Two-strand twists ──
    addCap(1.06, Math.PI*0.40, 0.14);
    for (let i = 0; i < 20; i++) {
      const a = (i / 20) * Math.PI * 2;
      const r = 0.85;
      const sx = Math.sin(a) * r;
      const sz = Math.cos(a) * r * 0.7;
      const len = 0.8 + Math.random() * 0.6;
      const tFreq = 4 + Math.random() * 3;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.06) {
        const twist = 0.04 * Math.sin(t * tFreq * Math.PI * 2);
        pts.push([
          sx * (1 - t * 0.1) + twist,
          0.2 - t * len,
          sz * (1 - t * 0.1) + twist * 0.7
        ]);
      }
      addMesh(tube(pts, 0.05, 20), i % 2 === 0 ? mat : matH);
    }

  } else if (style === 'undercut') {
    // ── Undercut: long on top swept back, shaved sides ──
    // Shaved sides (very short)
    for (const s of [-1, 1]) {
      addMesh(new THREE.SphereGeometry(1.03, 12, 8, s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.48),
        matD, [0, 0.08, -0.02]);
    }
    // Long top strands swept backward
    for (let i = 0; i < 14; i++) {
      const bx = -0.5 + (i / 13) * 1.0;
      const pts = [
        [bx, 0.55, 0.6],
        [bx * 0.9, 0.65, 0.2],
        [bx * 0.8, 0.55, -0.3],
        [bx * 0.7, 0.4, -0.7],
      ];
      addMesh(tube(pts, 0.06, 12), i % 3 === 0 ? matH : mat);
    }

  } else if (style === 'curly_long') {
    // ── Long curly / coily hair (sides + back) ──
    addCap(1.1, Math.PI*0.42, 0.16);
    for (let i = 0; i < 20; i++) {
      const a = (i / 20) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.9;
      const sx = Math.sin(a) * r;
      const sz = -Math.abs(Math.cos(a)) * r * 0.7;
      const len = 1.3 + Math.random() * 0.6;
      const curlR = 0.07 + Math.random() * 0.05;
      const curlFreq = 5 + Math.random() * 4;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.05) {
        pts.push([
          sx * (1 + t * 0.12) + Math.sin(t * curlFreq * Math.PI * 2) * curlR,
          0.2 - t * len,
          sz - t * 0.15 + Math.cos(t * curlFreq * Math.PI * 2) * curlR
        ]);
      }
      addMesh(tube(pts, 0.04, 24), i % 3 === 0 ? matH : (i % 3 === 1 ? mat : matD));
    }
    addMesh(new THREE.SphereGeometry(1.1, 12, 10), matH, [0, 0.3, -0.2], null, [1.05, 0.9, 1.0]);

  } else if (style === 'spiky') {
    // ── Spiky punk hair ──
    addCap(1.05, Math.PI * 0.45, 0.12);
    // Random spikes shooting up and outward
    for (let i = 0; i < 22; i++) {
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.35;
      const r = 1.0;
      const bx = r * Math.sin(phi) * Math.cos(a);
      const by = r * Math.cos(phi) + 0.12;
      const bz = r * Math.sin(phi) * Math.sin(a);
      const spikeLen = 0.3 + Math.random() * 0.4;
      const outward = 0.3 + Math.random() * 0.2;
      const pts = [
        [bx, by, bz],
        [bx * (1 + outward * 0.5), by + spikeLen * 0.6, bz * (1 + outward * 0.3)],
        [bx * (1 + outward), by + spikeLen, bz * (1 + outward * 0.5)],
      ];
      addMesh(tube(pts, 0.04, 6), i % 3 === 0 ? matH : mat);
    }
  }

  return g;
}
