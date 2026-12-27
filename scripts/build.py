import glob, json, math, os, re, shutil, subprocess, sys, time, wave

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

VOICES = ["ar-SA-HamedNeural", "ar-EG-ShakirNeural", "ar-IQ-BasselNeural"]
VOICE = None
RATE, PITCH = "-4%", "+0Hz"
LEAD, GAP, TAIL, FPS, W, H = 0.55, 0.30, 0.35, 30, 1920, 1080
SR = 48000


def run(cmd):
    print("+", " ".join(str(x) for x in cmd), flush=True)
    subprocess.run(cmd, check=True)


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", p], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def tts_beat(tag, text, voice=None):
    mp3, srt = f"{AUD}/{tag}.mp3", f"{AUD}/{tag}.srt"
    for p in (mp3, srt):
        if os.path.exists(p):
            os.remove(p)
    v = voice or VOICE
    run(["edge-tts", "--voice", v, f"--rate={RATE}", f"--pitch={PITCH}", "--text", text,
         "--write-media", mp3, "--write-subtitles", srt])
    if not (os.path.exists(mp3) and os.path.getsize(mp3) > 800):
        raise RuntimeError("tts empty " + tag)
    return mp3, srt


def srt_items(path):
    if not os.path.exists(path):
        return []
    raw = open(path, encoding="utf-8-sig").read().strip()
    out = []
    for b in re.split(r"\n\s*\n", raw):
        ls = [x for x in b.splitlines() if x.strip()]
        if len(ls) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ls[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        out.append((g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000, " ".join(ls[2:]).strip()))
    return out


def ts(x):
    x = max(0, int(round(x * 1000)))
    return f"{x//3600000:02d}:{(x%3600000)//60000:02d}:{(x%60000)//1000:02d},{x%1000:03d}"


def mmss(x):
    x = int(round(x))
    return f"{x//60}:{x%60:02d}"


def wav_bytes_to_pcm(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 2 and w.getsampwidth() == 2, (w.getframerate(), w.getnchannels(), w.getsampwidth())
        return w.readframes(w.getnframes())


# 1) TTS per beat + per-section audio assembly
T = {"sections": {}}
offset = 0.0
subs = []
print("=== TTS per beat ===", flush=True)
for sec in C["sections"]:
    sid = sec["id"]
    pcm_parts = []
    beat_times = []
    # initial lead silence
    lead_bytes = b"\x00" * int(round(LEAD * SR)) * 4
    pcm_parts.append(lead_bytes)
    cursor = LEAD
    for bi, beat in enumerate(sec["beats"]):
        tag = f"{sid}_{bi}"
        text = beat["narration"]
        mp3 = srt = None
        last_err = None
        for attempt in range(3):
            try:
                if VOICE is None:
                    for cand in VOICES:
                        try:
                            mp3, srt = tts_beat(tag, text, cand)
                            VOICE = cand
                            print("VOICE chosen:", VOICE, flush=True)
                            break
                        except Exception as e:
                            last_err = e
                            print("voice failed", cand, e, flush=True)
                    if mp3 is None:
                        raise RuntimeError("no voice works")
                else:
                    mp3, srt = tts_beat(tag, text)
                break
            except Exception as e:
                last_err = e
                print(f"TTS {tag} attempt {attempt+1} failed: {e}", flush=True)
                time.sleep(2 * (attempt + 1))
        if mp3 is None:
            raise RuntimeError(f"TTS failed {tag}: {last_err}")
        wav = f"{AUD}/{tag}.wav"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mp3, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", wav])
        pcm = wav_bytes_to_pcm(wav)
        dur = len(pcm) / 4.0 / SR
        beat_times.append({"start": round(cursor, 3), "end": round(cursor + dur, 3)})
        pcm_parts.append(pcm)
        cursor += dur
        if bi < len(sec["beats"]) - 1:
            pcm_parts.append(b"\x00" * int(round(GAP * SR)) * 4)
            cursor += GAP
        else:
            pcm_parts.append(b"\x00" * int(round(TAIL * SR)) * 4)
            cursor += TAIL
        for a, b, txt in srt_items(srt):
            subs.append((a + offset + beat_times[-1]["start"], b + offset + beat_times[-1]["start"], txt))
    target = math.ceil(cursor * FPS) / FPS
    total_samples = int(round(target * SR))
    raw = b"".join(pcm_parts)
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
    print(f"{sid}: {len(sec['beats'])} beats, dur={cursor:.2f}, target={target:.2f}, offset={offset:.2f}", flush=True)

T["total_duration"] = round(offset, 3)
json.dump(T, open("out/timing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 2) Manim scenes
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

# 3) mux per section + concat
print("=== MUX ===", flush=True)
parts = []
for sec in C["sections"]:
    sid = sec["id"]
    target = T["sections"][sid]["target"]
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

# 4) subtitles
with open(f"out/{C['slug']}.srt", "w", encoding="utf-8") as f:
    for i, (a, b, txt) in enumerate(subs, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")

# 5) thumbnail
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
        print("thumbnail", im.size, flush=True)
    except Exception as e:
        print("thumb fallback", e, flush=True)
        shutil.copy2(max(pngs, key=os.path.getmtime), "out/thumbnail.png")

# 6) metadata
stamps = [f"{mmss(T['sections'][s['id']]['offset'])} — {s['title']}" for s in C["sections"]]
src = "\n".join(f"- {s['title']}: {s['url']}" for s in C["sources"])
desc = (C["description_intro"] + "\n\nالفصول:\n" + "\n".join(stamps)
        + "\n\nالمصادر:\n" + src + "\n\n#خوارزميات_التوصية #يوتيوب #تيك_توك")
json.dump({"title": C["title"], "description": desc, "tags": C["tags"],
           "thumbnail": "out/thumbnail.png", "video": final, "sources": C["sources"]},
          open("out/metadata.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 7) QA metrics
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
    "voice": VOICE, "rate": RATE, "pitch": PITCH,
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
