// ─── Rhubarb viseme lip sync ───
// Dependencies (globals): analyser, freqData, audioCtx, lerp, LIPSYNC

const MOUTH_TARGETS = ['jawOpen','mouthOpen','mouthClose','mouthFunnel','mouthPucker',
  'mouthStretch_L','mouthStretch_R','mouthPress_L','mouthPress_R',
  'mouthShrugUpper','mouthShrugLower','mouthRollLower','mouthSmile_L','mouthSmile_R'];

// Rhubarb mouth shapes → ARKit morph target weights
const VISEME_MAP = {
  'X': { },  // silence / repos
  'A': { mouthClose: 0.5, mouthPress_L: 0.3, mouthPress_R: 0.3 },  // M, B, P — lèvres fermées
  'B': { jawOpen: 0.18, mouthOpen: 0.12, mouthShrugUpper: 0.1 },  // K, S, T — légèrement ouvert
  'C': { jawOpen: 0.5, mouthOpen: 0.4, mouthStretch_L: 0.25, mouthStretch_R: 0.25 },  // EH, AH — ouvert étiré
  'D': { jawOpen: 0.7, mouthOpen: 0.6, mouthStretch_L: 0.3, mouthStretch_R: 0.3 },  // AA — grand ouvert
  'E': { jawOpen: 0.35, mouthFunnel: 0.55, mouthPucker: 0.35 },  // ER, OW — arrondi
  'F': { jawOpen: 0.12, mouthShrugUpper: 0.5, mouthRollLower: 0.3 },  // F, V — dents/lèvre
  'G': { jawOpen: 0.25, mouthOpen: 0.18, mouthShrugLower: 0.35 },  // G, K vélaire
  'H': { jawOpen: 0.45, mouthOpen: 0.35, mouthSmile_L: 0.15, mouthSmile_R: 0.15 },  // L — voyelle longue
};

// Lookup current viseme from Rhubarb timeline at a given time
function getVisemeAtTime(cues, time) {
  if (!cues || cues.length === 0) return 'X';
  // Binary search
  let lo = 0, hi = cues.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (cues[mid].start <= time) lo = mid;
    else hi = mid - 1;
  }
  if (time >= cues[lo].start && time < cues[lo].end) return cues[lo].value;
  return 'X';
}

// Smoothed viseme state per morph target
const visemeState = {};
MOUTH_TARGETS.forEach(t => visemeState[t] = 0);
let currentViseme = 'X';

// Spectral analysis — drives intensity and supplements viseme shapes
const spectralState = {
  energy: 0, low: 0, mid: 0, high: 0, sibilant: 0,
  prevEnergy: 0, energyDelta: 0,
};

function analyzeSpectrum() {
  if (!analyser) return spectralState;
  analyser.getByteFrequencyData(freqData);
  const nyquist = audioCtx.sampleRate / 2;
  const binHz = nyquist / freqData.length;
  function bandEnergy(loHz, hiHz) {
    const loBin = Math.max(1, Math.floor(loHz / binHz));
    const hiBin = Math.min(freqData.length - 1, Math.ceil(hiHz / binHz));
    let sum = 0;
    for (let i = loBin; i <= hiBin; i++) sum += freqData[i];
    return sum / ((hiBin - loBin + 1) * 255);
  }
  const s = spectralState;
  s.energy = lerp(s.energy, Math.min(1, bandEnergy(80, 5000) * 2.5), 0.3);
  s.low = lerp(s.low, Math.min(1, bandEnergy(200, 800) * 2.8), 0.25);
  s.mid = lerp(s.mid, Math.min(1, bandEnergy(800, 2500) * 3.0), 0.28);
  s.high = lerp(s.high, Math.min(1, bandEnergy(2500, 5000) * 3.5), 0.22);
  s.sibilant = lerp(s.sibilant, Math.min(1, bandEnergy(4000, 8000) * 4.0), 0.2);
  s.energyDelta = s.energy - s.prevEnergy;
  s.prevEnergy = s.energy;
  return s;
}

function updateViseme(audioStem, audioEl) {
  const cues = LIPSYNC[audioStem];
  if (!cues || !audioEl) return;
  const time = audioEl.currentTime;
  currentViseme = getVisemeAtTime(cues, time);
  const targets = VISEME_MAP[currentViseme] || {};
  // Viseme shape modulated by spectral energy — shape from Rhubarb, intensity from audio
  const energy = Math.max(0.4, Math.min(1.3, spectralState.energy * 2.0 + 0.3));
  const smoothing = 0.3;
  MOUTH_TARGETS.forEach(t => {
    const goal = (targets[t] || 0) * energy;
    visemeState[t] = visemeState[t] * (1 - smoothing) + goal * smoothing;
  });
}
