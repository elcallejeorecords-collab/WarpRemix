import sys
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import *
from audio_engine import Track, Player
from daw_exporter import EXT, export, batch
from waveform_widget import Waveform
from ui_components import LANG, Job, DragButton, panel, button

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("WARP REMIX By Dj Alex Company"); self.resize(1250, 820)
        self.setAcceptDrops(True)
        self.track = self.audio = None; self.player = Player(); self.busy = False
        self.out = str(Path.home() / "WarpRemix")
        root = QWidget(); self.setCentralWidget(root); v = QVBoxLayout(root)

        top = QHBoxLayout(); brand = QLabel("◎ WARP REMIX"); brand.setObjectName("brand")
        top.addWidget(brand); top.addWidget(QLabel("By Dj Alex Company")); top.addStretch()
        self.orig = button("ORIGINAL", lambda: self.mode(False)); self.warped = button("WARPEADO", lambda: self.mode(True))
        for b in (self.orig, self.warped): b.setCheckable(True); top.addWidget(b)
        self.warped.setChecked(True)
        self.bopen = button("ABRIR", self.open_file); top.addWidget(self.bopen)
        self.lang, self.wave_style, self.fmt = QComboBox(), QComboBox(), QComboBox()
        self.lang.addItems(LANG); self.wave_style.addItems(["3 Bandas", "RGB"]); self.fmt.addItems(["WAV", "AIFF", "FLAC"])
        for c in (self.lang, self.wave_style, self.fmt): top.addWidget(c)
        top.addWidget(button("Carpeta…", self.pick_out)); v.addLayout(top)

        nav = QHBoxLayout()
        nav.addWidget(button("◄ 1", lambda: self.shift(-1))); nav.addStretch(); nav.addWidget(button("1 ►", lambda: self.shift(1))); v.addLayout(nav)
        self.wave, self.over = Waveform(), Waveform(True)
        v.addWidget(self.wave, 1); self.status = QLabel(); v.addWidget(self.status)
        z = QHBoxLayout(); z.addWidget(self.over, 1)
        z.addWidget(button("−", lambda: self.zoom(2))); z.addWidget(button("+", lambda: self.zoom(.5)))
        z.addWidget(button("TODO", lambda: self.zoom(0))); z.addWidget(button("QUITAR", self.clear, "red")); v.addLayout(z)
        self.wave.seek.connect(self.seek); self.over.seek.connect(self.seek)

        low = QHBoxLayout(); v.addLayout(low)
        f, a = panel("DATOS DE VUELO"); low.addWidget(f, 1)
        self.bpm = QDoubleSpinBox(); self.bpm.setRange(40, 250); self.bpm.setSuffix(" BPM"); self.bpm.setKeyboardTracking(False)
        self.kind = QComboBox(); self.kind.addItems(["TEMA COMPLETO", "VOZ", "DISCURSO"]); self.info = QLabel()
        for x in (self.bpm, self.kind, self.info): a.addWidget(x)
        self.master = QCheckBox("Carpeta: forzar este BPM en todas"); a.addWidget(self.master)
        self.bpm.valueChanged.connect(self.rebuild); self.kind.activated.connect(self.set_kind)

        f, m = panel("MOTOR WARP"); low.addWidget(f, 1)
        self.play = button("PLAY", self.toggle, "play"); m.addWidget(self.play, 0, Qt.AlignCenter)
        self.clock = QLabel("0:00.0"); self.clock.setObjectName("big"); m.addWidget(self.clock, 0, Qt.AlignCenter)
        for name, attr, val in (("METRÓNOMO", "click", 50), ("MÚSICA", "music", 80)):
            row = QHBoxLayout(); on = QCheckBox(name); on.setChecked(True); s = QSlider(Qt.Horizontal); s.setValue(val)
            def upd(_=0, attr=attr, on=on, s=s): setattr(self.player, attr, s.value() / 100 * on.isChecked())
            on.toggled.connect(upd); s.valueChanged.connect(upd); row.addWidget(on); row.addWidget(s); m.addLayout(row)

        f, l = panel("LANZAMIENTO"); low.addWidget(f, 1)
        self.send = button("", self.render, "amber", DragButton); self.bexp = button("", self.render); self.bbatch = button("", self.folder)
        self.note = QLabel("Primero exporta; después arrastra el botón ámbar."); self.note.setWordWrap(True)
        for x in (self.send, self.bexp, self.bbatch, self.note): l.addWidget(x)

        self.lang.currentTextChanged.connect(self.translate); self.translate("Español")
        self.wave_style.currentIndexChanged.connect(self.restyle)
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(16)

    def translate(self, name):
        for b, t in zip((self.bopen, self.bexp, self.send, self.bbatch), LANG[name]): b.setText(t)

    def restyle(self, i):
        for w in (self.wave, self.over): w.style3 = i == 0; w.update()

    def job(self, fn, then):
        if self.busy: return
        self.busy = True; self.centralWidget().setEnabled(False); self.note.setText("Procesando…")
        def end(): self.busy = False; self.centralWidget().setEnabled(True)
        j = Job(fn, self)
        j.done.connect(lambda r: (end(), self.note.setText("Listo."), then(r)))
        j.fail.connect(lambda e: (end(), self.note.setText(e), QMessageBox.warning(self, "Error", e)))
        j.start()

    def open_file(self):
        p, _ = QFileDialog.getOpenFileName(self, "Abrir", "", "Audio (*.wav *.aif *.aiff *.flac *.mp3)")
        if p: self.load(p)

    def load(self, path):
        def then(t):
            self.track = t; self.kind.setCurrentText(t.kind)
            self.bpm.blockSignals(True); self.bpm.setValue(t.bpm); self.bpm.blockSignals(False)
            self.rebuild()
        self.job(lambda: Track(path), then)

    def rebuild(self, *_):
        t = self.track
        if not t: return
        self.player.stop(); self.send.file = None; self.audio = None
        warped, bpm = self.warped.isChecked(), self.bpm.value()
        def make():
            if warped: return t.warp(bpm)
            return t.y, t.beats[t.one:]
        def then(r):
            y, beats = self.audio = r
            self.player.load(y, t.sr, beats)
            for w in (self.wave, self.over): w.head = 0; w.load(y, t.sr, beats)
            self.info.setText(f"DERIVA: {t.drift}\nEL 1: a los {t.first_time():.2f} s\nMARCADORES: {len(beats)}\nCompás 4/4")
        self.job(make, then)

    def mode(self, warped):
        self.orig.setChecked(not warped); self.warped.setChecked(warped); self.rebuild()

    def shift(self, n):
        if self.track: self.track.shift(n); self.rebuild()

    def set_kind(self, _):
        if self.track: self.track.kind = self.kind.currentText(); self.rebuild()

    def zoom(self, k):
        d = self.wave.dur or 16
        self.wave.span = min(max(self.wave.span * k, 2), d * 2) if k else d * 2
        self.over.window_span = self.wave.span

    def seek(self, t):
        if self.audio: self.player.pos = int(t * self.track.sr)

    def toggle(self):
        self.player.toggle()

    def tick(self):
        if self.busy or getattr(self.wave, "loading", False):
            self.wave.loading = self.busy
            self.wave.update()
        on = bool(self.player.stream and self.player.stream.active)
        self.play.setText("PAUSA" if on else "PLAY")
        if not self.audio: return
        now = self.player.pos / self.track.sr
        for w in (self.wave, self.over): w.head = now; w.update()
        self.clock.setText(f"{int(now//60)}:{now%60:04.1f}")
        n = max(int((self.wave.beats <= now).sum()) - 1, 0)
        self.status.setText(f"{'WARPEADO' if self.warped.isChecked() else 'ORIGINAL'}   COMPÁS {n//4+1}  PULSO {n%4+1}   {self.bpm.value():.2f} BPM   Total {self.wave.dur:.1f} s")

    def render(self):
        if not self.audio or not self.warped.isChecked():
            self.note.setText("Abre una pista y activa WARPEADO."); return
        t, (y, beats), fmt = self.track, self.audio, self.fmt.currentText()
        bpm = self.bpm.value() if len(beats) else t.bpm
        def then(p): self.send.file = p; self.note.setText(f"Guardado: {p}\nArrastra el botón ámbar al Playlist.")
        self.job(lambda: export(y, t.sr, t.path, bpm, self.out, fmt), then)

    def pick_out(self):
        self.out = QFileDialog.getExistingDirectory(self, "Exportar en", self.out) or self.out

    def folder(self, path=None):
        path = path or QFileDialog.getExistingDirectory(self, "Carpeta de pistas")
        if not path: return
        files = sorted(str(f) for f in Path(path).iterdir() if f.suffix.lower() in EXT)
        bpm = self.bpm.value() if self.master.isChecked() else None
        out, fmt = self.out, self.fmt.currentText()
        self.job(lambda: batch(files, out, fmt, bpm),
                 lambda r: QMessageBox.information(self, "Lote", f"{r[0]} exportadas en {out}\n" + "\n".join(r[1][:10])))

    def clear(self):
        self.player.stop(); self.track = self.audio = self.send.file = None
        self.wave.clear(); self.over.clear(); self.info.clear(); self.status.clear()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and e.source() is None: e.acceptProposedAction()

    def dropEvent(self, e):
        p = Path(e.mimeData().urls()[0].toLocalFile())
        if p.is_dir(): self.folder(str(p))
        elif p.suffix.lower() in EXT: self.load(str(p))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet((Path(__file__).parent / "styles.qss").read_text(encoding="utf-8"))
    w = Main(); w.show(); sys.exit(app.exec())
