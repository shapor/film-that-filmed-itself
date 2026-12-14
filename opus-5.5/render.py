#!/usr/bin/env python3
"""Render a 20 s vertical time-lapse of this session from log.jsonl (written by ./x)."""
import json, re, subprocess, sys, time, keyword
from datetime import datetime, timezone
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SECS = 1080, 1920, 30, 20
NF, MAIN = FPS * SECS, FPS * 16           # frames 0..MAIN replay the log, the rest is the punchline
MONO = "/usr/share/fonts/google-noto-vf/NotoSansMono[wght].ttf"
SANS = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"
BG, PANEL, BAR, FG, DIM = (13, 15, 20), (22, 25, 33), (34, 38, 50), (220, 224, 232), (110, 118, 135)
ACC, GRN, YEL, RED, BLU, PUR = (255, 140, 66), (120, 220, 140), (240, 200, 90), (255, 95, 90), (110, 170, 255), (200, 140, 255)

def font(path, size, bold=False):
    f = ImageFont.truetype(path, size)
    if bold and path == MONO:
        f.set_variation_by_name("Bold")
    return f

F_CODE, F_TERM, F_TREE = font(MONO, 21), font(MONO, 23), font(MONO, 21)
F_CAP, F_CAP2, F_CLOCK, F_SMALL = font(SANS, 50), font(SANS, 42), font(MONO, 120, True), font(MONO, 26)

def clean(s):  # nothing private on screen: no home dirs, no host-specific folder names
    s = re.sub(r"/home/\w+", "~", s)
    return s.replace("~/.local/share/tmux-rc/scratch/selffilm-opus-5-5", "$OUT").replace("\t", "    ")

LOG = [json.loads(l) for l in open("log.jsonl")]
T0 = datetime.fromisoformat(open("started").read().strip().replace("Z", "+00:00")).timestamp()
EV = [e for e in LOG if e["kind"] in ("cmd", "write")]
TEND = EV[-1]["t"]
MINUTES = max(1, round((TEND - T0) / 60))
weights = [1 + len(e["text"]) / 500 if e["kind"] == "cmd" else 2 + e["lines"] / 50 for e in EV]
starts, acc = [], 0
for w in weights:
    starts.append(acc); acc += w
starts = [s / acc * MAIN for s in starts] + [MAIN]

def at(f):
    """Index of the event on screen at frame f and progress through it."""
    i = max(k for k in range(len(EV)) if starts[k] <= min(f, MAIN - 0.001))
    return i, min(1.0, (f - starts[i]) / (starts[i + 1] - starts[i]))

KW = set(keyword.kwlist) | {"echo", "cat", "cd", "mkdir", "python3", "ffmpeg", "export", "if", "then", "fi", "for", "do", "done"}
TOK = re.compile(r"(#.*$|\"[^\"]*\"?|'[^']*'?|\b\d+\.?\d*\b|\b\w+\b|\s+|.)")

def code_line(d, x, y, s, f, base=FG):
    for m in TOK.finditer(s):
        t = m.group(0)
        c = DIM if t.startswith("#") else GRN if t[0] in "\"'" else YEL if t[0].isdigit() else PUR if t in KW else base
        d.text((x, y), t, font=f, fill=c)
        x += f.getlength(t)

def window(d, box, title):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 18, fill=PANEL)
    d.rounded_rectangle((x0, y0, x1, y0 + 44), 18, fill=BAR)
    d.rectangle((x0, y0 + 26, x1, y0 + 44), fill=BAR)
    for k, c in enumerate((RED, YEL, GRN)):
        d.ellipse((x0 + 20 + k * 28, y0 + 14, x0 + 36 + k * 28, y0 + 30), fill=c)
    d.text(((x0 + x1) / 2, y0 + 22), title, font=F_TREE, fill=DIM, anchor="mm")

def wrap(s, n):
    out = []
    for line in s.split("\n"):
        out += [line[k:k + n] for k in range(0, max(1, len(line)), n)]
    return out

def elapsed(f):
    i, p = at(f)
    nxt = EV[i + 1]["t"] if i + 1 < len(EV) else EV[i]["t"]
    return EV[i]["t"] + (nxt - EV[i]["t"]) * p - T0

def base_frame(f):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    i, p = at(f)
    # caption (visible from frame 0: the hook)
    d.text((W / 2, 70), "This video is a time-lapse of", font=F_CAP, fill=FG, anchor="mm")
    d.text((W / 2, 140), "Claude Opus 5.5 making this video.", font=F_CAP, fill=FG, anchor="mm")
    d.text((W / 2, 215), f"{MINUTES} minutes, real commands.", font=F_CAP2, fill=ACC, anchor="mm")
    if (f // 15) % 2 == 0:
        d.ellipse((40, 268, 62, 290), fill=RED)
    d.text((72, 279), "REC  this session's own log, replayed", font=F_SMALL, fill=DIM, anchor="lm")
    # editor + file tree
    eb = (30, 320, W - 30, 950)
    writes = [e for e in EV[:i + 1] if e["kind"] == "write"]
    cur = writes[-1] if writes else None
    window(d, eb, f"build/{cur['file']}" if cur else "editor")
    files = {}
    for e in writes:
        files[e["file"]] = e["lines"]
    if f >= MAIN - 20:
        files["video.mp4"] = None
    tx = eb[0] + 20
    d.text((tx, eb[1] + 64), "build/", font=F_TREE, fill=BLU)
    for k, (name, n) in enumerate(files.items()):
        y = eb[1] + 98 + k * 34
        hot = (cur and name == cur["file"] and EV[i] is cur) or name == "video.mp4"
        if hot:
            d.rectangle((eb[0] + 8, y - 4, eb[0] + 268, y + 28), fill=(45, 52, 72))
        d.text((tx + 16, y), name[:13], font=F_TREE, fill=ACC if hot else FG)
        d.text((eb[0] + 262, y), "..." if n is None else str(n), font=F_TREE, fill=DIM, anchor="ra")
    d.line((eb[0] + 280, eb[1] + 50, eb[0] + 280, eb[3] - 10), fill=BAR, width=2)
    if cur:
        lines = clean(cur["text"]).split("\n")
        vis = (eb[3] - eb[1] - 70) // 27
        prog = p if EV[i] is cur else 1.0
        top = int(prog * max(0, len(lines) - vis))
        hl = min(len(lines) - 1, top + int(prog * vis * 0.999)) if EV[i] is cur else -1
        cx = eb[0] + 296
        for k, line in enumerate(lines[top:top + vis]):
            y = eb[1] + 60 + k * 27
            if top + k == hl:
                d.rectangle((cx - 6, y - 2, eb[2] - 10, y + 25), fill=(40, 46, 62))
            d.text((cx + 38, y), str(top + k + 1), font=F_CODE, fill=DIM, anchor="ra")
            code_line(d, cx + 52, y, line[:52], F_CODE)
    # terminal: every command so far, the current one typing
    tb = (30, 975, W - 30, 1570)
    window(d, tb, "bash: build/")
    cols, rows = 70, (tb[3] - tb[1] - 70) // 29
    out = []
    for k, e in enumerate(EV[:i + 1]):
        if e["kind"] == "write":
            out.append(("# wrote build/%s (%d lines)" % (e["file"], e["lines"]), GRN, False))
            continue
        txt = clean(e["text"])
        if k == i:
            txt = txt[:int(len(txt) * min(1, p * 1.6))]
        body = wrap(txt, cols - 2)
        if len(body) > 12:
            body = body[:12] + ["... (%d more lines)" % (len(body) - 12)]
        for j, s in enumerate(body):
            out.append((("$ " if j == 0 else "> ") + s, FG, True))
    for k, (s, c, code) in enumerate(out[-rows:]):
        y = tb[1] + 60 + k * 29
        if code:
            d.text((tb[0] + 22, y), s[:2], font=F_TERM, fill=GRN if s[0] == "$" else DIM)
            code_line(d, tb[0] + 22 + F_TERM.getlength("$ "), y, s[2:], F_TERM)
        else:
            d.text((tb[0] + 22, y), s, font=F_TERM, fill=c)
    if out and (f // 8) % 2 == 0:
        y = tb[1] + 60 + (min(len(out), rows) - 1) * 29
        x = tb[0] + 22 + F_TERM.getlength(out[-rows:][-1][0][:cols])
        d.rectangle((x + 2, y + 2, x + 14, y + 26), fill=FG)
    # clock of real elapsed time
    el = elapsed(f)
    hh, mm, ss = int(el // 3600), int(el % 3600 // 60), int(el % 60)
    d.text((W / 2, 1655), f"{hh:02d}:{mm:02d}:{ss:02d}", font=F_CLOCK, fill=FG, anchor="mm")
    wall = datetime.fromtimestamp(T0 + el, timezone.utc).strftime("%H:%M:%S UTC")
    d.text((W / 2, 1735), f"real elapsed time  ·  wall clock {wall}", font=F_SMALL, fill=DIM, anchor="mm")
    frac = el / (TEND - T0)
    d.rounded_rectangle((60, 1775, W - 60, 1795), 10, fill=BAR)
    d.rounded_rectangle((60, 1775, 60 + max(20, (W - 120) * frac), 1795), 10, fill=ACC)
    nc = sum(e["kind"] == "cmd" for e in EV[:i + 1])
    nl = sum(files[n] or 0 for n in files)
    d.text((W / 2, 1845), f"{nc} commands  ·  {len(files)} files  ·  {nl} lines", font=F_SMALL, fill=FG, anchor="mm")
    return img

def player_box(f):
    """The player grows out of the file tree, then holds."""
    k = min(1.0, (f - MAIN) / 18)
    k = 1 - (1 - k) ** 3
    cw = int(40 + (640 - 40) * k)
    ch = cw * 16 // 9
    cx, cy = 150 + (W / 2 - 150) * k, 520 + (1060 - 520) * k
    x0, y0 = int(cx - cw / 2), int(cy - ch / 2)
    return x0, y0, cw, ch

def frame(f):
    img = base_frame(min(f, MAIN))
    if f < MAIN:
        return img.tobytes()
    base = img.point(lambda v: v * 0.35)
    x0, y0, cw, ch = player_box(f)
    comp = None
    for _ in range(7):      # iterate to the fixed point: the player shows this frame itself
        c = base.copy()
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((x0 - 14, y0 - 54, x0 + cw + 14, y0 + ch + 74), 18, fill=BAR)
        d.text((x0 + cw / 2, y0 - 27), "video.mp4", font=F_TREE, fill=FG, anchor="mm")
        for k, col in enumerate((RED, YEL, GRN)):
            d.ellipse((x0 + 6 + k * 26, y0 - 35, x0 + 22 + k * 26, y0 - 19), fill=col)
        c.paste(comp.resize((cw, ch), Image.LANCZOS) if comp else Image.new("RGB", (cw, ch)), (x0, y0))
        t = f / FPS
        if cw < 240:
            comp = c
            continue
        d.polygon([(x0, y0 + ch + 22), (x0, y0 + ch + 50), (x0 + 24, y0 + ch + 36)], fill=FG)
        d.rounded_rectangle((x0 + 40, y0 + ch + 32, x0 + cw - 200, y0 + ch + 40), 4, fill=(60, 66, 82))
        d.rounded_rectangle((x0 + 40, y0 + ch + 32, x0 + 40 + (cw - 240) * t / SECS, y0 + ch + 40), 4, fill=ACC)
        d.text((x0 + cw, y0 + ch + 36), f"0:{int(t):02d} / 0:{SECS}", font=F_TREE, fill=FG, anchor="rm")
        comp = c
    if f >= MAIN + 24:
        d = ImageDraw.Draw(comp)
        d.rectangle((0, 1810, W, H), fill=BG)
        d.text((W / 2, 1855), "the player is showing this video", font=F_CAP2, fill=ACC, anchor="mm")
    return comp.tobytes()

if __name__ == "__main__":
    out = sys.argv[1]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libopenh264", "-b:v", "5M",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with Pool(20) as pool:
        for b in pool.imap(frame, range(NF), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    sys.exit(ff.wait())
