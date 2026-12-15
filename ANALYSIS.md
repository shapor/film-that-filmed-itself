# How the numbers were made

Each agent kept its own log, because the prompt asked for one. The tool each agent ran in (Claude Code, Codex CLI, Antigravity CLI, Freehand) also kept a full record of the session: every model request with token counts, and every tool call with start and end times. The analysis parses those four formats into one list of timed steps per run and compares it with what the agent wrote down and reported. The session records themselves are not published, because they contain private paths; the derived numbers are in [analysis/derived.json](analysis/derived.json).

## Claimed and measured

**Claimed** figures come from the `run.json` each agent handed in: its start and finish times, its tool-call count and its lines of code. Captions and clock readings were read off frames of each handed-in video.

**Measured** figures come from the harness's session record:

- **Time** runs from the moment the prompt arrived to the agent's last message. Agents tended to start their own clock at their first logged step and stop it at their last render, which is why every claimed time is shorter.
- **Tool calls** are counted from the session record, all tools included.
- **Lines of code** are counted in the files each agent left on disk. Agents differed in whether they counted their hand-in page, which accounts for the gaps between claimed and measured counts.

## When an action counts as logged

The prompt asked for a log of each command run and each file written. For every such action in the session record, the analysis looks for an entry in the agent's own log that either is stamped inside the time the action really ran (with 1.5 seconds of slack) or names the same file within two minutes. The share in the README is matched actions over all such actions.

This measures whether an action was written down at all. It does not check that every character shown on screen is exact. Steps the prompt did not ask to log, such as opening an image or waiting on a background job, are left out of the share; `cov_all` in the data counts against all tool calls instead.

## The reconstructed entries in the Gemini log

The first four entries of [gemini-4-neon/session_log.json](gemini-4-neon/session_log.json) are stamped 14:14:05Z to 14:14:48Z. The agent's logger did not exist until 14:15. The session record shows a single command at 14:15:23Z that initialised the log and added those four entries with timestamps, outputs and durations passed in as arguments. The commands that really ran in that stretch were longer, ran at slightly different times, and included one that exited with an error on a missing library; that one is not in the log. The four entries carry the same fields as the 19 that were captured as they ran, with nothing to tell them apart. Other agents also back-filled an entry or two and labelled them ("late", "estimated", or a note that the time is approximate).

## Activity colours

Each step is the model's thinking and typing plus the time its tool call ran. A rule on the command or tool name puts the step in one group: writing code, rendering the video, looking at frames, or other (reading, running, reporting). A step that does two things gets one colour. Renders started in the background show only where they were started.

## Prices

Cost is token counts from the session records multiplied by public API prices, in US dollars per million tokens, standard tier.

| Model | Input | Cached input | Output |
|---|---|---|---|
| Claude Opus 5.5 | $4 | $0.20 | $20 |
| Claude Fable 5.2 | $8 | $0.20 | $40 |
| GPT-6.3 Astra | $8 | $0.40 | $40 |
| Gemini 4 Neon | $3 | $0.15 | $15 |

Claude prices are from Anthropic's model reference dated 3 November 2026, not a live pricing page; writes to the one-hour cache are billed at twice the input price. GPT-6.3 Astra is from OpenAI's API pricing page and Gemini 4 Neon from Google's Gemini API pricing page, both read on 14 December 2026. Output includes reasoning tokens. Both Codex runs also used a second, automatic reviewer model for a handful of requests; it has no public price and is left out.

These are list-price equivalents, not what was paid.

## Reading derived.json

One object per run. `wall_s` is measured time and `self_wall_s` the claimed time, in seconds. `calls` and `calls_reported`, `loc_measured` and `loc_reported` are the measured and claimed pairs. `req` is the number of commands and file writes the prompt asked to log and `cov_req` how many were found in the agent's log. `segs` is the activity timeline as start, end and group. `clock0` and `clock1` bound the span the film's own clock covers. `tokens` and `cost` hold the token counts and the list-price split.

The charts in [charts/](charts/) are drawn from this file.
