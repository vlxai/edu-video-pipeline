import glob, json, math, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
with open("content/recommendation-algorithms.json", encoding="utf-8") as f:
    C = json.load(f)

OUT, AUD, SEC = "out", "out/audio", "out/sections"
os.makedirs(AUD, exist_ok=True)
os.makedirs(SEC, exist_ok=True)
shutil.rmtree("media", ignore_errors=True)

VOICE, RATE, LEAD, TAIL, FPS, W, H = "ar-IQ-BasselNeural", "-8%", 0.55, 0.35, 30, 1920, 1080


def run(cmd):
    print("+", " ".join(str(x) for x in cmd), flush=True)
    subprocess.run(cmd, check=True)


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", p], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def tts(sid, text):
    mp3, srt = f"{AUD}/{sid}.mp3", f"{AUD}/{sid}.srt"
    for k in range(3):
        try:
            for p in (mp3, srt):
                if os.path.exists(p):
                    os.remove(p)
            run(["edge-tts", "--voice", VOICE, f"--rate={RATE}", "--text", text,
                 "--write-media", mp3, "--write-subtitles", srt])
            if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
                return mp3, srt
        except Exception as e:
            print("tts retry", sid, e, flush=True)
            time.sleep(3 * (k + 1))
    raise RuntimeError("tts failed " + sid)


def srt_items(path):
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


# 1) TTS + timing
T = {"sections": {}}
off = 0.0
subs = []
print("=== TTS ===", flush=True)
for sec in C["sections"]:
    sid = sec["id"]
    text = " ".join(b["narration"] for b in sec["beats"])
    mp3, srt = tts(sid, text)
    d = dur_of(mp3)
    target = math.ceil((LEAD + d + TAIL) * FPS) / FPS
    words = [max(1, len(b["narration"].split())) for b in sec["beats"]]
    tot, cum, beats = sum(words), 0, []
    for w in words:
        a = LEAD + d * cum / tot
        cum += w
        beats.append({"start": round(a, 3), "end": round(LEAD + d * cum / tot, 3)})
    T["sections"][sid] = {"audio": mp3, "duration": round(d, 3), "target": round(target, 4),
                          "offset": round(off, 4), "beats": beats}
    if os.path.exists(srt):
        subs += [(a + LEAD + off, b + LEAD + off, txt) for a, b, txt in srt_items(srt)]
    off += target
    print(f"{sid}: audio={d:.2f} target={target:.2f} words={tot} offset={off:.2f}", flush=True)
T["total_duration"] = round(off, 3)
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

# 3) audio pad + loudnorm, mux per section, concat
print("=== MUX ===", flush=True)
parts = []
for sec in C["sections"]:
    sid = sec["id"]
    target = T["sections"][sid]["target"]
    padded = f"{AUD}/{sid}_pad.m4a"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", f"{AUD}/{sid}.mp3",
         "-af", f"adelay={int(LEAD*1000)}:all=1,loudnorm=I=-16:TP=-1.5:LRA=11,apad=whole_dur={target}",
         "-t", f"{target}", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", padded])
    muxed = f"{SEC}/{sid}.mp4"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", f"{SEC}/{sid}_video.mp4",
         "-i", padded, "-c:v", "copy", "-c:a", "copy", "-shortest", muxed])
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
M = {
    "duration_minutes": round(d / 60, 2),
    "within_9_34_min": bool(540 <= d <= 2040),
    "video": [{k: s.get(k) for k in ("codec_name", "width", "height", "r_frame_rate")} for s in p["streams"] if s["codec_type"] == "video"],
    "audio": [{k: s.get(k) for k in ("codec_name", "sample_rate", "channels")} for s in p["streams"] if s["codec_type"] == "audio"],
    "mean_volume_db": float(mv.group(1)) if mv else None,
    "max_volume_db": float(xv.group(1)) if xv else None,
    "size_mb": round(os.path.getsize(final) / 1e6, 2),
    "description_bytes": len(desc.encode("utf-8")),
}
json.dump(M, open("out/qa_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(M, ensure_ascii=False, indent=2), flush=True)
print("DONE", final, flush=True)
