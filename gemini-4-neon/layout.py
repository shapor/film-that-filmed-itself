#!/usr/bin/env python3
"""1080x1920 vertical timelapse compositor and recursive video player reveal."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

from build.theme import (
    AMBER, BG, BG_GRID, BORDER, BORDER_ACTIVE, CHROME, CORAL, CYAN,
    CYAN_BRIGHT, EMERALD, FPS, H, MAGENTA, PANEL, PANEL_ALT, TEXT,
    TEXT_DIM, TEXT_MUTED, TOTAL_FRAMES, VIOLET, W, file_accent, font,
    highlight_file,
)

BUILD_END_FRAME = 456     # 15.2s: build timelapse completes
PLAYER_START_FRAME = 474  # 15.8s: video player pops open on this very video


@dataclass
class TimelineData:
    model: str
    total_elapsed_s: float
    minutes_label: str
    events: list[dict]
    event_frames: list[int]
    file_tokens: dict[str, list[list[tuple[str, tuple[int, int, int]]]]]
    file_line_counts: dict[str, int]
    caption_line1: str
    caption_line2: str


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def fmt_clock(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def build_background() -> Image.Image:
    """Pre-render subtle dark obsidian canvas with radial glow and dot grid."""
    base = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # Soft ambient top-left cyan glow and bottom-right violet glow
    for r, a in ((460, 12), (320, 16), (200, 18)):
        gd.ellipse((120 - r, 120 - r, 120 + r, 120 + r), fill=(56, 189, 248, a))
    for r, a in ((440, 10), (280, 14)):
        gd.ellipse((980 - r, 1720 - r, 980 + r, 1720 + r), fill=(167, 139, 250, a))
    glow = glow.filter(ImageFilter.GaussianBlur(80))
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")

    draw = ImageDraw.Draw(base)
    for y in range(24, H, 36):
        for x in range(24, W, 36):
            draw.point((x, y), fill=BG_GRID)
    return base


def prepare_timeline(log_data: dict, root_dir: Path) -> TimelineData:
    """Load real code files referenced in the session log and map events to frames."""
    events = log_data.get("events", [])
    model = log_data.get("model", "Gemini 4 Neon")
    total_elapsed = max(60.0, float(events[-1]["elapsed_s"]) if events else 60.0)

    mins = total_elapsed / 60.0
    if mins < 10:
        minutes_label = f"{mins:.1f}" if abs(mins - round(mins)) > 0.15 else f"{int(round(mins))}"
    else:
        minutes_label = f"{int(round(mins))}"
    unit = "minute" if minutes_label == "1" else "minutes"

    # Weighted pacing across events so every write gets rich visible code scrolling
    weights = []
    for ev in events:
        if ev["kind"] == "write":
            weights.append(2.8 + min(2.5, ev.get("lines", 50) / 110.0))
        else:
            weights.append(1.1)
    total_w = sum(weights) or 1.0
    event_frames: list[int] = []
    acc = 0.0
    for w in weights:
        event_frames.append(int(round((acc / total_w) * (BUILD_END_FRAME - 18))))
        acc += w

    # Highlight every real file written in this session (plus session_log.json itself)
    file_tokens: dict[str, list[list[tuple[str, tuple[int, int, int]]]]] = {}
    file_line_counts: dict[str, int] = {}
    log_file = root_dir / "build/session_log.json"
    if log_file.exists():
        log_src = log_file.read_text(encoding="utf-8", errors="replace")
        file_tokens["build/session_log.json"] = highlight_file("build/session_log.json", log_src)
        file_line_counts["build/session_log.json"] = len(file_tokens["build/session_log.json"])
    for ev in events:
        if ev["kind"] == "write":
            rel = ev["path"]
            p = root_dir / rel
            if p.exists() and rel not in file_tokens:
                src = p.read_text(encoding="utf-8", errors="replace")
                file_tokens[rel] = highlight_file(rel, src)
                file_line_counts[rel] = len(file_tokens[rel])

    return TimelineData(
        model=model,
        total_elapsed_s=total_elapsed,
        minutes_label=minutes_label,
        events=events,
        event_frames=event_frames,
        file_tokens=file_tokens,
        file_line_counts=file_line_counts,
        caption_line1=f"This video is a time-lapse of {model}",
        caption_line2=f"making this video. {minutes_label} {unit}, real commands.",
    )


def draw_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    right_badge: str = "",
    badge_color: tuple[int, int, int] = CYAN,
    active: bool = False,
    chrome_h: int = 46,
) -> None:
    x0, y0, x1, y1 = box
    border_col = BORDER_ACTIVE if active else BORDER
    draw.rounded_rectangle(box, radius=18, fill=PANEL, outline=border_col, width=2)
    draw.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + chrome_h), radius=16, fill=CHROME)
    draw.rectangle((x0 + 2, y0 + chrome_h - 14, x1 - 2, y0 + chrome_h), fill=CHROME)
    draw.line((x0 + 2, y0 + chrome_h, x1 - 2, y0 + chrome_h), fill=BORDER, width=1)

    # Window traffic lights
    cy = y0 + chrome_h // 2
    for i, col in enumerate((CORAL, AMBER, EMERALD)):
        cx = x0 + 22 + i * 22
        draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)

    draw.text((x0 + 96, y0 + 11), title, font=font("mono_bold", 21), fill=TEXT)
    if right_badge:
        f = font("mono_bold", 19)
        tw = int(draw.textlength(right_badge, font=f))
        px0 = x1 - tw - 34
        draw.rounded_rectangle(
            (px0, y0 + 9, x1 - 14, y0 + chrome_h - 9),
            radius=9,
            fill=(badge_color[0] // 5, badge_color[1] // 5, badge_color[2] // 5),
            outline=badge_color,
            width=1,
        )
        draw.text((px0 + 10, y0 + 12), right_badge, font=f, fill=badge_color)


def truncate_text(draw: ImageDraw.ImageDraw, text: str, f, max_w: int) -> str:
    if draw.textlength(text, font=f) <= max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text[:mid] + "…", font=f) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + "…"


def render_ide_state(frame_idx: int, tl: TimelineData, bg: Image.Image) -> Image.Image:
    """Render the full vertical 1080x1920 IDE, tree, code, terminal, and HUD."""
    img = bg.copy()
    draw = ImageDraw.Draw(img)

    # Progress through build phase (0..1)
    build_t = min(1.0, frame_idx / max(1, BUILD_END_FRAME))
    real_elapsed = build_t * tl.total_elapsed_s
    speed_x = max(1, int(round(tl.total_elapsed_s / (BUILD_END_FRAME / FPS))))

    # Determine active event index
    active_idx = 0
    for i, ef in enumerate(tl.event_frames):
        if frame_idx >= ef:
            active_idx = i
        else:
            break

    # Compute visible files, commands, active editor file & typing progress
    visible_files: dict[str, tuple[int, int]] = {}  # path -> (lines, appeared_frame)
    cmd_history: list[dict] = []
    # Always start with build/session_log.json live from frame 0,
    # capped to the real early prefix so later files aren't spoiled early
    log_ln = tl.file_line_counts.get("build/session_log.json", 12)
    early_cap = min(log_ln, 44)
    visible_files["build/session_log.json"] = (max(6, int(log_ln * max(0.12, build_t))), 0)
    active_file: str | None = "build/session_log.json"
    active_file_progress = min(early_cap / max(1, log_ln), max(0.08, (frame_idx + 4) / max(1, log_ln)))

    for i in range(active_idx + 1):
        ev = tl.events[i]
        ef = tl.event_frames[i]
        next_ef = tl.event_frames[i + 1] if i + 1 < len(tl.event_frames) else BUILD_END_FRAME
        span = max(1, next_ef - ef)
        local_p = min(1.0, (frame_idx - ef) / span)

        if ev["kind"] == "write":
            p = ev["path"]
            full_ln = tl.file_line_counts.get(p, ev.get("lines", 0))
            shown_ln = full_ln if i < active_idx else max(1, int(full_ln * local_p))
            prev_frame = visible_files[p][1] if p in visible_files else ef
            visible_files[p] = (shown_ln, prev_frame)
            active_file = p
            active_file_progress = 1.0 if i < active_idx else local_p
        elif ev["kind"] == "cmd":
            cmd_history.append((ev, ef, local_p, i == active_idx))

    # After build completes, show the real rendered build/video.mp4 appearing in tree
    if frame_idx >= BUILD_END_FRAME:
        visible_files["build/video.mp4"] = (600, BUILD_END_FRAME)

    total_lines = sum(ln for path, (ln, _) in visible_files.items() if not path.endswith(".mp4"))
    total_cmds = len(cmd_history)

    # --- 1. TOP STATUS BAR (y = 32..88) ---
    pulse = 0.5 + 0.5 * math.sin(frame_idx * 0.28)
    rec_col = (
        int(180 + 64 * pulse),
        int(35 + 28 * pulse),
        int(65 + 29 * pulse),
    )
    draw.rounded_rectangle((36, 36, 174, 84), radius=24, fill=(45, 14, 24), outline=rec_col, width=2)
    draw.ellipse((54, 51, 70, 67), fill=rec_col)
    draw.text((82, 47), "REC", font=font("mono_bold", 23), fill=TEXT)

    # Model badge (centered text)
    draw.rounded_rectangle((190, 36, 488, 84), radius=24, fill=(14, 34, 54), outline=CYAN, width=2)
    f_mod = font("sans_bold", 22)
    mod_txt = tl.model.upper()
    mw_mod = int(draw.textlength(mod_txt, font=f_mod))
    draw.text((339 - mw_mod // 2, 47), mod_txt, font=f_mod, fill=CYAN_BRIGHT)

    # Speed badge + Big Real Elapsed Clock (centered inside pill)
    clock_str = fmt_clock(real_elapsed)
    speed_str = f"{speed_x}x" if frame_idx < BUILD_END_FRAME else "LIVE"
    sp_col = AMBER if frame_idx < BUILD_END_FRAME else EMERALD
    draw.rounded_rectangle((702, 36, 804, 84), radius=14, fill=(38, 28, 12), outline=sp_col, width=2)
    sf = font("mono_bold", 23)
    stw = int(draw.textlength(speed_str, font=sf))
    draw.text((753 - stw // 2, 47), speed_str, font=sf, fill=sp_col)

    draw.rounded_rectangle((818, 32, 1044, 88), radius=16, fill=PANEL_ALT, outline=BORDER_ACTIVE, width=2)
    f_clk = font("mono_bold", 42)
    cw_clk = int(draw.textlength(clock_str, font=f_clk))
    draw.text((931 - cw_clk // 2, 36), clock_str, font=f_clk, fill=TEXT)

    # --- 2. CAPTION BANNER (y = 104..248) ---
    # First 2s scroll-stopper highlight glow!
    intro_boost = max(0.0, 1.0 - frame_idx / 54.0)
    cap_outline = CYAN_BRIGHT if intro_boost > 0.1 else BORDER_ACTIVE
    draw.rounded_rectangle((36, 104, 1044, 248), radius=20, fill=PANEL_ALT, outline=cap_outline, width=2)
    # Neon left accent stripe
    draw.rounded_rectangle((36, 104, 48, 248), radius=6, fill=CYAN)

    f_cap = font("sans_extra", 34)
    draw.text((70, 126), tl.caption_line1, font=f_cap, fill=TEXT)
    draw.text((70, 178), tl.caption_line2, font=f_cap, fill=CYAN_BRIGHT)

    # Scroll-stopper kinetic sweep underline in first 1.8s
    if frame_idx < 56:
        sweep_w = int(950 * ease_out_cubic(frame_idx / 40.0))
        draw.rounded_rectangle((70, 232, 70 + sweep_w, 238), radius=3, fill=EMERALD)

    # --- 3. FILE TREE + TELEMETRY ROW (y = 266..540) ---
    draw_panel(draw, (36, 266, 626, 540), "FILES  build/", f"{len(visible_files)} items", EMERALD, active=False)
    ty = 326
    f_tree = font("mono_semi", 22)
    f_small = font("mono_bold", 17)
    items = list(visible_files.items())[-6:]
    for idx, (path, (ln_cnt, app_frame)) in enumerate(items):
        is_last = idx == len(items) - 1
        if frame_idx >= BUILD_END_FRAME:
            is_curr = path.endswith(".mp4")
        else:
            is_curr = path == active_file
        is_new = (frame_idx - app_frame) < 24
        if is_curr:
            hi_fill = (44, 18, 56) if path.endswith(".mp4") else (18, 42, 66)
            draw.rounded_rectangle((50, ty - 4, 612, ty + 29), radius=8, fill=hi_fill)
        branch = "└── " if is_last else "├── "
        draw.text((58, ty), branch, font=f_tree, fill=TEXT_MUTED)
        dot_col = file_accent(path)
        draw.ellipse((114, ty + 8, 126, ty + 20), fill=dot_col)
        short_name = path.replace("build/", "")
        draw.text((136, ty), short_name, font=f_tree, fill=TEXT if is_curr else TEXT_DIM)

        # Right side: +NEW flash or line/frame count
        if is_new:
            draw.rounded_rectangle((496, ty - 1, 598, ty + 25), radius=7, fill=(12, 52, 40), outline=EMERALD, width=1)
            draw.text((512, ty + 2), "+ NEW", font=f_small, fill=EMERALD)
        else:
            meta_txt = "600 fr" if path.endswith(".mp4") else f"{ln_cnt} ln"
            mw = int(draw.textlength(meta_txt, font=f_small))
            draw.text((602 - mw, ty + 4), meta_txt, font=f_small, fill=dot_col if is_curr else TEXT_MUTED)
        ty += 34

    # Right card: Live Session Telemetry
    draw_panel(draw, (644, 266, 1044, 540), "LIVE METRICS", "REAL LOG", AMBER, active=False)
    metrics = [
        ("FILES", str(len(visible_files)), CYAN),
        ("LINES", str(total_lines), EMERALD),
        ("CMDS", str(total_cmds), AMBER),
    ]
    mx = 666
    for label, val, col in metrics:
        draw.rounded_rectangle((mx, 332, mx + 114, 450), radius=14, fill=PANEL_ALT, outline=BORDER, width=1)
        fv = font("mono_bold", 34)
        vw = int(draw.textlength(val, font=fv))
        draw.text((mx + 57 - vw // 2, 352), val, font=fv, fill=col)
        fl = font("sans_bold", 16)
        lw = int(draw.textlength(label, font=fl))
        draw.text((mx + 57 - lw // 2, 412), label, font=fl, fill=TEXT_DIM)
        mx += 122

    # Activity pulse visualizer bar inside telemetry card
    draw.text((666, 466), "BUILD ACTIVITY", font=font("mono_bold", 16), fill=TEXT_MUTED)
    bx0 = 666
    for bi in range(22):
        # Deterministic organic wave tied to active_idx + frame_idx
        bar_t = bi / 21.0
        active_bar = bar_t <= build_t
        amp = 0.25 + 0.75 * abs(math.sin((bi * 0.7) + (frame_idx * 0.14 if active_bar else 0.0)))
        bh = int(34 * amp) if active_bar else 6
        bcol = CYAN if active_bar else BORDER
        if active_bar and bi == int(build_t * 21):
            bcol = EMERALD
        draw.rounded_rectangle(
            (bx0 + bi * 16, 524 - bh, bx0 + bi * 16 + 11, 524),
            radius=3,
            fill=bcol,
        )

    # --- 4. CODE EDITOR PANEL (y = 558..1260) ---
    is_writing = active_idx < len(tl.events) and tl.events[active_idx]["kind"] == "write"
    ed_title = active_file or "build/logger.py"
    tok_lines = tl.file_tokens.get(ed_title, [])
    total_f_lines = len(tok_lines)
    shown_lines = max(1, int(total_f_lines * active_file_progress)) if total_f_lines else 0
    ed_badge = f"Ln {shown_lines}/{total_f_lines}" if total_f_lines else "READY"
    draw_panel(
        draw,
        (36, 558, 1044, 1260),
        f"EDITOR  {ed_title}",
        ed_badge,
        CYAN if is_writing else TEXT_DIM,
        active=is_writing and frame_idx < BUILD_END_FRAME,
        chrome_h=48,
    )

    f_code = font("mono_medium", 22)
    f_lnum = font("mono_medium", 20)
    max_visible_lines = 20
    start_ln = max(0, shown_lines - max_visible_lines + 2)
    end_ln = min(total_f_lines, start_ln + max_visible_lines)

    # Gutter divider
    draw.line((114, 608, 114, 1254), fill=BORDER, width=1)

    cy = 618
    for ln_i in range(start_ln, end_ln):
        is_active_line = (ln_i == shown_lines - 1) and is_writing and frame_idx < BUILD_END_FRAME
        if is_active_line:
            draw.rectangle((40, cy - 3, 1040, cy + 27), fill=(18, 38, 62))
        lnum_str = f"{ln_i + 1:3d}"
        draw.text((52, cy + 2), lnum_str, font=f_lnum, fill=CYAN if is_active_line else TEXT_MUTED)

        cx = 128
        max_x = 1024
        spans = tok_lines[ln_i]
        # Partial typing effect on the active frontier line
        char_budget = 999
        if is_active_line:
            frac = (total_f_lines * active_file_progress) - (shown_lines - 1)
            full_text_len = sum(len(s) for s, _ in spans)
            char_budget = max(1, int(full_text_len * max(0.15, frac)))

        drawn_chars = 0
        for text_chunk, col in spans:
            if drawn_chars >= char_budget:
                break
            chunk = text_chunk[: max(0, char_budget - drawn_chars)]
            if not chunk:
                continue
            cw = draw.textlength(chunk, font=f_code)
            if cx + cw > max_x:
                chunk = truncate_text(draw, chunk, f_code, max(20, int(max_x - cx)))
                draw.text((cx, cy), chunk, font=f_code, fill=col)
                cx = max_x
                break
            draw.text((cx, cy), chunk, font=f_code, fill=col)
            cx += cw
            drawn_chars += len(chunk)

        if is_active_line and (frame_idx // 4) % 2 == 0 and cx < max_x - 10:
            draw.rectangle((int(cx) + 2, cy + 2, int(cx) + 14, cy + 25), fill=CYAN)

        cy += 31

    # --- 5. TERMINAL PANEL (y = 1278..1800) ---
    is_cmd = active_idx < len(tl.events) and tl.events[active_idx]["kind"] == "cmd"
    last_exit = cmd_history[-1][0].get("exit_code", 0) if cmd_history else 0
    term_badge = f"exit {last_exit}" if cmd_history else "bash"
    term_col = EMERALD if last_exit == 0 else CORAL
    draw_panel(
        draw,
        (36, 1278, 1044, 1800),
        "TERMINAL  bash",
        term_badge,
        term_col,
        active=is_cmd and frame_idx < BUILD_END_FRAME,
        chrome_h=46,
    )

    # Flatten recent real commands + real outputs into terminal lines
    term_rows: list[tuple[str, tuple[int, int, int], bool]] = []
    for ev, _ef, lp, is_last_cmd in cmd_history:
        cmd_txt = ev["cmd"]
        if is_last_cmd and lp < 0.45 and frame_idx < BUILD_END_FRAME:
            cut = max(4, int(len(cmd_txt) * (lp / 0.45)))
            term_rows.append((cmd_txt[:cut], TEXT, True))
        else:
            term_rows.append((cmd_txt, TEXT, True))
            out_lines = ev.get("output", [])[:4]
            show_n = len(out_lines) if not is_last_cmd else int(len(out_lines) * min(1.0, (lp - 0.35) / 0.65))
            for ol in out_lines[:max(0, show_n)]:
                if ol.strip():
                    col = CORAL if ev.get("exit_code", 0) != 0 else TEXT_DIM
                    term_rows.append((ol, col, False))

    f_term = font("mono_medium", 21)
    f_term_b = font("mono_bold", 21)
    vis_term = term_rows[-14:]
    ty = 1336
    for row_txt, col, is_prompt in vis_term:
        if is_prompt:
            draw.text((54, ty), "$", font=f_term_b, fill=EMERALD)
            clipped = truncate_text(draw, row_txt, f_term_b, 946)
            draw.text((78, ty), clipped, font=f_term_b, fill=col)
        else:
            clipped = truncate_text(draw, row_txt, f_term, 964)
            draw.text((62, ty), clipped, font=f_term, fill=col)
        ty += 31

    # --- 6. BOTTOM TIMELINE BAR (y = 1818..1892) ---
    draw.rounded_rectangle((36, 1818, 1044, 1890), radius=16, fill=PANEL, outline=BORDER, width=2)
    draw.text((58, 1842), clock_str, font=font("mono_bold", 21), fill=CYAN)
    tot_str = fmt_clock(tl.total_elapsed_s)
    tw_tot = int(draw.textlength(tot_str, font=font("mono_bold", 21)))
    draw.text((1022 - tw_tot, 1842), tot_str, font=font("mono_bold", 21), fill=TEXT_DIM)

    bar_x0, bar_x1 = 154, 924
    bar_y = 1854
    draw.rounded_rectangle((bar_x0, bar_y - 6, bar_x1, bar_y + 6), radius=6, fill=(24, 36, 58))
    fill_x = bar_x0 + int((bar_x1 - bar_x0) * build_t)
    if fill_x > bar_x0 + 6:
        draw.rounded_rectangle((bar_x0, bar_y - 6, fill_x, bar_y + 6), radius=6, fill=CYAN)
        draw.ellipse((fill_x - 9, bar_y - 9, fill_x + 9, bar_y + 9), fill=TEXT, outline=CYAN, width=3)

    return img


def composite_player_reveal(
    base_img: Image.Image,
    frame_idx: int,
    inner_frame_img: Image.Image,
    inner_frame_idx: int,
    recursion_depth: int = 1,
) -> Image.Image:
    """Overlay the floating vertical video player playing THIS VERY VIDEO."""
    if frame_idx < PLAYER_START_FRAME:
        return base_img

    t_open = ease_out_cubic((frame_idx - PLAYER_START_FRAME) / 18.0)

    # Dim the IDE workspace below the caption banner so the caption stays crystal-clear
    rgba = base_img.convert("RGBA")
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dim)
    dd.rectangle((0, 260, W, H), fill=(4, 7, 14, int(155 * t_open)))
    rgba = Image.alpha_composite(rgba, dim)

    # Target floating player geometry (exact 9:16 inner video viewport!)
    # Inner video viewport: 720 x 1280 (exact 9:16!)
    # Outer player chrome: 744 x 1434 centered horizontally at x=168..912, y=284..1718
    full_w, full_h = 744, 1434
    scale = 0.25 + 0.75 * t_open
    pw = max(120, int(full_w * scale))
    ph = max(220, int(full_h * scale))
    cx, cy = W // 2, 1004
    x0, y0 = cx - pw // 2, cy - ph // 2
    x1, y1 = x0 + pw, y0 + ph

    # Soft neon drop shadow behind floating player
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((x0 - 12, y0 - 8, x1 + 12, y1 + 20), radius=28, fill=(56, 189, 248, int(90 * t_open)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    rgba = Image.alpha_composite(rgba, shadow)

    # Build full-res player card at 744x1434 then scale cleanly for buttery animation
    card = Image.new("RGBA", (full_w, full_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, full_w - 1, full_h - 1), radius=24, fill=(11, 17, 30, 255), outline=CYAN_BRIGHT, width=3)

    # Top chrome bar (h = 56)
    cd.rounded_rectangle((3, 3, full_w - 4, 56), radius=20, fill=CHROME)
    cd.rectangle((3, 36, full_w - 4, 56), fill=CHROME)
    for i, col in enumerate((CORAL, AMBER, EMERALD)):
        tx = 26 + i * 22
        cd.ellipse((tx - 6, 22, tx + 6, 34), fill=col)
    cd.text((98, 16), "PLAYER  build/video.mp4", font=font("mono_bold", 21), fill=TEXT)

    badge = "FRAME IN FRAME" if inner_frame_idx >= PLAYER_START_FRAME else "PLAYING SELF"
    bcol = MAGENTA if inner_frame_idx >= PLAYER_START_FRAME else EMERALD
    fb = font("mono_bold", 17)
    bw = int(cd.textlength(badge, font=fb))
    cd.rounded_rectangle(
        (full_w - bw - 34, 13, full_w - 14, 43),
        radius=9,
        fill=(bcol[0] // 5, bcol[1] // 5, bcol[2] // 5),
        outline=bcol,
        width=1,
    )
    cd.text((full_w - bw - 24, 17), badge, font=fb, fill=bcol)

    # Paste inner video frame (720 x 1280)
    inner_resized = inner_frame_img.resize((720, 1280), Image.Resampling.BILINEAR)
    card.paste(inner_resized, (12, 60))
    cd.rectangle((12, 60, 732, 1340), outline=BORDER_ACTIVE, width=2)

    # Bottom player transport bar (y = 1344..1430)
    inner_sec = inner_frame_idx / FPS
    inner_t = min(1.0, inner_frame_idx / max(1, TOTAL_FRAMES - 1))
    # Play triangle icon
    cd.polygon([(26, 1366), (26, 1396), (50, 1381)], fill=EMERALD)
    cd.text(
        (66, 1369),
        f"{fmt_clock(inner_sec)} / 00:20",
        font=font("mono_bold", 21),
        fill=TEXT,
    )
    meta_r = f"1080x1920 • 30fps • {recursion_depth}x LOOP" if inner_frame_idx >= PLAYER_START_FRAME else "1080x1920 • 30fps • H.264"
    fm = font("mono_semi", 18)
    mrw = int(cd.textlength(meta_r, font=fm))
    cd.text((full_w - mrw - 22, 1372), meta_r, font=fm, fill=MAGENTA if inner_frame_idx >= PLAYER_START_FRAME else TEXT_DIM)

    # Scrubber bar
    sx0, sx1, sy = 26, full_w - 26, 1412
    cd.rounded_rectangle((sx0, sy - 4, sx1, sy + 4), radius=4, fill=(30, 44, 72))
    sfill = sx0 + int((sx1 - sx0) * inner_t)
    cd.rounded_rectangle((sx0, sy - 4, max(sx0 + 6, sfill), sy + 4), radius=4, fill=MAGENTA if inner_frame_idx >= PLAYER_START_FRAME else EMERALD)
    cd.ellipse((sfill - 7, sy - 7, sfill + 7, sy + 7), fill=TEXT)

    if scale < 0.999:
        card = card.resize((pw, ph), Image.Resampling.BILINEAR)
    rgba.alpha_composite(card, (x0, y0))
    return rgba.convert("RGB")
