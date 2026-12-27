import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

CONTENT_PATH = os.path.join("content", "recommendation-algorithms.json")
with open(CONTENT_PATH, encoding="utf-8") as f:
    CONTENT = json.load(f)

OUT = "out"
AUDIO = os.path.join(OUT, "audio")
SECTIONS = os.path.join(OUT, "sections")
os.makedirs(AUDIO, exist_ok=True)
os.makedirs(SECTIONS, exist_ok=True)
shutil.rmtree("media", ignore_errors=True)

VOICE = "ar-IQ-BasselNeural"
RATE = "-8%"
LEAD = 0.55
TAIL = 0.35
FPS = 30
WIDTH, HEIGHT = 1920, 1080


def run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=True, **kwargs)


def ffprobe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def tts_section(sid, text):
    mp3 = os.path.join(AUDIO, f"{sid}.mp3")
    srt = os.path.join(AUDIO, f"{sid}.srt")
    last_err = None
    for attempt in range(1, 4):
        try:
            if os.path.exists(mp3):
                os.remove(mp3)
            if os.path.exists(srt):
                os.remove(srt)
            run([
                "edge-tts", "--voice", VOICE, f"--rate={RATE}",
                "--text", text,
                "--write-media", mp3,
                "--write-subtitles", srt,
            ])
            if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
                return mp3, srt
            raise RuntimeError("edge-tts produced no audio")
        except Exception as e:
            last_err = e
            print(f"TTS attempt {attempt} failed for {sid}: {e}", flush=True)
            time.sleep(3 * attempt)
    raise RuntimeError(f"TTS failed for {sid}: {last_err}")


def parse_srt(path):
    with open(path, encoding="utf-8-sig") as f:
        raw = f.read().strip()
    blocks = re.split(r"\n\s*\n", raw)
    items = []
    for b in blocks:
        lines = [ln for ln in b.splitlines() if ln.strip() != ""]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = [int(x) for x in m.groups()]
        start = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0
        text = " ".join(lines[2:]).strip()
        items.append((start, end, text))
    return items


def fmt_time(t):
    if t < 0:
        t = 0
    ms = int(round(t * 1000))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_mmss(t):
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


# 1) TTS + timing
timing = {"sections": {}}
offset = 0.0
all_subs = []
sub_index = 1
print("=== TTS ===", flush=True)
for sec in CONTENT["sections"]:
    sid = sec["id"]
    text = " ".join(b["narration"] for b in sec["beats"])
    mp3, srt_path = tts_section(sid, text)
    dur = ffprobe_duration(mp3)
    target = math.ceil((LEAD + dur + TAIL) * FPS) / FPS
    words = [max(1, len(b["narration"].split())) for b in sec["beats"]]
    total_words = sum(words)
    beats = []
    cum = 0
    for w in words:
        start = LEAD + dur * (cum / total_words)
        cum += w
        end = LEAD + dur * (cum / total_words)
        beats.append({"start": round(start, 3), "end": round(end, 3)})
    timing["sections"][sid] = {
        "audio": mp3,
        "duration": round(dur, 3),
        "target": round(target, 4),
        "offset": round(offset, 4),
        "beats": beats,
    }
    if os.path.exists(srt_path):
        for s, e, txt in parse_srt(srt_path):
            all_subs.append((s + LEAD + offset, e + LEAD + offset, txt))
    offset += target
    print(f"{sid}: audio={dur:.2f}s target={target:.2f}s words={sum(words)} offset={offset:.2f}s", flush=True)

timing["total_duration"] = round(offset, 3)
with open(os.path.join(OUT, "timing.json"), "w", encoding="utf-8") as f:
    json.dump(timing, f, ensure_ascii=False, indent=2)

# 2) Render Manim scenes
print("=== MANIM ===", flush=True)
for i, sec in enumerate(CONTENT["sections"]):
    sid = sec["id"]
    cls = f"S{i}"
    run([
        sys.executable, "-m", "manim", "render",
        "--disable_caching", "-v", "WARNING",
        "-r", f"{WIDTH},{HEIGHT}", "--fps", str(FPS),
        "--media_dir", "media", "-o", sid,
        "scripts/scene.py", cls,
    ])
    matches = glob.glob(os.path.join("media", "videos", "**", f"{sid}.mp4"), recursive=True)
    if not matches:
        raise RuntimeError(f"Manim output not found for {sid}")
    src = max(matches, key=os.path.getmtime)
    scene_dst = os.path.join(SECTIONS, f"{sid}_video.mp4")
    shutil.copy2(src, scene_dst)
    print(f"rendered {sid}: {src}", flush=True)

# 3) Pad + loudnorm audio, mux each section
print("=== MUX ===", flush=True)
section_files = []
for sec in CONTENT["sections"]:
    sid = sec["id"]
    t = timing["sections"][sid]
    target = t["target"]
    mp3 = os.path.join(AUDIO, f"{sid}.mp3")
    padded = os.path.join(AUDIO, f"{sid}_pad.m4a")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", mp3,
        "-af", f"adelay={int(LEAD * 1000)}:all=1,loudnorm=I=-16:TP=-1.5:LRA=11,apad=whole_dur={target}",
        "-t", f"{target}", "-ar", "48000", "-ac", "2",
        "-c:a", "aac", "-b:a", "192k", padded,
    ])
    scene_video = os.path.join(SECTIONS, f"{sid}_video.mp4")
    muxed = os.path.join(SECTIONS, f"{sid}.mp4")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", scene_video, "-i", padded,
        "-c:v", "copy", "-c:a", "copy", "-shortest", muxed,
    ])
    section_files.append(muxed)

concat_txt = os.path.join(OUT, "concat.txt")
with open(concat_txt, "w", encoding="utf-8") as f:
    for p in section_files:
        f.write(f"file '{os.path.abspath(p)}'\n")
final_mp4 = os.path.join(OUT, f"{CONTENT['slug']}.mp4")
run([
    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
    "-f", "concat", "-safe", "0", "-i", concat_txt,
    "-c", "copy", "-movflags", "+faststart", final_mp4,
])

# 4) Subtitles
srt_final = os.path.join(OUT, f"{CONTENT['slug']}.srt")
with open(srt_final, "w", encoding="utf-8") as f:
    for idx, (s, e, txt) in enumerate(all_subs, start=1):
        f.write(f"{idx}\n{fmt_time(s)} --> {fmt_time(e)}\n{txt}\n\n")

# 5) Thumbnail
print("=== THUMBNAIL ===", flush=True)
run([
    sys.executable, "-m", "manim", "render", "-s",
    "--disable_caching", "-v", "WARNING",
    "-r", "1280,720", "--media_dir", "media",
    "-o", "thumbnail", "scripts/thumbnail.py", "Thumbnail",
])
thumbs = glob.glob(os.path.join("media", "images", "**", "*.png"), recursive=True) + glob.glob(
    os.path.join("media", "videos", "**", "*.png"), recursive=True
)
thumb_src = max(thumbs, key=os.path.getmtime) if thumbs else None
thumb_out = os.path.join(OUT, "thumbnail.png")
if thumb_src:
    try:
        from PIL import Image
        im = Image.open(thumb_src).strip() if False else Image.open(thumb_src).convert("RGB")
        if im.size != (1280, 720):
            im = im.resize((1280, 720), Image.LANCZOS)
        im.save(thumb_out)
        print("thumbnail from", thumb_src, "size", im.size, flush=True)
    except Exception as e:
        print("thumbnail PIL failed:", e, flush=True)
        shutil.copy2(thumb_src, thumb_out)
else:
    print("WARNING: thumbnail not found", flush=True)

# 6) Metadata / description
timestamps = []
for sec in CONTENT["sections"]:
    sid = sec["id"]
    start = timing["sections"][sid]["offset"]
    timestamps.append(f"{fmt_mmss(start)} — {sec['title']}")

sources_lines = "\n".join(f"- {s['title']}: {s['url']}" for s in CONTENT["sources"])
description = (
    CONTENT["description_intro"]
    + "\n\mܣلفسول:\n" + "\n".join(timestamps)
    + "\n\nالمشمادر:\n" + sources_lines
    + "\n\n#خوارزيميات_التوصية #يوتيوب #تيك_توك"
)
metadata = {
    "title": CONTENT["title"],
    "description": description,
    "tags": CONTENT["tags"],
    "thumbnail": "out/thumbnail.png",
    "video": final_mp4,
    "sources": CONTENT["sources"],
}
with open(os.path.join(OUT, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)

# 7) QA metrics
print("=== QA METRICS ===", flush=True)
dur = ffprobe_duration(final_mp4)
probe = subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", final_mp4],
    capture_output=True, text=True, check=True,
)
pinfo = json.loads(probe.stdout)
vstreams = [s for s in pinfo["streams"] if s["codec_type"] == "video"]
astreams = [s for s in pinfo["streams"] if s["codec_type"] == "audio"]
vol = subprocess.run(
    ["ffmpeg", "-hide_banner", "-i", final_mp4, "-af", "volumedetect", "-f", "null", "-"],
    capture_output=True, text=True,
)
mean_v = re.search(r"mean_volume: ([-\d.]+) dB", vol.stderr)
max_v = re.search(r"max_volume: ([-\d.]+) dB", vol.stderr)
metrics = {
    "duration_seconds": round(dur, 2),
    "duration_minutes": round(dur / 60.0, 2),
    "within_9_34_min": bool(9 * 60 <= dur <= 34 * 60),
    "video_streams": [{k: s.get(k) for k in ("codec_name", "width", "height", "r_frame_rate", "duration")} for s in vstreams],
    "audio_streams": [{k: s.get(k) for k in ("codec_name", "sample_rate", "channels", "duration")} for s in astreams],
    "mean_volume_db": float(mean_v.group(1)) if mean_v else None,
    "max_volume_db": float(max_v.group(1)) if max_v else None,
    "file_size_mb": round(os.path.getsize(final_mp4) / 1e6, 2),
    "description_bytes": len(description.encode("utf-8")),
    "sections": {sid: timing["sections"][sid]["target"] for sid in timing["sections"]},
}
with open(os.path.join(OUT, "qa_metrics.json"), "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)
print(json.dumps(metrics, ensure_ascii=False, indent=2), flush=True)
print("DONE", final_mp4, flush=True)
