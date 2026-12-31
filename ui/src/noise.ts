/** The sound of the crowd itself, made on the spot: a murmur that grows with the room, cheers, boos and claps. Off until you turn it up. */
export class Noise {
  private c: AudioContext | null = null; private out!: GainNode; private bed!: GainNode; private tone!: BiquadFilterNode; private hiss!: AudioBuffer; private lastClap = -1;
  volume = 0;
  set(v: number) { this.volume = v; if (v > 0) this.open(); if (this.c) { this.out.gain.setTargetAtTime(v * v * .9, this.c.currentTime, .1); if (v > 0) void this.c.resume(); else setTimeout(() => { if (!this.volume) void this.c?.suspend(); }, 700); } }
  private open() {
    if (this.c) return; const c = (this.c = new AudioContext()), n = c.sampleRate * 4, b = (this.hiss = c.createBuffer(2, n, c.sampleRate));
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); let p = 0; for (let i = 0; i < n; i++) { p = p * .985 + (Math.random() * 2 - 1) * .13; d[i] = p + (Math.random() * 2 - 1) * .12; } for (let i = 0; i < 4000; i++) { const k = i / 4000; d[i] = d[i] * k + d[n - 4000 + i] * (1 - k); } }
    const lid = c.createDynamicsCompressor(); this.out = c.createGain(); this.out.gain.value = 0; this.out.connect(lid); lid.connect(c.destination);
    const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.loopEnd = (n - 4000) / c.sampleRate; this.tone = c.createBiquadFilter(); this.tone.type = "bandpass"; this.tone.frequency.value = 520; this.tone.Q.value = .5; this.bed = c.createGain(); this.bed.gain.value = .05; s.connect(this.tone); this.tone.connect(this.bed); this.bed.connect(this.out); s.start();
  }
  /** Called a few times a second. */
  room(hype: number, fill: number, quiet: boolean) { if (!this.c || !this.volume) return; const t = this.c.currentTime; this.bed.gain.setTargetAtTime((quiet ? .1 : .03 + (hype / 100) * .1) * (.4 + fill * .6), t, .8); this.tone.frequency.setTargetAtTime(420 + hype * 6, t, 1); }
  private voice(at: number, long: number, from: number, to: number, vowel: number[], loud: number, side: number) {
    const c = this.c!, o = c.createOscillator(), g = c.createGain(), pan = c.createStereoPanner(), mix = c.createGain(); o.type = "sawtooth"; o.frequency.setValueAtTime(from, at); o.frequency.linearRampToValueAtTime(to, at + long * .35); o.frequency.linearRampToValueAtTime(to * .86, at + long);
    const wob = c.createOscillator(), wg = c.createGain(); wob.frequency.value = 4.5 + Math.random() * 2; wg.gain.value = from * .018; wob.connect(wg); wg.connect(o.frequency); wob.start(at); wob.stop(at + long + .1);
    for (const f of vowel) { const q = c.createBiquadFilter(); q.type = "bandpass"; q.frequency.value = f * (.92 + Math.random() * .16); q.Q.value = 7; o.connect(q); q.connect(mix); }
    pan.pan.value = side; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(loud, at + .09); g.gain.setValueAtTime(loud, at + long * .55); g.gain.linearRampToValueAtTime(0, at + long); mix.connect(g); g.connect(pan); pan.connect(this.out); o.start(at); o.stop(at + long + .05);
  }
  private air(at: number, long: number, f: number, loud: number) { const c = this.c!, s = c.createBufferSource(), q = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.hiss; s.loop = true; q.type = "bandpass"; q.frequency.value = f; q.Q.value = .7; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(loud, at + .18); g.gain.setTargetAtTime(0, at + long * .45, long * .2); s.connect(q); q.connect(g); g.connect(this.out); s.start(at, Math.random() * 2); s.stop(at + long + .3); }
  cheer(part: number) { if (!this.c || !this.volume) return; const t = this.c.currentTime + .02, n = Math.round(8 + part * 16); this.air(t, 2.8, 1500, .2 + part * .35); for (let i = 0; i < n; i++) { const up = Math.random() > .4, p = up ? 260 + Math.random() * 260 : 140 + Math.random() * 90; this.voice(t + Math.random() * .7, .7 + Math.random() * 1.3, p, p * (1.25 + Math.random() * .4), Math.random() > .5 ? [390, 900, 2600] : [620, 1250, 2700], .05 + part * .04, Math.random() * 1.6 - .8); } }
  boo(part: number) { if (!this.c || !this.volume) return; const t = this.c.currentTime + .02, n = Math.round(6 + part * 16); for (let i = 0; i < n; i++) { const p = 105 + Math.random() * 95; this.voice(t + Math.random() * .5, 1.5 + Math.random() * 1.2, p * 1.08, p * .92, [310, 720, 2300], .06 + part * .05, Math.random() * 1.6 - .8); } this.air(t, 2.4, 380, .12 + part * .2); }
  clap(beat: number) { if (!this.c || !this.volume || Math.floor(beat) === this.lastClap) return; this.lastClap = Math.floor(beat); const t = this.c.currentTime; for (let i = 0; i < 9; i++) this.air(t + Math.random() * .035, .07, 1300 + Math.random() * 900, .3); }
}
