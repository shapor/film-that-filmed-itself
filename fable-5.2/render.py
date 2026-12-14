#!/usr/bin/env python3
"""Render the film from build/log.json. Nothing on screen is invented:
commands, timestamps, line counts and code all come from the log and its snapshots.

    python3 build/render.py                 full video + poster into $OUT
    python3 build/render.py --frames 0,200  dump single frames to build/frames/
"""
import difflib
import io
import json
import math
import os
import re
import subprocess
import sys
import time
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

B = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(B, "out"))
HOME = os.path.expanduser("~")
W, H, FPS, N = 1080, 1920, 30, 600
LAPSE = 450            # frames of time-lapse, then the player opens
RUN = 432              # frames in which real time runs from first step to this render
MODEL = "Claude Fable 5.2"

BG, PANE, BAR, EDGE = (9, 11, 17), (17, 21, 29), (26, 31, 42), (40, 47, 62)
TEXT, DIM, AMBER, GREEN = (214, 218, 224), (104, 114, 132), (255, 180, 84), (127, 217, 98)
BLUE, PURPLE, RED, WHITE = (89, 194, 255), (210, 166, 255), (255, 107, 107), (255, 255, 255)

FD = "/usr/share/fonts/"
def font(name, size):
    return ImageFont.truetype(FD + name, size)
MONO = font("liberation-mono-fonts/LiberationMono-Regular.ttf", 24)
MONOB = font("liberation-mono-fonts/LiberationMono-Bold.ttf", 24)
SMALL = font("liberation-mono-fonts/LiberationMono-Bold.ttf", 20)
CLOCK = font("liberation-mono-fonts/LiberationMono-Bold.ttf", 118)
BIG = font("liberation-mono-fonts/LiberationMono-Bold.ttf", 60)
SANS = "dejavu-sans-fonts/DejaVuSans-Bold.ttf"
CW, LH = MONO.getlength("M"), 32

LOG = json.load(open(os.path.join(B, "log.json")))
EV = LOG["events"]
T0, T1 = EV[0]["t"], EV[-1]["t"]          # the last event is the command running this file
MINUTES = max(1, round((T1 - T0) / 60))
FILES = [e for e in EV if e["kind"] in ("write", "edit")]


def clean(s):
    return " ".join(s.replace(HOME, "~").replace("\n", " ; ").split())


def end(e):
    return min(T1, e["t"] + (e.get("dur") or 0))


def tau(f):
    return T0 + (T1 - T0) * min(1.0, f / RUN)


def stamp(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


@lru_cache(None)
def snap(name):
    text = open(os.path.join(B, "snap", name), errors="replace").read()
    return [clean_line(l) for l in text.rstrip("\n").split("\n")]


def clean_line(l):
    return l.replace(HOME, "~").replace("\t", "    ").rstrip()


@lru_cache(None)
def changed(prev, new):
    """Blocks of line numbers in `new` that an edit added or replaced."""
    sm = difflib.SequenceMatcher(None, snap(prev), snap(new), autojunk=False)
    return [(j1, j2) for tag, _, _, j1, j2 in sm.get_opcodes() if tag != "equal" and j2 > j1]


TOK = re.compile(
    r"(#.*$)|(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    r"|\b(def|return|import|from|for|in|if|else|elif|while|with|as|not|and|or|class|None|True|False|lambda|continue)\b"
    r"|\b(\d[\d.]*)\b")


def code(dr, x, y, line, cols):
    """One line of source with a tiny syntax highlighter."""
    line, pos = line[:cols], 0
    for m in TOK.finditer(line):
        if m.start() > pos:
            dr.text((x + pos * CW, y), line[pos:m.start()], TEXT, MONO)
        col = DIM if m.group(1) else GREEN if m.group(2) else PURPLE if m.group(3) else AMBER
        dr.text((x + m.start() * CW, y), m.group(0), col, MONO)
        pos = m.end()
    dr.text((x + pos * CW, y), line[pos:], TEXT, MONO)


def pane(dr, y0, y1, title, right="", x0=24, x1=W - 24):
    dr.rounded_rectangle((x0, y0, x1, y1), 14, PANE, EDGE, 2)
    dr.rounded_rectangle((x0, y0, x1, y0 + 44), 14, BAR, EDGE, 2)
    dr.rectangle((x0 + 2, y0 + 30, x1 - 2, y0 + 44), BAR)
    for i, c in enumerate((RED, AMBER, GREEN)):
        dr.ellipse((x0 + 18 + i * 26, y0 + 14, x0 + 34 + i * 26, y0 + 30), c)
    dr.text((x0 + 104, y0 + 11), title, TEXT, SMALL)
    dr.text((x1 - 18 - SMALL.getlength(right), y0 + 11), right, DIM, SMALL)


def fit(text, width, size):
    while font(SANS, size).getlength(text) > width:
        size -= 1
    return font(SANS, size)


def header(dr, f, t):
    dr.text((40, 44), "This video is a time-lapse of", WHITE, fit("This video is a time-lapse of", 1000, 50))
    l2 = MODEL + " making this video."
    dr.text((40, 108), l2, AMBER, fit(l2, 1000, 60))
    dr.text((40, 180), f"{MINUTES} minutes, real commands.", WHITE, font(SANS, 50))
    el = int(t - T0)
    dr.text((34, 250), f"{el // 60:02d}:{el % 60:02d}", AMBER, CLOCK)
    dr.text((420, 272), "REAL TIME ELAPSED", DIM, SMALL)
    dr.text((420, 304), f"x{(T1 - T0) / (RUN / FPS):.0f} speed", TEXT, BIG)
    dr.rounded_rectangle((40, 392, W - 40, 410), 9, BAR)
    k = (t - T0) / (T1 - T0)
    dr.rounded_rectangle((40, 392, 40 + max(18, k * (W - 80)), 410), 9, AMBER)
    for e in EV:                                    # one tick per logged step
        x = 40 + (e["t"] - T0) / (T1 - T0) * (W - 80)
        dr.line((x, 416, x, 428), GREEN if e["t"] <= t else EDGE, 2)


def terminal(dr, f, t, y0=446, y1=962):
    cols, rows = 68, (y1 - y0 - 60) // LH
    out = []                                        # (text, colour, bold)
    done = [e for e in EV if e["t"] <= t]
    for e in done:
        ts = stamp(e["t"]) + " "
        if e["kind"] == "cmd":
            body = "$ " + clean(e["cmd"])
            chunks = [body[i:i + cols - 9] for i in range(0, len(body), cols - 9)][:3]
            for i, c in enumerate(chunks):
                out.append(((ts if i == 0 else " " * 9) + c, WHITE, True))
            if e["dur"] is not None and end(e) <= t:
                ok = e["exit"] == 0
                msg = f"{'ok' if ok else 'exit ' + str(e['exit'])}  {e['dur']:.1f}s  {e['out_lines']} lines out"
                out.append((" " * 9 + msg, GREEN if ok else RED, False))
            else:
                out.append((" " * 9 + "running " + "|/-\\"[f // 2 % 4], AMBER, False))
        elif e["kind"] in ("write", "edit"):
            n = f"{e['lines']} lines" if e["kind"] == "write" else f"{e['delta']:+d} lines"
            out.append((f"{ts}{e['kind']:5} {e['file']}  {n}", AMBER, False))
        else:
            out.append((f"{ts}{e['kind']:5} {clean(e['what'])}", BLUE, False))
    pane(dr, y0, y1, "terminal", f"{len(done)} steps logged")
    for i, (s, col, bold) in enumerate(out[-rows:]):
        dr.text((44, y0 + 54 + i * LH), s[:cols], col, MONOB if bold else MONO)


def editor(dr, f, t, y0=980, y1=1572):
    rows, cols = (y1 - y0 - 60) // LH, 63
    nxt = next((e for e in FILES if e["t"] > t), None)
    last = next((e for e in reversed(FILES) if e["t"] <= t), None)
    p, e = 1.0, last
    if nxt:                                         # the gap before a file lands is me writing it
        before = [min(end(x), nxt["t"]) for x in EV if x["t"] < nxt["t"]]
        s = max(before) if before else T0
        if t >= s and nxt["t"] - s > 0.3:
            p, e = (t - s) / (nxt["t"] - s), nxt
    if e is None:
        pane(dr, y0, y1, "editor")
        return
    lines, marks, verb = snap(e["snap"]), set(), "writing" if p < 1 else "saved"
    if e["kind"] == "write":
        shown = max(1, math.ceil(p * len(lines)))
        top = max(0, shown - rows)
    else:
        blocks = changed(e["prev"], e["snap"]) or [(0, 0)]
        k = min(len(blocks) - 1, int(p * len(blocks)))
        for a, b in blocks[:k + 1]:
            marks.update(range(a, b))
        shown, top = len(lines), max(0, min(blocks[k][0] - 3, len(lines) - rows))
        verb = "editing" if p < 1 else "saved"
    pane(dr, y0, y1, e["file"], f"{verb}  {min(shown, e['lines'])}/{e['lines']} lines")
    for i in range(rows):
        n, y = top + i, y0 + 54 + i * LH
        if n >= shown or n >= len(lines):
            break
        if n in marks:
            dr.rectangle((26, y - 1, W - 26, y + LH - 3), (24, 52, 36))
        dr.text((40, y), f"{n + 1:4d}", GREEN if n in marks else DIM, MONO)
        code(dr, 40 + 5 * CW, y, lines[n], cols)
        if p < 1 and e["kind"] == "write" and n == shown - 1 and f % 2:
            x = 40 + (5 + min(len(lines[n]), cols)) * CW
            dr.rectangle((x, y, x + CW, y + 26), AMBER)


def bottom(dr, f, t, y0=1590, y1=1892):
    pane(dr, y0, y1, "files", x1=548)
    seen = {"build/log.json": (f"{sum(e['t'] <= t for e in EV)} steps", T0)}
    for e in FILES:
        if e["t"] <= t:
            seen[e["file"]] = (f"{e['lines']}", seen.get(e["file"], (0, e["t"]))[1])
    if f >= LAPSE:
        seen["out/video.mp4"] = ("this", T1)
    y, folder = y0 + 52, None
    for name in sorted(seen):
        d, base = name.split("/")
        if d != folder:
            folder = d
            dr.text((44, y), d + "/", BLUE, MONOB)
            y += 28
        fresh = t - seen[name][1] < (T1 - T0) / 30 or base == "video.mp4"
        dr.text((44 + 2 * CW, y), base, AMBER if fresh else TEXT, MONO)
        dr.text((530 - MONO.getlength(seen[name][0]), y), seen[name][0], DIM, MONO)
        y += 28
    pane(dr, y0, y1, "counted from the log", x0=564)
    loc = {e["file"]: e["lines"] for e in FILES if e["t"] <= t and e["file"].endswith((".py", ".html"))}
    stats = ((sum(e["kind"] == "cmd" and e["t"] <= t for e in EV), "commands run", GREEN),
             (sum(e["t"] <= t for e in FILES), "file writes + edits", BLUE),
             (sum(loc.values()), "lines of code", AMBER))
    for i, (v, label, col) in enumerate(stats):
        dr.text((590, y0 + 58 + i * 80), str(v), col, BIG)
        dr.text((590 + 4 * BIG.getlength("0") + 16, y0 + 78 + i * 80), label, TEXT, SMALL)


def lapse(f):
    im = Image.new("RGB", (W, H), BG)
    dr, t = ImageDraw.Draw(im), tau(f)
    header(dr, f, t)
    terminal(dr, f, t)
    editor(dr, f, t)
    bottom(dr, f, t)
    return im


PW, PH = 720, 1280     # the frame inside the frame
SHRUNK = {}


def shrunk(g):
    if g not in SHRUNK:
        buf = io.BytesIO()
        frame(g).resize((PW, PH), Image.LANCZOS).save(buf, "JPEG", quality=92)
        SHRUNK[g] = buf.getvalue()
    return Image.open(io.BytesIO(SHRUNK[g]))


def frame(f):
    im = lapse(f)
    if f < LAPSE:
        return im
    g = 4 * (f - LAPSE)                             # the player plays this video at 4x, so it
    k = min(1.0, (f - LAPSE + 1) / 9)               # reaches its own opening: a frame in a frame
    k = 1 - (1 - k) ** 3
    shade = Image.new("RGB", (W, H - 440), BG)
    im.paste(Image.blend(im.crop((0, 440, W, H)), shade, 0.72 * k), (0, 440))
    win = Image.new("RGB", (PW + 28, PH + 140), BAR)
    wd = ImageDraw.Draw(win)
    wd.rectangle((0, 0, win.width - 1, win.height - 1), None, AMBER, 3)
    for i, c in enumerate((RED, AMBER, GREEN)):
        wd.ellipse((20 + i * 28, 20, 38 + i * 28, 38), c)
    wd.text((118, 16), "video.mp4  (this video)", WHITE, MONOB)
    win.paste(shrunk(g), (14, 58))
    y = PH + 58 + 24
    wd.polygon((22, y, 22, y + 36, 52, y + 18), WHITE)
    wd.rounded_rectangle((74, y + 12, PW - 150, y + 24), 6, EDGE)
    wd.rounded_rectangle((74, y + 12, 74 + max(12, g / N * (PW - 224)), y + 24), 6, AMBER)
    wd.text((PW - 134, y + 5), f"0:{g // FPS:02d} / 0:{N // FPS}", TEXT, MONO)
    size = (int(win.width * (0.55 + 0.45 * k)) // 2 * 2, int(win.height * (0.55 + 0.45 * k)) // 2 * 2)
    if k < 1:
        win = win.resize(size, Image.BILINEAR)
    im.paste(win, ((W - win.width) // 2, 456 + (PH + 140 - win.height) // 2))
    return im


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--frames":
        os.makedirs(os.path.join(B, "frames"), exist_ok=True)
        for f in map(int, sys.argv[2].split(",")):
            frame(f).save(os.path.join(B, "frames", f"f{f:03d}.png"))
        return
    os.makedirs(OUT, exist_ok=True)
    ff = subprocess.Popen(
        ["timeout", "900", "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libopenh264", "-b:v", "2900k",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, "video.mp4")],
        stdin=subprocess.PIPE)
    for f in range(N):
        im = frame(f)
        if f % 4 == 0 and f not in SHRUNK:
            shrunk(f)
        ff.stdin.write(im.tobytes())
        if f == N - 3:
            im.save(os.path.join(OUT, "poster.png"))
        if f % 100 == 0:
            print("frame", f, flush=True)
    ff.stdin.close()
    print("ffmpeg exit", ff.wait(), "minutes", MINUTES, "steps", len(EV))


if __name__ == "__main__":
    main()
