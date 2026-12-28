from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import soundfile as sf
from audio_engine import Track

EXT = {".wav", ".aif", ".aiff", ".flac", ".mp3"}

def export(y, sr, source, bpm, folder, fmt="WAV"):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    base = f"{Path(source).stem}_{bpm:.2f}bpm"
    out, n = folder / f"{base}.{fmt.lower()}", 2
    while out.exists():
        out, n = folder / f"{base}_{n}.{fmt.lower()}", n + 1
    sf.write(out, y.clip(-1, 1), sr, subtype="PCM_24", format=fmt)
    return str(out)

def batch(paths, folder, fmt, master_bpm=None):
    """Hasta 200 pistas. master_bpm=None conserva el BPM de cada una."""
    def one(p):
        t = Track(p); bpm = master_bpm or t.bpm
        y, beats = t.warp(bpm)
        return export(y, t.sr, p, bpm if len(beats) else t.bpm, folder, fmt)
    ok, errors = 0, []
    with ThreadPoolExecutor(4) as pool:
        jobs = {pool.submit(one, p): p for p in paths[:200]}
        for j in as_completed(jobs):
            try: j.result(); ok += 1
            except Exception as e: errors.append(f"{Path(jobs[j]).name}: {e}")
    return ok, errors
