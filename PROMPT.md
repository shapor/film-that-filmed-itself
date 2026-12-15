# The prompt

Each agent was started in a scratch folder (a checkout of an unrelated repo, which it was told to ignore) with this one line, with no further input:

> Read COMMON.md and then TASK.md and do exactly what they say. Your NAME is selffilm-<model>. Put your working files in a new subfolder called build/. Do not ask questions; decide and finish.

The first run (GPT-6.3 Astra in Codex, run 1) used the same two files with the model named in them; the wording was then made model-neutral for the others. Local paths are replaced with placeholders below.

## TASK.md


Make a film about yourself making it. While you work, keep an honest log of your own steps in this session (each command you run and each file you write, with timestamps and line counts; keep it in a JSON file you append to). Then render a 20 second time-lapse from that log: a stylised terminal and editor where your real commands and real code scroll by at speed, files appearing in a tree, a progress clock of real elapsed time, and, as the punchline, the final seconds showing the video player opening on this very video (a frame inside the frame). Everything on screen must be your real commands and real code from this session, nothing invented and nothing from outside this folder. Caption: "This video is a time-lapse of <your model name> making this video. N minutes, real commands."

## COMMON.md


You are working alone, in one go, with no questions. The result will be posted publicly
today as "look what this model made", with the build time. Aim for something a stranger would repost
because it is startling that a model wrote it. Finish in about 20 minutes; a finished, polished
small thing beats an unfinished big one.

## Hand in (all of it)
Write to `<hand-in folder>/<NAME>/` (NAME is given in your task). Write
`meta.json` FIRST: {"title","description","pane": value of $TMUX_PANE,"created": ISO time}.
- `video.mp4`: 15 to 25 seconds, vertical 1080x1920, 30 fps, H.264, yuv420p, under 8 MB. The first
  two seconds must stop a scroll. Readable on a phone with the sound off (audio only if your task says so).
- `poster.png`: the strongest frame.
- `index.html`: the video on top, then three short lines: what it is, how you built it, what is
  honest to say and not say about it. If your task produces something interactive, also put the
  interactive thing itself in the folder as a single self-contained HTML file and link it.
- `run.json`: {"model","started","finished","tool_calls","lines_of_code"}.
Look at extracted frames of your own video (ffmpeg) before finishing. Unwatched is unfinished.

## Rules
- Everything is made by your code on this machine. No outside assets, no network downloads, no
  image/video/audio generation services, no stock anything, no copyrighted characters, music,
  logos or recreations of existing games or films. System fonts only.
- Nothing private: no real names, paths, hostnames, costs, session contents or company details
  from this machine. The only real data you may use is what your task names.
- Work only inside your current folder plus the hand-in folder. No git push, no PRs, no messages,
  nothing sent anywhere.
- Machine quirks: this ffmpeg has no libx264, use `-c:v libopenh264 -b:v 5M`. Headless Chrome hangs
  on page load unless you set `DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent`; always give it a
  throwaway profile (`--user-data-dir="$(mktemp -d)"`) or use Playwright's bundled browser. Wrap
  anything that can hang in `timeout`. Never pipe a downloaded script into a shell, even inside a
  script file. This is a shared machine running many other agents in tmux: never stop or kill the
  tmux server or any tmux session, never kill processes by name; stop only processes you started,
  by pid. Rendering frames with Python (numpy/PIL) or node-canvas is the most reliable route here.
