import math, time
import numpy as np
from scipy.signal import butter, sosfilt
from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

HOP = 256

class Waveform(QWidget):
    seek = Signal(float)
    def __init__(self, overview=False):
        super().__init__()
        self.overview, self.style3, self.peaks = overview, True, None
        self.head, self.span, self.beats, self.dur = 0., 16., [], 0.
        self.setMinimumHeight(54 if overview else 280)

    def load(self, y, sr, beats):
        m = y.mean(1); idx = np.arange(0, len(m), HOP)
        bands = []
        for cut, kind in ((200, "lowpass"), ([200, 2500], "bandpass"), (2500, "highpass")):
            f = sosfilt(butter(4, cut, kind, fs=sr, output="sos"), m)
            bands.append(np.maximum.reduceat(np.abs(f), idx))
        self.peaks = np.array(bands) / (max(map(np.max, bands)) + 1e-9)
        self.rate, self.dur, self.beats = sr / HOP, len(m) / sr, beats
        self.update()

    def clear(self):
        self.peaks, self.dur, self.beats = None, 0, []; self.update()

    def view(self):
        if self.overview: return 0, max(self.dur, .1)
        return self.head - self.span / 2, self.span

    def paintEvent(self, _):
        p = QPainter(self); w, h = self.width(), self.height(); p.fillRect(self.rect(), QColor("#070b0f"))
                if getattr(self, "loading", False):
            t = time.monotonic()
            for i, x in enumerate(range(0, w, 9)):
                a = abs(math.sin(t*4 + i*.35) * math.sin(t*1.7 + i*.11))
                bar = int(6 + a * h * .6)
                p.fillRect(x, (h - bar) // 2, 5, bar, QColor(53, 224, 238, 60 + int(150*a)))
            scan = int((t * .45 % 1) * w)
            p.fillRect(scan, 0, 3, h, QColor("#ffa31f"))
            p.fillRect(w//2 - 110, h//2 - 18, 220, 36, QColor("#070b0f"))
            p.setPen(QColor("white"))
            p.drawText(self.rect(), Qt.AlignCenter, "PROCESANDO AUDIO" + "." * (int(t*3) % 4))
            return
        if self.peaks is None:
            p.setPen(QColor("#7d8b96")); p.drawText(self.rect(), Qt.AlignCenter, "Arrastra audio o una carpeta aquí"); return
        t0, span = self.view(); mid = h / 2
        edges = ((t0 + np.arange(w + 1) / w * span) * self.rate).astype(int)
        for x in range(w):
            a, b = max(edges[x], 0), min(max(edges[x+1], edges[x] + 1), self.peaks.shape[1])
            if a >= b: continue
            lo, md, hi = self.peaks[:, a:b].max(1)
            if self.style3:
                for v, c in ((lo, "#ff9a1f"), (md, "#8fe04a"), (hi, "#c8fbff")):
                    p.setPen(QColor(c)); p.drawLine(x, int(mid - v*mid*.8), x, int(mid + v*mid*.8))
            else:
                top = max(lo, md, hi); k = 255 / (top + 1e-9)
                p.setPen(QColor(int(lo*k), int(md*k), int(hi*k))); p.drawLine(x, int(mid - top*mid*.8), x, int(mid + top*mid*.8))
        cyan = QColor("#35e0ee")
        if not self.overview:
            for i, b in enumerate(self.beats):
                x = (b - t0) / span * w
                if not 0 <= x <= w: continue
                down = i % 4 == 0
                p.setPen(QPen(QColor(53, 224, 238, 150 if down else 45), 1)); p.drawLine(int(x), 22, int(x), h)
                r = 7 if down else 2; p.setPen(QPen(cyan, 2))
                p.drawPolygon(QPolygonF([QPointF(x, 12-r), QPointF(x+r, 12), QPointF(x, 12+r), QPointF(x-r, 12)]))
                if down: p.drawText(int(x) + 11, 16, str(i//4 + 1))
        x = int((self.head - t0) / span * w)
        p.setPen(QPen(QColor("#ff3b4e"), 2)); p.drawLine(x, 0, x, h)
        if self.overview:
            p.setPen(QColor("#ffb02e")); shown = self.window_span
            p.drawRect(int((self.head - shown/2) / span * w), 1, int(shown / span * w), h - 3)

    window_span = 16.

    def mousePressEvent(self, e):
        t0, span = self.view()
        self.seek.emit(min(max(t0 + e.position().x() / self.width() * span, 0), self.dur))
