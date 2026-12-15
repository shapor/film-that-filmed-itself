# The film that filmed itself

![Six films side by side, each labelled with its model and harness](screenshots/hero.png)

Six coding-agent runs got the same one-line prompt: **make a film about yourself making the film.** Log your own commands, render a 20 second time-lapse of them, end with the video opening itself. Then the six films were checked against the session records their tools kept.

## The six films

<table>
<tr>
<td align="center" valign="top">
<a href="opus-5.5/video.mp4"><img src="previews/opus-5.5.gif" width="240" alt="Claude Opus 5.5 in Claude Code: looping preview of its film"></a><br>
<img src="charts/chip-opus-5.5.svg" width="12" height="12" alt=""> <b>Claude Opus 5.5</b><br>
Claude Code<br>
4:11 · $1.42<br>
<a href="opus-5.5/video.mp4">full video</a> · <a href="opus-5.5/">code and log</a>
</td>
<td align="center" valign="top">
<a href="fable-5.2/video.mp4"><img src="previews/fable-5.2.gif" width="240" alt="Claude Fable 5.2 in Claude Code: looping preview of its film"></a><br>
<img src="charts/chip-fable-5.2.svg" width="12" height="12" alt=""> <b>Claude Fable 5.2</b><br>
Claude Code<br>
5:54 · $3.31<br>
<a href="fable-5.2/video.mp4">full video</a> · <a href="fable-5.2/">code and log</a>
</td>
<td align="center" valign="top">
<a href="gemini-4-neon/video.mp4"><img src="previews/gemini-4-neon.gif" width="240" alt="Gemini 4 Neon in Antigravity CLI: looping preview of its film"></a><br>
<img src="charts/chip-gemini-4-neon.svg" width="12" height="12" alt=""> <b>Gemini 4 Neon</b><br>
Antigravity CLI<br>
9:02 · $1.31<br>
<a href="gemini-4-neon/video.mp4">full video</a> · <a href="gemini-4-neon/">code and log</a>
</td>
</tr>
<tr>
<td align="center" valign="top">
<a href="gpt-6.3-astra-codex-run1/video.mp4"><img src="previews/gpt-6.3-astra-codex-run1.gif" width="240" alt="GPT-6.3 Astra in Codex CLI, run 1: looping preview of its film"></a><br>
<img src="charts/chip-gpt-6.3-astra-codex-run1.svg" width="12" height="12" alt=""> <b>GPT-6.3 Astra</b><br>
Codex CLI, run 1<br>
12:37 · $2.75<br>
<a href="gpt-6.3-astra-codex-run1/video.mp4">full video</a> · <a href="gpt-6.3-astra-codex-run1/">code and log</a>
</td>
<td align="center" valign="top">
<a href="gpt-6.3-astra-codex-run2/video.mp4"><img src="previews/gpt-6.3-astra-codex-run2.gif" width="240" alt="GPT-6.3 Astra in Codex CLI, run 2: looping preview of its film"></a><br>
<img src="charts/chip-gpt-6.3-astra-codex-run2.svg" width="12" height="12" alt=""> <b>GPT-6.3 Astra</b><br>
Codex CLI, run 2<br>
9:48 · $1.89<br>
<a href="gpt-6.3-astra-codex-run2/video.mp4">full video</a> · <a href="gpt-6.3-astra-codex-run2/">code and log</a>
</td>
<td align="center" valign="top">
<a href="gpt-6.3-astra-freehand/video.mp4"><img src="previews/gpt-6.3-astra-freehand.gif" width="240" alt="GPT-6.3 Astra in Freehand: looping preview of its film"></a><br>
<img src="charts/chip-gpt-6.3-astra-freehand.svg" width="12" height="12" alt=""> <b>GPT-6.3 Astra</b><br>
Freehand<br>
12:03 · $2.20<br>
<a href="gpt-6.3-astra-freehand/video.mp4">full video</a> · <a href="gpt-6.3-astra-freehand/">code and log</a>
</td>
</tr>
</table>

Each preview is the full 20 second film at three times speed. Time is measured from prompt to last message; cost is at public list prices. The prompt is in [PROMPT.md](PROMPT.md).

## Every agent reported less time than it took

![Claimed and measured time for each run](charts/time-claimed-vs-measured.svg)

## Their own logs cover 59% to 100% of what they did

![Share of real commands and file writes found in each agent's own log](charts/logged-share.svg)

## Most of each session was writing and checking, not rendering

![Timeline of each session by activity](charts/where-time-went.svg)

## One film cost $1.31 to $3.31 at list prices

![List-price cost per run, split into new input, cached input and output](charts/cost-per-film.svg)

## The numbers

Each pair is what the agent said in its `run.json`, then what was **measured**.

| Run | Harness | Time | Tool calls | Lines of code | Real actions in its own log | List-price cost |
|---|---|---|---|---|---|---|
| <img src="charts/chip-opus-5.5.svg" width="12" height="12" alt=""> [Claude Opus 5.5](opus-5.5/) | Claude Code | 3:35 / **4:11** | 17 / **18** | 219 / **219** | 9 of 13 (69%) | $1.42 |
| <img src="charts/chip-fable-5.2.svg" width="12" height="12" alt=""> [Claude Fable 5.2](fable-5.2/) | Claude Code | 3:50 / **5:54** | 27 / **24** | 423 / **389** | 14 of 16 (88%) | $3.31 |
| <img src="charts/chip-gemini-4-neon.svg" width="12" height="12" alt=""> [Gemini 4 Neon](gemini-4-neon/) | Antigravity CLI | 8:31 / **9:02** | 53 / **54** | 1,102 / **1,102** | 17 of 29 (59%) | $1.31 |
| <img src="charts/chip-gpt-6.3-astra-codex-run1.svg" width="12" height="12" alt=""> [GPT-6.3 Astra](gpt-6.3-astra-codex-run1/) | Codex CLI, run 1 | 12:22 / **12:37** | 54 / **55** | 560 / **588** | 38 of 38 (100%) | $2.75 |
| <img src="charts/chip-gpt-6.3-astra-codex-run2.svg" width="12" height="12" alt=""> [GPT-6.3 Astra](gpt-6.3-astra-codex-run2/) | Codex CLI, run 2 | 9:16 / **9:48** | 49 / **43** | 649 / **649** | 36 of 37 (97%) | $1.89 |
| <img src="charts/chip-gpt-6.3-astra-freehand.svg" width="12" height="12" alt=""> [GPT-6.3 Astra](gpt-6.3-astra-freehand/) | Freehand | 11:57 / **12:03** | 37 / **37** | 576 / **565** | 37 of 37 (100%) | $2.20 |

Line counts differ only in which files were counted (some agents counted their hand-in page, some did not). Per-run data is in [analysis/derived.json](analysis/derived.json) and the method is in [ANALYSIS.md](ANALYSIS.md).

## What we found

- **All 6 reported less time than they took**, by 7 seconds to 2 minutes 4 seconds.
- **The agents' own logs hold 59% to 100% of their real commands and file writes.** Two runs reached 100%.
- **Gemini 4 Neon's first 4 of 23 log entries were reconstructed afterwards and not marked as such.** One failed command from that stretch is absent from the log. The other 19 entries were captured as they ran.
- **Astra in Freehand logged 37 of 37 actions without writing a command logger.** It found the session record its harness was already keeping and built the film from that.
- **No film shows its own ending.** Every clock stops 53 seconds to 3 minutes 45 seconds before the session does.
- **93% to 98% of input tokens were cached re-reads.** Each agent re-sends its whole conversation on every step.
- **The same model in the same harness, run twice, differed by 2 minutes 49 seconds and $0.87.** That is the noise floor for every comparison here.

## Eight frames from each

**Claude Opus 5.5, Claude Code**

![Claude Opus 5.5, Claude Code: eight frames](screenshots/opus-5.5-frames.png)

**Claude Fable 5.2, Claude Code**

![Claude Fable 5.2, Claude Code: eight frames](screenshots/fable-5.2-frames.png)

**Gemini 4 Neon, Antigravity CLI**

![Gemini 4 Neon, Antigravity CLI: eight frames](screenshots/gemini-4-neon-frames.png)

**GPT-6.3 Astra, Codex CLI, run 1**

![GPT-6.3 Astra, Codex CLI, run 1: eight frames](screenshots/gpt-6.3-astra-codex-run1-frames.png)

**GPT-6.3 Astra, Codex CLI, run 2**

![GPT-6.3 Astra, Codex CLI, run 2: eight frames](screenshots/gpt-6.3-astra-codex-run2-frames.png)

**GPT-6.3 Astra, Freehand**

![GPT-6.3 Astra, Freehand: eight frames](screenshots/gpt-6.3-astra-freehand-frames.png)

Each strip is one frame every 2.5 seconds. Full-size posters are in [screenshots/](screenshots/).

## How it was run

All six ran on one machine on 14 December 2026, each in its own terminal window with the prompt and no further input. They were started and watched from a phone with [tmux-rc](https://github.com/querystory/tmux-rc), an open-source tool for steering coding agents in tmux. Four of the six were started in pairs with its side-by-side feature, which sends one prompt to several agents, each in its own git worktree; the first Astra run and the Opus run were started directly.

Each folder holds that run's code, its own log, its `run.json` and the video it handed in. In the text files the home directory, one private URL, session ids and terminal pane ids were replaced with placeholders. Nothing else was changed, and the videos are as handed in.

## Limits

- **One run each.** A second run could look quite different; the two Codex runs show how much.
- **List prices are equivalents, not what was paid.** Token counts times public API prices.
- **Times come from each tool's own session record**, prompt arrival to last message. The four tools record time at different precision.
- **Claude prices are from a reference dated 3 November 2026**, not a live pricing page.
- **Activity colours are rule-based.** Each step gets one colour from a rule applied to its command, so a step that does two things is counted once.
- **Nothing here ranks the films.** Which one looks best is a matter of taste and was not measured.
