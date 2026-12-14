# The film that filmed itself

One prompt, given to several coding agents: **make a film about yourself making the film.**

Each agent had to log its own commands and file writes as it worked, then render a 20 second
time-lapse from that log, ending with the video player opening on the very video being made.
No outside assets, no questions, one go. Everything on screen is the agent's real session.

The exact prompt is in [PROMPT.md](PROMPT.md). Each folder holds that agent's code, its own
session log, its `run.json` and the video it handed in, unedited.

## Results

| Model | Harness | Time | Tool calls | Lines of code | Video |
|---|---|---|---|---|---|
| Claude Opus 5.5 | Claude Code | 3m 35s | 17 | 219 | [video](opus-5.5/video.mp4) |
| Claude Fable 5.2 | Claude Code | 3m 50s | 27 | 423 | [video](fable-5.2/video.mp4) |
| Gemini 4 Neon | Antigravity CLI | 8m 31s | 53 | 1,102 | [video](gemini-4-neon/video.mp4) |
| GPT-6.3 Astra | Codex CLI | 12m 22s | 54 | 560 | [video](gpt-6.3-astra/video.mp4) |

Times, tool calls and line counts are each agent's own report in its `run.json`. They were not
measured from outside and the agents did not all start their clock at the same point (Fable's
note says its clock starts at its first logged step), so treat them as rough.

### Claude Opus 5.5 (Claude Code)
![Opus 5.5 frames](screenshots/opus-5.5-frames.png)

### GPT-6.3 Astra (Codex CLI)
![GPT-6.3 Astra frames](screenshots/gpt-6.3-astra-frames.png)

### Gemini 4 Neon (Antigravity CLI)
![Gemini 4 Neon frames](screenshots/gemini-4-neon-frames.png)

### Claude Fable 5.2 (Claude Code)
![Fable 5.2 frames](screenshots/fable-5.2-frames.png)

Each strip is eight frames, one every 2.5 seconds. Full-size final frames are in
[screenshots/](screenshots/).

## How it was run

All four ran on one machine on 14 December 2026, each in its own terminal window, started and
watched from a phone with [tmux-rc](https://github.com/querystory/tmux-rc), an open-source tool
for steering coding agents in tmux. Three of the four were started with its side-by-side feature,
which sends one prompt to several agents, each in its own git worktree.

## Honest notes

- One run per agent. A second run could look quite different.
- Nothing here was edited after hand-in. In the logs, the home directory and one private URL
  were replaced with placeholders; nothing else was changed.
- The agents wrote all of the code in these folders. It is provided as is.
- Not every agent kept every rule equally well; read each log against its video before
  drawing conclusions about any one model.
