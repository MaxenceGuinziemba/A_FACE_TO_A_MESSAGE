// Qui est là ? Caméra (analyse locale, rien n'est enregistré) et pointeur.
//
// MediaPipe ne voit un visage que s'il occupe environ 12 % de la largeur : à peine
// un mètre avec une webcam. On balaie donc l'image par fenêtres pour trouver les
// gens jusqu'à 2,5 m environ, puis on suit chacun dans une fenêtre centrée sur lui.
const FOCAL = .78;         // focale / largeur d'image (webcam d'environ 65°)
const FACE_WIDTH = .145;   // largeur moyenne d'un visage, en mètres
const WINDOW = 480, FORGET = 1.4;

export function scanWindows(width, height) {
  const size = Math.min(WINDOW, width, height), steps = Math.max(1, Math.ceil((width - size) / (size * .56)));
  const windows = [{ x: 0, y: 0, w: width, h: height }];
  for (let i = 0; i <= steps; i++) windows.push({ x: (width - size) * i / steps, y: (height - size) * .35, w: size, h: size });
  return windows;
}

// Du visage dans l'image à la personne devant l'écran (mètres, vue miroir).
export function locate({ cx, cy, size }, matrix, width, height, cameraHeight) {
  const focal = width * FOCAL, z = focal * FACE_WIDTH / size;
  const x = -(cx - width / 2) * z / focal, dy = -(cy - height / 2) * z / focal;
  // Dans une fenêtre centrée, un visage « de face » regarde la caméra, pas droit devant.
  const yaw = Math.atan2(-matrix[8], matrix[10]) - Math.atan2(x, z);
  const pitch = Math.atan2(matrix[9], matrix[10]) - Math.atan2(dy, z);
  const limit = (a) => Math.tan(Math.max(-1.1, Math.min(1.1, a)));
  return { x, y: dy + cameraHeight, z, aimX: x + z * limit(yaw), aimY: dy + cameraHeight + z * limit(pitch) };
}

export class Visitors {
  constructor() {
    this.people = [];        // { x, y, z, aimX, aimY } en unités de la scène
    this.tracks = [];
    this.pointer = null;
    this.pointerAt = -Infinity;
    this.camera = false;
  }

  movePointer(x, y, now) {
    this.pointer = { x, y, z: .95, aimX: x, aimY: y, pointer: true };
    this.pointerAt = now;
  }

  current(now) {
    if (this.people.length) return this.people;
    return this.pointer && now - this.pointerAt < 25 ? [this.pointer] : [];
  }

  // screenWidth : largeur réelle de l'écran en mètres. La caméra est au-dessus, au centre.
  async startCamera(screenWidth, getBounds, delegate = 'GPU') {
    const { FaceLandmarker, FilesetResolver } = await import('../vendor/mediapipe/vision_bundle.mjs');
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' }, audio: false,
    });
    try {
      const files = await FilesetResolver.forVisionTasks(new URL('../vendor/mediapipe/wasm', import.meta.url).href);
      const options = (device) => ({
        baseOptions: { modelAssetPath: new URL('../vendor/mediapipe/face_landmarker.task', import.meta.url).href, delegate: device },
        runningMode: 'IMAGE', numFaces: 4, outputFacialTransformationMatrixes: true,
      });
      this.make = async (device) => { this.detector = await FaceLandmarker.createFromOptions(files, options(device)); this.device = device; };
      await this.make(delegate).catch(() => this.make('CPU'));
      this.video = Object.assign(document.createElement('video'), { srcObject: stream, muted: true, playsInline: true });
      await this.video.play();
    } catch (error) {
      stream.getTracks().forEach((t) => t.stop());
      throw error;
    }
    this.stream = stream;
    this.canvas = new OffscreenCanvas(WINDOW, WINDOW);
    this.context = this.canvas.getContext('2d', { willReadFrequently: delegate === 'CPU' });
    this.camera = true;
    this.turn = 0;
    this.startedAt = performance.now();
    this.everSeen = false;
    stream.getVideoTracks()[0].addEventListener('ended', () => this.stopCamera());

    const tick = () => {
      if (!this.camera) return;
      if (this.video.readyState >= 2 && !document.hidden) this.#look(screenWidth, getBounds());
      this.timer = setTimeout(tick, this.device === 'CPU' ? 80 : 45);
    };
    tick();
    // Sur certaines cartes graphiques, MediaPipe tourne sans jamais rien voir : on passe au processeur.
    this.rescue = setInterval(async () => {
      if (!this.camera || this.everSeen || this.device === 'CPU') { clearInterval(this.rescue); return; }
      if (performance.now() - this.startedAt < 8000) return;
      clearInterval(this.rescue);
      const previous = this.detector;
      await this.make('CPU').then(() => previous.close(), (error) => console.warn('Suivi CPU indisponible', error));
    }, 1000);
  }

  #detect(area) {
    const scale = Math.min(1, WINDOW / area.w);
    const w = Math.round(area.w * Math.max(scale, area.w < WINDOW ? WINDOW / area.w : 0)), h = Math.round(w * area.h / area.w);
    if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
    this.context.fillStyle = '#777';
    this.context.fillRect(0, 0, w, h);
    this.context.drawImage(this.video, area.x, area.y, area.w, area.h, 0, 0, w, h);
    const { faceLandmarks, facialTransformationMatrixes } = this.detector.detect(this.canvas);
    return faceLandmarks.map((marks, i) => {
      const at = (k) => [area.x + marks[k].x * area.w, area.y + marks[k].y * area.h];
      const [left, right, top, chin] = [234, 454, 10, 152].map(at);
      return {
        cx: (left[0] + right[0]) / 2, cy: (top[1] + chin[1]) / 2,
        // De profil, la largeur s'écrase : la hauteur prend le relais.
        size: Math.max(Math.hypot(left[0] - right[0], left[1] - right[1]), Math.hypot(top[0] - chin[0], top[1] - chin[1]) * .76),
        matrix: facialTransformationMatrixes[i].data,
      };
    });
  }

  #look(screenWidth, bounds) {
    const { videoWidth: width, videoHeight: height } = this.video, now = performance.now() / 1000;
    const turn = this.turn++;
    this.tracks = this.tracks.filter((t) => now - t.seen < FORGET);
    const followed = this.tracks.length && turn % 3 ? this.tracks[turn % this.tracks.length] : null;

    if (followed) {
      const side = Math.min(height, followed.size * 3.2);
      const faces = this.#detect({ x: followed.cx - side / 2, y: followed.cy - side / 2, w: side, h: side });
      const face = faces.sort((a, b) => Math.hypot(a.cx - followed.cx, a.cy - followed.cy) - Math.hypot(b.cx - followed.cx, b.cy - followed.cy))[0];
      if (face) {
        Object.assign(followed, { cx: face.cx, cy: face.cy, size: face.size, seen: now });
        const scale = bounds.width / screenWidth, metres = screenWidth * bounds.height / bounds.width;
        const place = locate(face, face.matrix, width, height, metres / 2);
        for (const k in place) {
          const value = place[k] * scale, ease = k.startsWith('aim') ? .3 : .5;
          followed.person[k] = followed.person[k] === undefined ? value : followed.person[k] + (value - followed.person[k]) * ease;
        }
      }
    } else {
      const windows = scanWindows(width, height);
      this.scan = ((this.scan ?? -1) + 1) % windows.length;
      for (const face of this.#detect(windows[this.scan])) {
        const known = this.tracks.some((t) => Math.hypot(t.cx - face.cx, t.cy - face.cy) < Math.max(t.size, face.size) * .8);
        if (!known && this.tracks.length < 4) this.tracks.push({ cx: face.cx, cy: face.cy, size: face.size, seen: now, person: {} });
      }
    }
    if (this.tracks.length) this.everSeen = true;
    this.people = this.tracks.map((t) => t.person).filter((p) => p.x !== undefined);
  }

  stopCamera() {
    this.camera = false;
    clearTimeout(this.timer);
    clearInterval(this.rescue);
    this.stream?.getTracks().forEach((t) => t.stop());
    this.detector?.close();
    this.detector = this.stream = this.video = null;
    this.people = [];
    this.tracks = [];
  }
}
