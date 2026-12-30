#!/usr/bin/env python3
"""Rapid-6 reel builder: turn six stories into one vertical news-reel video.

Usage: python3 build_rapid6.py config.json
Config: {base, outfile, bed (optional music-bed wav),
         stories: [{img, tag, headline, support, source, chunks}]}
Voiceover audio is expected at base/audio/seg{i}.wav (one file per story,
generated beforehand with the TTS tool of your choice -- see
config.example.json). Cards are rendered by make_cards.py, which lives
next to this script (or in $RAPID6_ASSETS_DIR if set).
"""
import importlib.util
import os, subprocess, sys, json

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSETS = os.environ.get("RAPID6_ASSETS_DIR", _HERE)
spec = importlib.util.spec_from_file_location(
    "mc", os.path.join(_ASSETS, "make_cards.py"))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
from PIL import Image, ImageDraw, ImageFont

cfg = json.load(open(sys.argv[1]))
BASE = cfg["base"]; STORIES = cfg["stories"]; OUTFILE = cfg["outfile"]
os.makedirs(os.path.join(BASE, "cards"), exist_ok=True)
os.makedirs(os.path.join(BASE, "caps"), exist_ok=True)
HEAD_PAD, TAIL_PAD = 0.35, 0.35
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())

def render_caption(text, out):
    f = ImageFont.truetype(BOLD, 46)
    tmp = Image.new("RGBA", (10, 10)); d = ImageDraw.Draw(tmp)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= 880: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    lh = 62
    wmax = max(d.textlength(l, font=f) for l in lines)
    W = int(wmax) + 56; H = lh * len(lines) + 30
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=18, fill=(15, 23, 42, 220))
    y = 15
    for l in lines:
        lw = d.textlength(l, font=f)
        d.text(((W - lw) / 2, y), l, font=f, fill=(248, 250, 252))
        y += lh
    img.save(out)
    return img.size

def chunk_windows(chunks, sd):
    counts = [len(c.split()) for c in chunks]; tot = sum(counts)
    wins, acc = [], 0.0
    for c in counts:
        s = acc / tot * sd; acc += c; wins.append((s, acc / tot * sd))
    return wins

for i, s in enumerate(STORIES, 1):
    mc.render_card(s, os.path.join(BASE, "cards", f"card{i}.png"))
mc.render_gradient(os.path.join(BASE, "gradient.png"))

for i, s in enumerate(STORIES, 1):
    im = Image.open(s["img"]).convert("RGB")
    scale = max(1080 / im.width, 1920 / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x = (im.width - 1080) // 2; y = (im.height - 1920) // 2
    bg = os.path.join(BASE, f"bg{i}.jpg")
    im.crop((x, y, x + 1080, y + 1920)).save(bg, quality=88)
    s["bg"] = bg

seg_durs = []
for i, s in enumerate(STORIES, 1):
    vo = os.path.join(BASE, "audio", f"seg{i}.wav")
    vod = dur(vo)
    sd = vod + HEAD_PAD + TAIL_PAD
    seg_durs.append(sd)
    frames = round(sd * 30)
    wins = chunk_windows(s["chunks"], vod)
    inputs = ["-loop", "1", "-t", f"{sd:.3f}", "-i", s["bg"],
              "-loop", "1", "-t", f"{sd:.3f}", "-i", os.path.join(BASE, "gradient.png"),
              "-loop", "1", "-t", f"{sd:.3f}", "-i", os.path.join(BASE, "cards", f"card{i}.png")]
    cap_meta = []
    for k, (chunk, (ws, we)) in enumerate(zip(s["chunks"], wins)):
        cp = os.path.join(BASE, "caps", f"cap{i}_{k}.png")
        w, h = render_caption(chunk, cp)
        cap_meta.append((cp, w, h, HEAD_PAD + ws, HEAD_PAD + we))
        inputs += ["-loop", "1", "-t", f"{sd:.3f}", "-i", cp]
    inputs += ["-i", vo]
    vo_idx = 3 + len(cap_meta)
    fc = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          f"zoompan=z='min(zoom+0.0008,1.08)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30[bg];"
          f"[bg][1:v]overlay=0:0[g];[g][2:v]overlay=0:0[c0]")
    prev = "c0"
    for k, (cp, w, h, ws, we) in enumerate(cap_meta):
        idx = 3 + k
        x = (1080 - w) // 2; y = 800 - h // 2
        fc += f";[{prev}][{idx}:v]overlay={x}:{y}:enable='between(t,{ws:.3f},{we:.3f})'[c{k+1}]"
        prev = f"c{k+1}"
    fc += f";[{prev}]format=yuv420p[v]"
    fc += f";[{vo_idx}:a]adelay={int(HEAD_PAD*1000)}|{int(HEAD_PAD*1000)},apad,atrim=0:{sd:.3f},aresample=48000[a]"
    seg = os.path.join(BASE, f"seg{i}.mp4")
    cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-t", f"{sd:.3f}", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "160k", seg]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:]); raise SystemExit(f"seg{i} failed")
    print(f"seg{i}: {sd:.2f}s", os.path.getsize(seg), flush=True)

total = sum(seg_durs)
print("TOTAL", round(total, 2), flush=True)

with open(os.path.join(BASE, "concat.txt"), "w") as f:
    for i in range(1, 7): f.write(f"file 'seg{i}.mp4'\n")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(BASE, "concat.txt"),
                "-c", "copy", os.path.join(BASE, "video.mp4")], check=True, capture_output=True, text=True)

bed = cfg.get("bed", os.path.join(BASE, "bed.wav"))
final = os.path.join(BASE, OUTFILE)
cmd = ["ffmpeg", "-y", "-i", os.path.join(BASE, "video.mp4"), "-ss", "35", "-i", bed,
       "-filter_complex",
       f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.5,afade=t=out:st={total-1:.3f}:d=1,volume=0.14[bed];"
       f"[0:a][bed]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-14:TP=-1:LRA=11[a]",
       "-map", "0:v", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
       "-movflags", "+faststart", final]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode != 0:
    print(r.stderr[-2000:]); raise SystemExit("final mix failed")
print(final, os.path.getsize(final), "dur", dur(final), flush=True)

cover_t = HEAD_PAD + seg_durs[0] * 0.4
subprocess.run(["ffmpeg", "-y", "-ss", f"{cover_t:.2f}", "-i", final, "-frames:v", "1",
                os.path.join(BASE, "cover.jpg")], check=True, capture_output=True, text=True)
acc = 0.0
for i, sd in enumerate(seg_durs, 1):
    t = acc + sd / 2; acc += sd
    subprocess.run(["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1",
                    os.path.join(BASE, f"frame-seg{i}.jpg")], check=True, capture_output=True, text=True)
print("cover at", round(cover_t, 2), "done", flush=True)
