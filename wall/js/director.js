// La mise en scène : qui dort, qui s'éveille, qui parle, qui laisse sa place.
import * as THREE from 'three';

const CALL_TIME = 1.7;       // regarder un visage si longtemps le fait parler
const RENEW_EVERY = 22;      // un visage au repos devient quelqu'un d'autre
const CLOSE = 1.3;           // distance maximale du point regardé, en unités de la scène
const APPROACH_AFTER = 16;   // devant la caméra, un visage finit par s'adresser au visiteur

function shuffle(list) {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export class Director {
  constructor({ busts, messages, speech, visitors, onSpeak, onSilence }) {
    Object.assign(this, { busts, messages, speech, visitors, onSpeak, onSilence });
    this.queue = [];
    this.speaker = null;
    this.pending = null;
    this.called = null;
    this.callProgress = 0;
    this.selected = -1;
    this.time = 0;
    this.quietSince = 0;
    this.nextRenewal = RENEW_EVERY;
    this.nextDream = 4;
    this.point = new THREE.Vector3();
    for (const bust of busts) bust.become(this.#next(bust), true);
  }

  // Tout le monde passe avant qu'un témoignage ne revienne.
  #next(bust) {
    const shown = new Set(this.busts.map((b) => b.message?.id));
    if (!this.queue.some((m) => !shown.has(m.id))) this.queue = shuffle(this.messages);
    let index = this.queue.findIndex((m) => !shown.has(m.id));
    if (index < 0) index = 0;
    const [message] = this.queue.splice(index, 1);
    bust.heard = false;
    bust.since = this.time;
    return message;
  }

  async speak(bust) {
    if (this.speaker === bust || this.pending === bust) return this.silence();
    if (bust.morphing < 1) return;
    this.pending = bust;
    this.#release();
    const half = this.halfWidth || 1;
    try {
      const started = await this.speech.play(bust.message, THREE.MathUtils.clamp(bust.slot.x / half, -1, 1) * .8);
      if (!started || this.pending !== bust) return;
      this.speaker = bust;
      bust.heard = true;
      this.onSpeak(bust);
    } catch (error) {
      console.error(error);
    } finally {
      if (this.pending === bust) this.pending = null;
    }
  }

  silence() {
    this.pending = null;
    this.speech.stop();
    this.#release();
  }

  #release() {
    if (!this.speaker) return;
    this.speaker.leaveAt = this.time + 5;
    this.speaker = null;
    this.quietSince = this.time;
    this.onSilence();
  }

  update(dt) {
    this.time += dt;
    const now = this.time, people = this.visitors.current(now);
    const present = people.length > 0;
    const face = this.speaker ? this.speech.sample() : null;
    if (this.speaker && !face) this.#release();

    this.#listenForCall(dt, people);
    this.#renew(now, present);
    if (!present && !this.speaker && now > this.nextDream) {
      // Sans visiteur, le chœur dort ; parfois quelqu'un ouvre les yeux.
      const bust = this.busts[Math.floor(Math.random() * this.busts.length)];
      bust.dreamUntil = now + 5 + Math.random() * 5;
      bust.dreamLook = { x: (Math.random() - .5) * 3, y: (Math.random() - .4) * .7 };
      this.nextDream = now + 3 + Math.random() * 6;
    }

    this.busts.forEach((bust, i) => {
      const goal = bust.goal, speaking = bust === this.speaker, waiting = bust === this.pending;
      const called = bust === this.called ? this.callProgress : 0;
      const nearest = people.reduce((best, p) => (!best || Math.abs(p.x - bust.slot.x) < Math.abs(best.x - bust.slot.x) ? p : best), null);
      let expression = { scores: bust.message.mood, strength: .32 };

      if (speaking) {
        Object.assign(goal, { awake: 1, presence: 1.22, warmth: 1, forward: 1, energy: .35 + face.loudness * .65 });
        expression = face;
        // On regarde la personne, puis on cherche ses mots.
        const away = Math.sin(now * .53 + bust.phase) > .82;
        if (nearest) this.point.set(nearest.x + (away ? .7 : 0), nearest.y + (away ? -.35 : 0), nearest.z);
        else this.point.set(bust.slot.x + (away ? .6 : 0), away ? -.3 : 0, 2.4);
        this.point.z = Math.min(this.point.z, CLOSE);
      } else if (this.speaker) {
        // Les autres écoutent, et vérifient parfois que le visiteur écoute aussi.
        Object.assign(goal, { awake: .94, presence: .34, warmth: .25, forward: 0, energy: 0 });
        expression = { scores: face?.scores || {}, strength: .4 };
        const glance = nearest && Math.sin(now * .37 + bust.phase * 3) > .86;
        if (glance) this.point.set(nearest.x, nearest.y, nearest.z);
        else this.point.set(this.speaker.slot.x, this.speaker.slot.y + .05, this.speaker.slot.z + .55);
      } else if (present) {
        const near = Math.exp(-(((nearest.x - bust.slot.x) / .75) ** 2));
        Object.assign(goal, {
          awake: 1, presence: .58 + .28 * near + .25 * called + (waiting ? .3 : 0),
          warmth: .35 + .5 * called, forward: called * .4 + (waiting ? .5 : 0), energy: 0,
        });
        // L'éveil se propage de proche en proche autour du visiteur.
        if (now - (this.arrivedAt ?? now) < Math.abs(nearest.x - bust.slot.x) * .9) goal.awake = bust.awake > .5 ? 1 : 0;
        // Distance de théâtre : plus courte que la vraie, pour que le suivi se voie de loin.
        this.point.set(nearest.x, nearest.y, Math.min(nearest.z, CLOSE));
      } else {
        const dreaming = now < (bust.dreamUntil || 0);
        Object.assign(goal, { awake: dreaming ? .9 : 0, presence: dreaming ? .5 : .30, warmth: .2, forward: 0, energy: 0 });
        if (dreaming) this.point.set(bust.slot.x + bust.dreamLook.x, bust.dreamLook.y, 2);
      }
      if (i === this.selected && !speaking) { goal.presence += .3; goal.warmth = .9; }
      if (bust.morphing < 1) { goal.awake = 0; goal.presence = .16; }
      if (present !== this.wasPresent) this.arrivedAt = now;

      bust.lookAt(this.point);
      bust.update(dt, expression);
    });
    this.wasPresent = present;
  }

  #nearestTo(x, y, reach) {
    let best = null, distance = reach;
    for (const bust of this.busts) {
      const d = Math.hypot(bust.slot.x - x, (bust.slot.y + .06 - y) * .45);
      if (d < distance) { distance = d; best = bust; }
    }
    return best;
  }

  // Seule la caméra « appelle » du regard : à la souris ou au doigt, on touche.
  #listenForCall(dt, people) {
    const gaze = this.visitors.camera && !this.pending ? people.find((p) => !p.pointer) : null;
    if (!gaze || this.speaker) { this.called = null; this.callProgress = 0; return; }
    // L'inclinaison de la tête est bien moins précise que sa rotation.
    const bust = this.#nearestTo(gaze.aimX, THREE.MathUtils.clamp(gaze.aimY, -.2, .25), .3);
    if (bust !== this.called) { this.called = bust; this.callProgress = 0; }
    const rested = this.time - this.quietSince > 3;
    if (bust && rested && !bust.heard && bust.morphing >= 1) {
      this.callProgress = Math.min(1, this.callProgress + dt / CALL_TIME);
      if (this.callProgress >= 1) { this.callProgress = 0; this.speak(bust); }
    } else if (this.time - this.quietSince > APPROACH_AFTER) {
      const free = this.busts.filter((b) => !b.heard && b.morphing >= 1)
        .sort((a, b) => Math.abs(a.slot.x - gaze.x) - Math.abs(b.slot.x - gaze.x));
      if (free[0]) this.speak(free[0]);
    }
  }

  #renew(now, present) {
    for (const bust of this.busts) {
      if (bust.leaveAt && now > bust.leaveAt && bust !== this.speaker && bust !== this.pending) {
        bust.leaveAt = 0;
        bust.become(this.#next(bust));
      }
    }
    if (now < this.nextRenewal || this.speaker || this.pending) return;
    this.nextRenewal = now + RENEW_EVERY * (present ? 1.6 : .6);
    const candidates = this.busts.filter((b) => b.morphing >= 1 && b !== this.called && now - (b.since || 0) > RENEW_EVERY);
    if (candidates.length) {
      const bust = candidates[Math.floor(Math.random() * candidates.length)];
      bust.become(this.#next(bust));
    }
  }
}
