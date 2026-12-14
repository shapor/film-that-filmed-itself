#!/usr/bin/env python3
"""Visual theme, system font loader, and real-code syntax highlighter."""

from __future__ import annotations

import io
import keyword
import re
import tokenize
from functools import lru_cache
from pathlib import Path
from PIL import ImageFont

W, H = 1080, 1920
FPS = 30
DURATION_S = 20
TOTAL_FRAMES = FPS * DURATION_S  # 600 frames

# Obsidian + Neon Studio palette
BG = (7, 11, 20)
BG_GRID = (20, 31, 52)
PANEL = (13, 19, 34)
PANEL_ALT = (16, 24, 43)
CHROME = (18, 28, 48)
BORDER = (34, 52, 84)
BORDER_ACTIVE = (56, 189, 248)

TEXT = (241, 245, 249)
TEXT_DIM = (148, 163, 184)
TEXT_MUTED = (90, 108, 136)

CYAN = (56, 189, 248)
CYAN_BRIGHT = (125, 211, 252)
EMERALD = (52, 211, 153)
AMBER = (251, 191, 36)
CORAL = (244, 63, 94)
VIOLET = (167, 139, 250)
MAGENTA = (232, 121, 249)

FONT_DIRS = {
    "mono_regular": "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Regular.otf",
    "mono_medium": "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Medium.otf",
    "mono_semi": "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Semibold.otf",
    "mono_bold": "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Bold.otf",
    "sans_medium": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Medium.otf",
    "sans_semi": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-SemiBold.otf",
    "sans_bold": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf",
    "sans_extra": "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-ExtraBold.otf",
}

PY_BUILTINS = {
    "int", "float", "str", "dict", "list", "set", "tuple", "bool", "len",
    "range", "print", "max", "min", "sum", "round", "enumerate", "zip",
    "open", "Path", "Image", "ImageDraw", "ImageFont", "ImageFilter",
    "Pool", "subprocess", "argparse", "json", "sys", "os", "math",
}

EXT_COLORS = {
    ".py": CYAN,
    ".json": AMBER,
    ".mp4": MAGENTA,
    ".png": EMERALD,
    ".html": VIOLET,
}


@lru_cache(maxsize=64)
def font(style: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIRS[style]
    return ImageFont.truetype(path, size)


def file_accent(path: str) -> tuple[int, int, int]:
    return EXT_COLORS.get(Path(path).suffix.lower(), TEXT_DIM)


def highlight_python(source: str) -> list[list[tuple[str, tuple[int, int, int]]]]:
    """Tokenize Python source into per-line (text, rgb) spans."""
    raw_lines = source.splitlines()
    per_line: list[list[tuple[str, tuple[int, int, int]]]] = [[] for _ in raw_lines]
    if not raw_lines:
        return per_line
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except tokenize.TokenError:
        return [[(ln, TEXT)] for ln in raw_lines]

    cursors = [0] * len(raw_lines)
    prev_kw = ""
    for tok_type, tok_str, (srow, scol), (erow, ecol), _ in tokens:
        if tok_type in (tokenize.ENDMARKER, tokenize.NL, tokenize.NEWLINE,
                        tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING):
            continue
        if srow != erow or srow < 1 or srow > len(raw_lines):
            # Multiline string: color each covered line uniformly
            for r in range(max(1, srow), min(len(raw_lines), erow) + 1):
                idx = r - 1
                if cursors[idx] == 0 and raw_lines[idx]:
                    per_line[idx].append((raw_lines[idx], EMERALD))
                    cursors[idx] = len(raw_lines[idx])
            continue
        idx = srow - 1
        line = raw_lines[idx]
        if scol > cursors[idx]:
            per_line[idx].append((line[cursors[idx]:scol], TEXT))
        color = TEXT
        if tok_type == tokenize.COMMENT:
            color = TEXT_MUTED
        elif tok_type == tokenize.STRING:
            color = EMERALD
        elif tok_type == tokenize.NUMBER:
            color = AMBER
        elif tok_type == tokenize.OP:
            color = CYAN_BRIGHT if tok_str in ("=", "->", ":", "|", "@") else TEXT_DIM
        elif tok_type == tokenize.NAME:
            if keyword.iskeyword(tok_str):
                color = VIOLET
            elif prev_kw in ("def", "class"):
                color = CYAN
            elif tok_str in PY_BUILTINS or tok_str.isupper():
                color = AMBER
            else:
                color = TEXT
        per_line[idx].append((tok_str, color))
        cursors[idx] = ecol
        prev_kw = tok_str if tok_type == tokenize.NAME and tok_str in ("def", "class") else ""

    for idx, line in enumerate(raw_lines):
        if cursors[idx] < len(line):
            per_line[idx].append((line[cursors[idx]:], TEXT))
        if not per_line[idx]:
            per_line[idx].append(("", TEXT))
    return per_line


JSON_KEY_RE = re.compile(r'^(\s*)("[^"]+")(\s*:\s*)(.*)$')


def highlight_json(source: str) -> list[list[tuple[str, tuple[int, int, int]]]]:
    out = []
    for line in source.splitlines():
        m = JSON_KEY_RE.match(line)
        if m:
            indent, key, sep, rest = m.groups()
            spans = [(indent, TEXT), (key, CYAN), (sep, TEXT_DIM)]
            r_strip = rest.strip().rstrip(",")
            if r_strip.startswith('"'):
                spans.append((rest, EMERALD))
            elif r_strip and (r_strip[0].isdigit() or r_strip[0] == "-"):
                spans.append((rest, AMBER))
            else:
                spans.append((rest, VIOLET))
            out.append(spans)
        else:
            out.append([(line, TEXT_DIM)])
    return out


def highlight_file(path: str, source: str) -> list[list[tuple[str, tuple[int, int, int]]]]:
    ext = Path(path).suffix.lower()
    if ext == ".py":
        return highlight_python(source)
    if ext == ".json":
        return highlight_json(source)
    return [[(ln, TEXT)] for ln in source.splitlines()]
