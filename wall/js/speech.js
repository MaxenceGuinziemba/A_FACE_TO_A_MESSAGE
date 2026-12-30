// La parole : audio, mots qui s'allument, bouche et émotion au même instant.
import { blendVisemes } from './expression.js';

const PAGE = 62;   // caractères affichés à la fois
// On coupe de préférence avant ces mots : c'est là que la phrase respire.
const OPENERS = new Set(('et ou mais car donc que qui dont où pour parce si quand lorsque afin sans avec dans ' +
  'chez depuis pendant comme je nous vous il elle ils elles on').split(' '));

export function paginate(words) {
  const size = (list) => list.reduce((n, w) => n + w[0].length + 1, 0);
  const pages = [];
  let page = [];
  words.forEach((word, i) => {
    page.push(word);
    const length = size(page), left = size(words.slice(i + 1));
    const next = (words[i + 1]?.[0] || '').toLowerCase().split(/['’]/)[0];
    const sentence = /[.!?…]$/.test(word[0]) && length > 18;
    const breath = /[,;:)]$/.test(word[0]) && length > PAGE * .5;
    const joint = OPENERS.has(next) && !OPENERS.has(word[0].toLowerCase()) && length > PAGE * .62;
    if (left > 0 && (sentence || ((breath || joint || length > PAGE + 12) && left > 14))) { pages.push(page); page = []; }
  });
  if (page.length) pages.push(page);
  return pages;
}

export class Speech {
  constructor(captionElement) {
    this.caption = captionElement;
    this.cache = new Map();
    this.current = null;
    this.token = 0;
  }

  // À appeler depuis un geste du visiteur (ou en mode kiosque).
  async unlock() {
    this.context ||= new AudioContext({ latencyHint: 'interactive' });
    if (this.context.state !== 'running') await this.context.resume().catch(() => {});
    return this.context.state === 'running';
  }

  async load(message) {
    if (!this.cache.has(message.id)) {
      const promise = fetch(`content/${message.audio}`)
        .then((r) => { if (!r.ok) throw new Error(`Audio introuvable : ${message.audio}`); return r.arrayBuffer(); })
        .then((data) => this.context.decodeAudioData(data));
      promise.catch(() => this.cache.delete(message.id));
      this.cache.set(message.id, promise);
      if (this.cache.size > 24) this.cache.delete(this.cache.keys().next().value);
    }
    return this.cache.get(message.id);
  }

  async play(message, pan) {
    this.stop(.25);
    const token = ++this.token;
    await this.unlock();
    const buffer = await this.load(message);
    if (token !== this.token) return null;   // un autre visage a été choisi entre-temps

    const context = this.context;
    const source = new AudioBufferSourceNode(context, { buffer });
    const gain = new GainNode(context, { gain: 1 });
    const panner = new StereoPannerNode(context, { pan });
    const analyser = new AnalyserNode(context, { fftSize: 512 });
    source.connect(analyser).connect(gain).connect(panner).connect(context.destination);
    const startAt = context.currentTime + .12;
    source.start(startAt);
    this.current = {
      message, source, gain, analyser, startAt, cursor: 0, loudness: 0, page: -1,
      samples: new Float32Array(analyser.fftSize), pages: paginate(message.words), duration: buffer.duration,
    };
    return this.current;
  }

  get time() {
    if (!this.current) return 0;
    const latency = this.context.outputLatency || this.context.baseLatency || 0;
    return this.context.currentTime - this.current.startAt - latency;
  }

  // Renvoie l'état du visage pour cet instant, ou null quand le témoignage est fini.
  sample() {
    const s = this.current;
    if (!s) return null;
    const time = this.time;
    if (time > s.duration + .1) { this.stop(0); return null; }

    s.analyser.getFloatTimeDomainData(s.samples);
    let sum = 0;
    for (const v of s.samples) sum += v * v;
    s.loudness += (Math.min(1, Math.sqrt(sum / s.samples.length) * 6) - s.loudness) * .35;

    const mouth = {};
    s.cursor = blendVisemes(s.message.visemes, time, s.cursor, .72 + .38 * s.loudness, mouth);
    let scores = s.message.mood;
    for (const [at, value] of s.message.emotions) if (time >= at - .25) scores = value;
    this.#showWords(time);
    return { mouth, scores, strength: 1, loudness: s.loudness, time };
  }

  #showWords(time) {
    const s = this.current;
    let page = 0;
    while (page < s.pages.length - 1 && time >= s.pages[page + 1][0][1] - .12) page++;
    if (page !== s.page) {
      s.page = page;
      this.caption.replaceChildren(...s.pages[page].flatMap(([word]) => {
        const span = document.createElement('span');
        span.textContent = word;          // jamais innerHTML : le texte vient du corpus
        return [span, ' '];
      }));
    }
    const spans = this.caption.children;
    s.pages[page].forEach(([, start], i) => spans[i].classList.toggle('said', time >= start - .04));
  }

  stop(fade = .3) {
    this.token++;
    const s = this.current;
    if (!s) return;
    this.current = null;
    const now = this.context.currentTime;
    s.gain.gain.setValueAtTime(1, now);
    s.gain.gain.linearRampToValueAtTime(0, now + Math.max(.01, fade));
    s.source.stop(now + fade + .02);
  }
}
