# WARP REMIX By Dj Alex Company
Estructura: main.py, audio_engine.py, daw_exporter.py, waveform_widget.py, ui_components.py, styles.qss

1. Instala Python 3.11+.
2. Instala Rubber Band (obligatorio para warpear). macOS: `brew install rubberband`.
   Windows: descarga la utilidad de línea de comandos de breakfastquay.com/rubberband y añade su carpeta al PATH.
3. `python -m venv .venv` y actívalo (`.venv\Scripts\activate` o `source .venv/bin/activate`).
4. `pip install -r requirements.txt`
5. `python main.py`

Compilar (en el mismo sistema de destino):
Windows: `pyinstaller --windowed --name WarpRemix --collect-all librosa --add-data "styles.qss;." main.py`
macOS: igual, con `"styles.qss:."`
El ejecutable no incluye Rubber Band: debe estar en el PATH.
