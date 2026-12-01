"""Voice audition: the same lines in several Gemini voices -> out/voices/<voice>.mp3 (about $0.01 each)."""
import pathlib, subprocess, sys
import concurrent.futures as cf
import imageio_ffmpeg
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline.core import ROOT, speak, log

LINE = ("He wrote it in eighteen eighty-eight... months before his mind broke for good. "
        "What does not kill me... makes me stronger. "
        "Not a slogan. A scar. And he was asking you a question: what are you willing to survive?")
VOICES = sys.argv[1:] or ["Algenib", "Orus", "Charon", "Alnilam", "Enceladus", "Gacrux"]
out = ROOT / "out/voices"; out.mkdir(parents=True, exist_ok=True)


def one(v):
    w = out / f"{v}.wav"
    if not w.exists(): speak(LINE, w, voice=v)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(w), "-b:a", "160k", str(out / f"{v}.mp3")], check=True)
    return v


with cf.ThreadPoolExecutor(3) as ex:
    for v in ex.map(one, VOICES): log(f"voice sample: {v}")
