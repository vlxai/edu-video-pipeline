import glob, json, math, os, re, shutil, subprocess, sys, time, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from load_content import load_content
C = load_content()

OUT, AUD, SEC = "out", "out/audio", "out/sections"
for d in (OUT, "media"):
    if os.path.isdir(d):
        shutil.rmtree(d)
os.makedirs(AUD, exist_ok=True)
os.makedirs(SEC, exist_ok=True)

PIPER_MODEL = os.environ.get("PIPER_MODEL", "models/ar_JO-kareem-medium.onnx")
RATE, PITCH = "-4%", "+0Hz"
VOICE = "edge:ar-SA-HamedNeural"
LEAD, GAP, TAIL, FPS, W, H = 0.55, 0.45, 0.35, 30, 1920, 1080
SR = 48000
rng = np.random.default_rng(7)


def run(cmd, **kw):
    print("+", " ".join(str(x) for x in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", p], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def wave_to_pcm(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if ch != 1 or sw != 2:
        raise RuntimeError("unexpected wav format")
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    if sr != SR:
        n = int(round(len(a) * SR / sr))
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    st = np.stack([a, a], axis=1).astype(np.int16)
    return st.tobytes(), len(a) / SR


def tts_beat(tag, text):
    wav = f"{AUD}/{tag}.wav"
    mp3 = f"{AUD}/{tag}.mp3"
    if os.path.exists(PIPER_MODEL) and os.path.exists(PIPER_MODEL + ".json"):
        cmd = ["piper", "--model", PIPER_MODEL, "--output_file", wav,
               "--length_scale", "1.06", "--sentence_silence", "0.18"]
        r = subprocess.run(cmd, input=text.encode("utf-8"), capture_output=True)
        if r.returncode == 0 and os.path.exists(wav) and os.path.getsize(wav) > 2000:
            pcm, dur = wave_to_pcm(wav)
            return pcm, dur, "piper:ar_JO-kareem-medium"
        print("piper failed:", r.stderr.decode("utf-8", "ignore")[-400:], flush=True)
    # fallback edge-tts
    run(["edge-tts", "--voice", "ar-SA-HamedNeural", f"--rate={RATE}", f"--pitch={PITCH}",
         "--text", text, "--write-media", mp3])
    outw = f"{AUD}/{tag}_e.wav"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", outw])
    pcm, dur = wave_to_pcm(outw)
    return pcm, dur, "edge:ar-SA-HamedNeural"


def breath_bytes(dur, amp=900, kind="breath"):
    n = int(dur * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    k = 24 if kind == "breath" else 60
    noise = np.convolve(noise, np.ones(k) / k, mode="same")
    t = np.linspace(0, 1, n)
    if kind == "sigh":
        env = np.sin(np.pi * t) ** 1.4 * (0.6 + 0.4 * (1 - t))
    else:
        env = np.sin(np.pi * t) ** 2
    a = (noise * env * amp).astype(np.int16)
    st = np.stack([a, a], axis=1)
    return st.tobytes()


def sentence_cues(text, dur):
    parts = [p.strip() for p in re.split(r"(?<=[\.\؟\!\?])\s+", text) if p.strip()]
    if not parts:
        parts = [text]
    weights = [max(1, len(p)) for p in parts]
    tot = sum(weights)
    out, t = [], 0.0
    for p, w in zip(parts, weights):
        d = dur * w / tot
        out.append((t, t + d, p))
        t += d
    return out


def ts(x):
    x = max(0, int(round(x * 1000)))
    return f"{x//3600000:02d}:{(x%3600000)//60000:02d}:{(x%60000)//1000:02d},{x%1000:03d}"


def mmss(x):
    x = int(round(x))
    return f"{x//60}:{x%60:02d}"


print("=== TTS per beat ===", flush=True)
T = {"sections": {}}
offset = 0.0
subs = []
voice_used = None
for sec in C["sections"]:
    sid = sec["id"]
    parts = [b"\x00" * int(round(LEAD * SR)) * 4]
    cursor = LEAD
    beat_times = []
    for bi, beat in enumerate(sec["beats"]):
        tag = f"{sid}_{bi}"
        text = beat["narration"]
        pcm, dur, v = tts_beat(tag, text)
        voice_used = v
        beat_times.append({"start": round(cursor, 3), "end": round(cursor + dur, 3)})
        parts.append(pcm)
        cursor += dur
        for a, b, txt in sentence_cues(text, dur):
            subs.append((offset + beat_times[-1]["start"] + a, offset + beat_times[-1]["start"] + b, txt))
        if bi < len(sec["beats"]) - 1:
            g = b"\x00" * int(round(GAP * SR)) * 4
            if bi % 4 == 1:
                g = breath_bytes(0.32, 700, "breath") + g[int(0.32 * SR) * 4:]
            elif bi % 7 == 3:
                g = breath_bytes(0.55, 850, "sigh") + g[int(0.55 * SR) * 4:]
            parts.append(g)
            cursor += GAP
        else:
            parts.append(b"\x00" * int(round(TAIL * SR)) * 4)
            cursor += TAIL
        print(f"{tag} {dur:.2f}s {v}", flush=True)
    target = math.ceil(cursor * FPS) / FPS
    total_samples = int(round(target * SR))
    raw = b"".join(parts)
    have = len(raw) // 4
    if have < total_samples:
        raw += b"\x00" * ((total_samples - have) * 4)
    elif have > total_samples:
        raw = raw[: total_samples * 4]
    wav_all = f"{AUD}/{sid}_full.wav"
    with wave.open(wav_all, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(raw)
    m4a = f"{AUD}/{sid}_full.m4a"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", wav_all,
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-t", f"{target}",
         "-ar", str(SR), "-ac", "2", "-c:a", "aac", "-b:a", "192k", m4a])
    T["sections"][sid] = {"audio": m4a, "duration": round(cursor, 3), "target": round(target, 4),
                          "offset": round(offset, 4), "beats": beat_times}
    offset += target
    print(f"{sid}: {len(sec['beats'])} beats dur={cursor:.2f} target={target:.2f} offset={offset:.2f}", flush=True)

T["total_duration"] = round(offset, 3)
json.dump(T, open("out/timing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("=== MANIM ===", flush=True)
for i, sec in enumerate(C["sections"]):
    sid = sec["id"]
    run([sys.executable, "-m", "manim", "render", "--disable_caching", "-v", "WARNING",
         "-r", f"{W},{H}", "--fps", str(FPS), "--media_dir", "media", "-o", sid,
         "scripts/scene.py", f"S{i}"])
    files = glob.glob(f"media/videos/**/{sid}.mp4", recursive=True)
    if not files:
        raise RuntimeError("no manim output " + sid)
    shutil.copy2(max(files, key=os.path.getmtime), f"{SEC}/{sid}_video.mp4")
    print("rendered", sid, flush=True)

print("=== MUX ===", flush=True)
parts = []
for sec in C["sections"]:
    sid = sec["id"]
    muxed = f"{SEC}/{sid}.mp4"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", f"{SEC}/{sid}_video.mp4",
         "-i", f"{AUD}/{sid}_full.m4a", "-c:v", "copy", "-c:a", "copy", "-shortest", muxed])
    parts.append(muxed)
with open("out/concat.txt", "w") as f:
    for p in parts:
        f.write("file '" + os.path.abspath(p) + "'\n")
final = f"out/{C['slug']}.mp4"
run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
     "-i", "out/concat.txt", "-c", "copy", "-movflags", "+faststart", final])

with open(f"out/{C['slug']}.srt", "w", encoding="utf-8") as f:
    for i, (a, b, txt) in enumerate(subs, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")

print("=== THUMB ===", flush=True)
run([sys.executable, "-m", "manim", "render", "-s", "--disable_caching", "-v", "WARNING",
     "-r", "1280,720", "--media_dir", "media", "-o", "thumbnail", "scripts/thumbnail.py", "Thumbnail"])
pngs = glob.glob("media/**/*.png", recursive=True)
if pngs:
    try:
        from PIL import Image
        im = Image.open(max(pngs, key=os.path.getmtime)).convert("RGB")
        if im.size != (1280, 720):
            im = im.resize((1280, 720), Image.LANCZOS)
        im.save("out/thumbnail.png")
    except Exception as e:
        print("thumb fallback", e, flush=True)
        shutil.copy2(max(pngs, key=os.path.getmtime), "out/thumbnail.png")

stamps = [f"{mmss(T['sections'][s['id']]['offset'])} — {s['title']}" for s in C["sections"]]
src = "\n".join(f"- {s['title']}: {s['url']}" for s in C["sources"])
desc = (C["description_intro"] + "\n\nالفصول:\n" + "\n".join(stamps)
        + "\n\nالمصادر:\n" + src + "\n\n#خوارزميات_التوصية #يوتيوب #تيك_توك")
json.dump({"title": C["title"], "description": desc, "tags": C["tags"],
           "thumbnail": "out/thumbnail.png", "video": final, "sources": C["sources"]},
          open("out/metadata.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

d = dur_of(final)
pr = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", final],
                    capture_output=True, text=True, check=True)
p = json.loads(pr.stdout)
vol = subprocess.run(["ffmpeg", "-hide_banner", "-i", final, "-af", "volumedetect", "-f", "null", "-"],
                     capture_output=True, text=True)
mv = re.search(r"mean_volume: ([-\d.]+) dB", vol.stderr)
xv = re.search(r"max_volume: ([-\d.]+) dB", vol.stderr)
ln = subprocess.run(["ffmpeg", "-hide_banner", "-i", final, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True)
im = re.search(r'"input_i"\s*:\s*"([-\d.]+)"', ln.stderr)
M = {
    "voice": voice_used, "rate": "piper length_scale 1.06 + breaths/sighs", "pitch": "n/a",
    "duration_minutes": round(d / 60, 2),
    "within_9_34_min": bool(540 <= d <= 2040),
    "video": [{k: s.get(k) for k in ("codec_name", "width", "height", "r_frame_rate")} for s in p["streams"] if s["codec_type"] == "video"],
    "audio": [{k: s.get(k) for k in ("codec_name", "sample_rate", "channels")} for s in p["streams"] if s["codec_type"] == "audio"],
    "mean_volume_db": float(mv.group(1)) if mv else None,
    "max_volume_db": float(xv.group(1)) if xv else None,
    "integrated_lufs": float(im.group(1)) if im else None,
    "size_mb": round(os.path.getsize(final) / 1e6, 2),
    "description_bytes": len(desc.encode("utf-8")),
}
json.dump(M, open("out/qa_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(M, ensure_ascii=False, indent=2), flush=True)
print("DONE", final, flush=True)
