"""Transcribe, pick highlights, render 9:16 clips with burned subtitles."""
import subprocess
from pathlib import Path

HOOKS = ("how", "why", "what", "never", "secret", "stop", "imagine", "nobody",
         "the truth", "mistake", "best", "worst", "crazy", "listen", "you ")


def transcribe(video, model_size="base"):
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(video), word_timestamps=True, vad_filter=True)
    return [{"start": s.start, "end": s.end, "text": s.text.strip(),
             "words": [{"start": w.start, "end": w.end, "text": w.word.strip()}
                       for w in (s.words or [])]} for s in segments]


def pick_clips(segs, count=3, min_len=30, max_len=60):
    """Heuristic ranking: strong opening line, lively speech, clean ending."""
    candidates = []
    for i, first in enumerate(segs):
        opening = first["text"].lower()
        hook = 2 * any(h in opening for h in HOOKS) + ("?" in opening) + ("!" in opening)
        words = 0
        for last in segs[i:]:
            length = last["end"] - first["start"]
            if length > max_len:
                break
            words += len(last["words"])
            if length >= min_len:
                ending = last["text"].endswith((".", "?", "!"))
                score = hook * 2 + words / length + ending
                candidates.append((score, first["start"], last["end"], first["text"]))
    chosen = []
    for score, start, end, text in sorted(candidates, reverse=True):
        if all(end <= c["start"] or start >= c["end"] for c in chosen):
            chosen.append({"start": round(start, 2), "end": round(end, 2), "hook": text})
        if len(chosen) == count:
            break
    return sorted(chosen, key=lambda c: c["start"])


def _ts(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def make_ass(segs, start, end, path, max_chars=34):
    """Bold white, black outline, lower third, short chunks (about 2 lines)."""
    words = [w for s in segs for w in s["words"] if w["end"] > start and w["start"] < end]
    chunks, cur = [], []
    for w in words:
        too_long = len(" ".join(x["text"] for x in cur + [w])) > max_chars
        if cur and (too_long or w["start"] - cur[-1]["end"] > 0.8):
            chunks.append(cur)
            cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: Default,Noto Sans,70,&H00FFFFFF,&H00000000,-1,5,0,2,90,90,420

[Events]
Format: Layer, Start, End, Style, Text
"""
    lines = []
    for c in chunks:
        text = " ".join(w["text"] for w in c).replace("{", "(").replace("}", ")")
        a = max(c[0]["start"] - start, 0)
        b = min(c[-1]["end"], end) - start
        lines.append(f"Dialogue: 0,{_ts(a)},{_ts(b)},Default,{text}")
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def render(video, segs, start, end, out):
    out = Path(out).resolve()
    ass = out.with_suffix(".ass")
    make_ass(segs, start, end, ass)
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
          f"crop=1080:1920,subtitles={ass.name}")
    cmd = ["ffmpeg", "-y", "-ss", str(start), "-i", str(Path(video).resolve()),
           "-t", str(end - start), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
           str(out)]
    result = subprocess.run(cmd, cwd=out.parent, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])
    return out
