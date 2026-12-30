// Du sens vers le visage : émotions, visèmes, regard. Tout reste subtil.

// Poses par dimension. Pas d'yeux écarquillés, pas de sourire plaqué sur la peine.
export const EMOTIONS = {
  solidarite: { mouthSmileLeft: .16, mouthSmileRight: .20, browInnerUp: .12, jawForward: .12, eyeSquintLeft: .10, eyeSquintRight: .10 },
  empathie: { browInnerUp: .48, mouthSmileLeft: .08, mouthSmileRight: .06, eyeSquintLeft: .16, eyeSquintRight: .16, mouthPressLeft: .08, mouthPressRight: .08 },
  urgence: { browInnerUp: .34, browDownLeft: .30, browDownRight: .34, mouthStretchLeft: .16, mouthStretchRight: .16, eyeSquintLeft: .08, eyeSquintRight: .08 },
  chaleur: { mouthSmileLeft: .42, mouthSmileRight: .38, cheekSquintLeft: .38, cheekSquintRight: .38, eyeSquintLeft: .20, eyeSquintRight: .20, browOuterUpLeft: .10, browOuterUpRight: .10 },
  tristesse: { browInnerUp: .66, mouthFrownLeft: .30, mouthFrownRight: .26, eyeBlinkLeft: .14, eyeBlinkRight: .14, mouthShrugLower: .16 },
  espoir: { browOuterUpLeft: .26, browOuterUpRight: .22, browInnerUp: .26, mouthSmileLeft: .24, mouthSmileRight: .26 },
  determination: { browDownLeft: .40, browDownRight: .36, mouthPressLeft: .28, mouthPressRight: .28, jawForward: .22, eyeSquintLeft: .16, eyeSquintRight: .16 },
  indignation: { browDownLeft: .62, browDownRight: .54, noseSneerLeft: .28, noseSneerRight: .18, mouthFrownLeft: .20, mouthFrownRight: .24, eyeSquintLeft: .22, eyeSquintRight: .22 },
};

// Visèmes produits par src/tts/visemes.py -> formes du modèle.
export const VISEMES = {
  sil: {},
  PP: { viseme_PP: .95, mouthPressLeft: .16, mouthPressRight: .16 },
  FF: { viseme_FF: .95 },
  DD: { viseme_DD: .75, jawOpen: .04 },
  nn: { viseme_nn: .75, jawOpen: .04 },
  kk: { viseme_kk: .70, jawOpen: .05 },
  SS: { viseme_SS: .75 },
  CH: { mouthFunnel: .46, mouthPucker: .16, jawOpen: .05 },
  RR: { viseme_RR: .55, jawOpen: .06 },
  aa: { viseme_aa: .40, jawOpen: .10 },
  E: { viseme_E: .58, jawOpen: .06 },
  I: { viseme_I: .72, mouthStretchLeft: .10, mouthStretchRight: .10 },
  O: { viseme_O: .62, jawOpen: .06 },
  U: { viseme_U: .62, mouthPucker: .42 },
  EU: { viseme_O: .44, mouthFunnel: .26, jawOpen: .05 },
  AN: { viseme_aa: .32, mouthFunnel: .16, jawOpen: .08 },
  ON: { viseme_O: .58, mouthPucker: .30 },
};

export function blendEmotion(scores, strength, into) {
  let total = 0;
  for (const dim in EMOTIONS) total += scores[dim] || 0;
  if (total <= 0) return into;
  for (const dim in EMOTIONS) {
    const w = (scores[dim] || 0) / total * strength;
    if (w > 0) for (const k in EMOTIONS[dim]) into[k] = (into[k] || 0) + EMOTIONS[dim][k] * w;
  }
  return into;
}

// Coarticulation : chaque son commence avant d'être entendu et déborde sur le suivant.
const LEAD = .055, SPREAD = .060;
export function blendVisemes(track, time, cursor, gain, into) {
  while (cursor < track.length - 1 && track[cursor + 1][0] < time - .25) cursor++;
  let sum = 0;
  const active = [];
  for (let i = cursor; i < track.length && track[i][0] < time + .25; i++) {
    const [start, end, name] = track[i];
    const w = Math.min((time + LEAD + SPREAD - start) / (SPREAD * 2), (end + SPREAD - time) / (SPREAD * 2), 1);
    if (w > 0) { active.push([name, w]); sum += w; }
  }
  const norm = gain / Math.max(1, sum);
  for (const [name, w] of active) {
    const shape = VISEMES[name] || VISEMES.sil;
    for (const k in shape) into[k] = (into[k] || 0) + shape[k] * w * norm;
  }
  return cursor;
}
