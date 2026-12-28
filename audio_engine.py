import numpy as np, librosa, soundfile as sf, sounddevice as sd, pyrubberband as pyrb

class Track:
    def __init__(self, path):
        if sf.info(path).duration > 1800: raise ValueError("Máximo 30 minutos")
        self.path = path
        self.y, self.sr = sf.read(path, dtype="float32", always_2d=True)
        mono = self.y.mean(1)
        env = librosa.onset.onset_strength(y=mono, sr=self.sr)
        _, self.beats = librosa.beat.beat_track(onset_envelope=env, sr=self.sr, units="time", trim=False)
        self.kind = self.classify(mono)
        d = np.diff(self.beats)
        self.bpm = float(60 / np.median(d)) if len(d) else 120.0
        cv = d.std() / d.mean() if len(d) else 0
        self.drift = "estable" if cv < .02 else "variable" if cv < .06 else "alta deriva"
        # El "1": de las 4 fases, la de ataques graves más fuertes
        low = librosa.onset.onset_strength(y=mono, sr=self.sr, fmax=200)
        fr = librosa.time_to_frames(self.beats, sr=self.sr).clip(0, len(low) - 1)
        self.one = int(np.argmax([low[fr[i::4]].mean() if len(fr[i::4]) else 0 for i in range(4)]))

    def classify(self, mono):
        """Heurística (no es una red neuronal); se puede corregir a mano."""
        s = np.abs(librosa.stft(mono[:self.sr * 90]))
        h, p = librosa.decompose.hpss(s)
        if (p**2).sum() / ((h**2).sum() + (p**2).sum() + 1e-9) > .15: return "TEMA COMPLETO"
        rms = librosa.feature.rms(S=s)[0]
        return "DISCURSO" if np.mean(rms < rms.mean() * .2) > .2 else "VOZ"

    def first_time(self):
        if self.kind == "DISCURSO" or len(self.beats) < 2:
            _, idx = librosa.effects.trim(self.y.mean(1), top_db=35)
            return idx[0] / self.sr
        return float(self.beats[self.one])

    def shift(self, step):
        self.one = int(np.clip(self.one + step, 0, max(0, len(self.beats) - 2)))

    def warp(self, bpm):
        """Devuelve (audio, tiempos de pulso). El 1 queda en la muestra 0."""
        start = int(self.first_time() * self.sr)
        y = self.y[start:]
        if self.kind == "DISCURSO" or len(self.beats) - self.one < 2:
            return y, np.array([])
        src = np.round(self.beats[self.one:] * self.sr).astype(int) - start
        src = src[src < len(y)]
        dst = np.round(np.arange(len(src)) * 60 / bpm * self.sr).astype(int)
        ratio = (dst[-1] - dst[-2]) / (src[-1] - src[-2])
        tmap = list(zip(src.tolist(), dst.tolist()))
        tmap.append((len(y), int(dst[-1] + (len(y) - src[-1]) * ratio)))
        out = pyrb.timemap_stretch(y, self.sr, tmap, rbargs={"--fine": "", "--formant": ""})
        out = out.reshape(len(out), -1).astype("float32")
        return out, np.arange(0, len(out) / self.sr, 60 / bpm)

class Player:
    def __init__(self):
        self.stream, self.pos, self.music, self.click = None, 0, .8, .5

    def load(self, y, sr, beats):
        self.stop()
        self.y = y if y.shape[1] == 2 else np.repeat(y[:, :1], 2, 1)
        self.sr, self.pos = sr, 0
        self.ticks = np.zeros(len(y), "float32")
        t = np.arange(int(.03 * sr)) / sr
        for i, b in enumerate(beats):
            a = int(round(b * sr))
            n = max(0, min(len(t), len(y) - a))
            self.ticks[a:a+n] = (np.sin(2*np.pi*(1760 if i % 4 == 0 else 1100)*t) * np.exp(-t*150))[:n]
        self.stream = sd.OutputStream(samplerate=sr, channels=2, callback=self._cb, latency="low")

    def _cb(self, out, frames, time, status):
        a = self.pos; n = max(0, min(frames, len(self.y) - a))
        out.fill(0)
        out[:n] = np.clip(self.y[a:a+n] * self.music + self.ticks[a:a+n, None] * self.click, -1, 1)
        self.pos = a + n
        if n < frames: raise sd.CallbackStop

    def toggle(self):
        if not self.stream: return False
        if self.stream.active: self.stream.stop(); return False
        self.stream.stop()
        if self.pos >= len(self.y): self.pos = 0
        self.stream.start(); return True

    def stop(self):
        if self.stream: self.stream.close(); self.stream = None
