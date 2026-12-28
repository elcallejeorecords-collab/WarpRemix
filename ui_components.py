from PySide6.QtCore import Qt, QThread, Signal, QUrl, QMimeData
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QPushButton, QFrame, QVBoxLayout, QLabel

LANG = {  # abrir, exportar, enviar, guardar lote
 "Español": ("ABRIR", "EXPORTAR AUDIO", "Arrastrar a FL Studio", "EXPORTAR CARPETA"),
 "English": ("OPEN", "EXPORT AUDIO", "Drag to FL Studio", "EXPORT FOLDER"),
 "Français": ("OUVRIR", "EXPORTER L’AUDIO", "Glisser vers FL Studio", "EXPORTER LE DOSSIER"),
 "中文": ("打开", "导出音频", "拖到 FL Studio", "导出文件夹"),
 "日本語": ("開く", "オーディオ書き出し", "FL Studio へドラッグ", "フォルダー書き出し")}

class Job(QThread):
    done = Signal(object); fail = Signal(str)
    def __init__(self, fn, parent):
        super().__init__(parent); self.fn = fn
    def run(self):
        try: self.done.emit(self.fn())
        except Exception as e: self.fail.emit(str(e))

class DragButton(QPushButton):
    """Arrastra el WAV ya renderizado al Playlist de FL Studio u otro DAW."""
    file = None
    def mouseMoveEvent(self, e):
        if self.file and e.buttons() & Qt.LeftButton:
            data = QMimeData(); data.setUrls([QUrl.fromLocalFile(self.file)])
            drag = QDrag(self); drag.setMimeData(data); drag.exec(Qt.CopyAction)

def panel(title):
    f = QFrame(); f.setObjectName("panel"); v = QVBoxLayout(f)
    t = QLabel(title); t.setObjectName("title"); v.addWidget(t)
    return f, v

def button(text, fn=None, name="", cls=QPushButton):
    b = cls(text); b.setObjectName(name)
    if fn: b.clicked.connect(lambda _=False: fn())
    return b
