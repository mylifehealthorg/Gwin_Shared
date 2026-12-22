# HANDOFF

Living status note for this repo. Update it after every prompt, so the next session (or person) can pick up without re-reading the chat.

Named `HANDOFF.md` to match what `gwinrules --check` looks for.

## Current state

- **Last updated:** 2026-12-13.
- **Branch:** `main`. Start new work from it.
- **What moved:** [mylifehealthorg/Gwin_Shared#14](https://github.com/mylifehealthorg/Gwin_Shared/pull/14) added `docs/rules.html` (rules and changelog page). [mylifehealthorg/Gwin_Shared#16](https://github.com/mylifehealthorg/Gwin_Shared/pull/16) fixed the split CI bullet in rule 1. [mylifehealthorg/Gwin_Shared#18](https://github.com/mylifehealthorg/Gwin_Shared/pull/18) added the agent pipeline kit section. [mylifehealthorg/Gwin_Shared#17](https://github.com/mylifehealthorg/Gwin_Shared/pull/17) adds `scripts/build-rules-page`. All four are merged.
- **Published:** GitHub Pages serves `main` from `/docs`. The page is live at `https://mylifehealthorg.github.io/Gwin_Shared/rules.html`. All of `docs/` is public there.
- **Next up:** merge [mylifehealthorg/Gwin_Shared#19](https://github.com/mylifehealthorg/Gwin_Shared/pull/19). It adds the CI check `rules-page`, which runs `sh scripts/build-rules-page.sh --check` on pull requests.
- **Review:** a fresh-context review of #17 gave APPROVE with no merge blockers. Its minor findings are open: the script does not stop on some Markdown that it cannot show (for example a table with no first pipe, or an HTML comment); some `**` globs outside code spans lose asterisks; the commit stamp can be old or wrong (uncommitted rule, or squash merge), so use merge commits. Not tested on Linux or macOS.
- **CI check (PR #19):** the job `rules-page` uses the default shallow checkout. `--check` does not call git. It compares only the rule text. It does not check the commit stamp, on purpose: the stamp needs full history, and a merge can change the correct commit with no change to the rule text. Tested on Linux (`ubuntu-latest`): a current page gives a green run; a rule file changed without a rebuild gives a red run ("The rule text in docs/rules.html is out of date"). In a shallow checkout the build without `--check` warns "this is a shallow clone", keeps the stamp, and changes only the rule text. To fix a red run: `sh scripts/build-rules-page.sh`, then commit `docs/rules.html`.
- **Open item:** in `docs/rules.html`, people write the titles, summaries, the pipeline kit section and the changelog by hand. The build script changes only the exact rule text and the commit stamp. The changelog has no entry for #14. To make the check block a merge, add `rules-page` as a required check in the branch rules (not done).
- **Deck:** PR #9 is merged. The owner has still to rehearse it and say what to cut or change; the five live-demo slides need a real `/feature` run in a pipeline project.
- **Other open drafts:** #12 (handoff log), #13 (`BACKLOG.md`) and #15 (handoff note).

## What's in the repo

| Area | Item | Status |
| --- | --- | --- |
| `scripts/` | `ascii-loader.sh` / `.ps1`: command line for the loader (`--demo`, `--demo-fail`, `STEPS_FILE`) | Done. Thin wrappers over the library |
| `scripts/` | `ascii-loader-lib.sh` / `.ps1`: the loader as a library (`loader_init` / `loader_step` / `loader_done`; `Initialize-Loader` / `Invoke-LoaderStep` / `Invoke-LoaderBlock` / `Complete-Loader`) | Done. Reviewed and hardened (see below) |
| `scripts/` | `install.sh` / `install.ps1`: link skills, agents, commands; install the token status line; `--loader` / `-Loader` for the ASCII view | Done. Plain output unchanged (diffed against a saved baseline) |
| `plugins/cc-token-statusline/` | Vendored from Alfafis/cc-token-statusline v0.4.5 (MIT). Only the status line scripts, plus `LICENSE` | Done |
| `INSTALL-PROMPT.md` | Step 6c: optional personal token status line. Previews with `--dry-run`, applies only on a second yes, skipped in cloud sessions, never fails the install. Step 7 reports it. Calls the plugin installer directly | Done |
| `docs/talks/the-harness.html` | Presenter deck (34 slides): shared rules, the pipeline kit, safe delivery. Self-contained, speaker script on screen (N hides it) | Draft. Built from the owner's earlier Preference+ deck |
| `HANDOFF.md` | This file | Kept up to date each prompt |

## Decisions

- **Statusline is on by default for `~/.claude`.** Opt out with `--no-statusline` / `-NoStatusline`. Skipped for `--target`, because a status line is a personal setting.
- **The plugin is vendored, not fetched at install time.** Installs stay offline and reproducible. Trade-off: updates are manual. To refresh, copy the newer `scripts/` and `.claude-plugin/plugin.json` from upstream and bump the version note in `plugins/README.md`.
- **Only the status line is kept** from the plugin. Its hooks and slash commands are not installed by this repo's installer.
- **PowerShell uses `py -3` before `python`.** A bare `python` can be a Microsoft Store stub that prints an ad.
- **The status line in `INSTALL-PROMPT.md` is an optional step 6c.** It is personal (`~/.claude`), not part of the project install. It asks yes or no first, previews with `--dry-run`, and applies only on a second yes. It runs the plugin installer directly, not `install.sh`, and never uses `--replace`.
- **`--loader` is opt-in.** Plain output stays the default, so logs and CI keep working. Off a terminal, `--loader` prints plain lines too.
- **The loader is a sourceable library**, so installers can run their own shell functions as steps. Shell steps run in a background subshell (animated). PowerShell steps that are external processes are animated; in-process script blocks run synchronously (a block cannot run in the background in the same session), which is fine for quick link operations.
- **Exit code 10 means "skipped"** in a loader step, shown as `[SKIP]` and counted as success (for example, a conflicting file left alone without `--force`).

## Loader review: what was found and fixed

Each was reproduced before fixing and re-tested after.

- Ctrl-C / SIGTERM did not exit, so an interrupt was reported as a failed step, left the child running, and exited 1. Now stops the step and its descendants, restores the cursor, exits 130.
- Temp log folders leaked on success. Now removed unless a step failed (the folder is then named in the summary).
- A steps-file line without ` | ` was executed as a command. Now every line is validated before anything runs.
- A long label wrapped and corrupted the display. Everything drawn is now cut to the terminal width.
- Result-line width was off by a few columns at narrow widths. Fixed.
- PowerShell: a one-line note collapsed to its last character (a function returning one item unrolls to a string). Fixed with `@()`.
- PowerShell: `$Host.UI.RawUI.WindowSize` reported a stale 80 on a pseudo-terminal. Now uses `[Console]::WindowWidth` first.
- PowerShell: `-WhatIf` leaked into the loader's own bookkeeping and stopped the status line step from running. Fixed with `-WhatIf:$false` on the library's cmdlets.
- `install.sh --help` printed code lines (my own earlier line-count slip). Now prints exactly the header comment.
- Hardening, not a confirmed bug: step stdin is closed; `NO_COLOR` and `TERM=dumb` are respected; fractional `sleep` falls back to `sleep 1`.

## Open items

- **Deck facts to keep in sync.** The deck quotes the rule titles, the `gwinrules --check` output format, the kit's caps (2 fix, 2 UAT, checkpoint 10, hard stop 30) and sample `settings.json` lines. If those change, update the deck. The `--check` output and the `HANDOFF.md` entry on two slides are labelled as examples.
- **Deck uses tiers, not model IDs.** The pipeline slides say "advanced tier" and "standard tier". Slide 14 shows an estimated average cost per completed task per step (~$1.50, $2.25, $4.50, $6.75, $9.00). Assumptions, stated on the slide: 500K input + 50K output tokens at medium effort, +50% tokens per effort step, no caching, list prices Nov 2026 (Sonnet $2/$10, Opus $4/$20, Fable $8/$40 per 1M). These are estimates, not measured. Replace with real numbers from logs, and re-check prices before each talk.
- **Verify on Windows** (PowerShell 7 and Windows Terminal): `scripts\ascii-loader.ps1 -Demo`, `scripts\install.ps1 -WhatIf`, then `scripts\install.ps1 -Loader`. The PowerShell code is tested under `pwsh` on Linux only. The link loop uses junctions, which are Windows-only, so it was exercised with `-Copy` instead.
- **The loader animation cannot show inside Claude Code.** Verified: in Claude Code's Bash tool, stdout is not a TTY, so the loader prints plain lines (the checklist and summary still work). The animation is for a human running `install --loader` in a real terminal. For an install that Claude runs (the `INSTALL-PROMPT.md` flow), Claude should report each step as it finishes instead. The `INSTALL-PROMPT.md` flow does not call the loader at all today.
- **Loader progress is hard to see while a step runs** (found while building the demo). The overall fill bar shows only at the start and the end. During a run you see the bouncing bar and "step N of M". The `Step done` face is cleared within milliseconds by the next step, so it is never visible. Fix idea: show the overall fill next to "step N of M" in the footer.
- The PowerShell interrupt path (Ctrl-C) was tested with SIGINT and restores the cursor and leaves no processes, but its exit code was not observed.
- Shell interrupt handling needs `pgrep` to stop grandchildren; without it only the step itself is stopped.

## Log

- **Prompt 1:** Built the ASCII loader (sh + ps1), tested both, committed, pushed, opened draft PR #4, subscribed to PR activity.
- **Prompt 2:** Watched PR #4 events. CI green, nothing to act on.
- **Prompt 3:** Created this handoff file. Installed the `cc-token-statusline` badge into the sandbox `~/.claude`. Vendored it into `plugins/`. Wired it into `install.sh` and `install.ps1` (default on, opt-out flag, personal target only). Documented it.
- **Prompt 4:** "continue" after switching the session model. State check only; added the loader-in-installers follow-up to Open items.
- **Prompt 5:** Added `--loader` / `-Loader` to both installers. Reviewed the loader code against real probes, fixed nine issues (listed above), split it into a library plus thin command-line wrappers, and verified plain-mode installer output is unchanged against saved baselines.
- **Prompt 6 (mid-turn):** Cloned `gwincode/gwin-claude-agent-pipeline-kit` read-only into `/home/user/gwincode/`. Also cleaned up four of my own test processes that a test-harness mistake had left stopped.
- **Prompt 7:** User marked PR #4 ready for review, then asked to merge it. CI was green and the PR mergeable with no review threads. Updated this file (PR state, next-change note) and merged with a merge commit, matching the repo's history.
- **Prompt 8:** User asked to add the status line to `INSTALL-PROMPT.md`, then said to do that in a new session. Restarted this branch from `main`. Answered whether the visual installer works when `INSTALL-PROMPT.md` is pasted into Claude Code (no animation there; plain checklist only, and the prompt does not call the loader). Recorded real animated runs and built a replay page to demo it. Found that overall progress is hard to see while a step runs. Recorded the `INSTALL-PROMPT.md` plan and these findings above. No code changed.
- **Prompt 9:** Added optional step 6c (token status line) to `INSTALL-PROMPT.md`, updated step 7 to report it, and updated the "Optional" and "To update later" lines. Fixed `README.md` ("Which path": the project and own-machine bullets). Tested the exact step 6c commands in throwaway homes: dry-run, apply, rerun, uninstall, plus a case with an existing status line (chained and restored) and a path with a space. The real `~/.claude` was not touched. `test-sandbox-install.sh` passes locally; it does not read the prompt text. `gwinrules` was not changed. Closed the `INSTALL-PROMPT.md` open item. Marked PR #6 ready at the user's request, then merged it (merge commit `fcb1da3`, CI green).
- **Prompt 10:** Fixed the stale "Current state" above (it still called PR #6 a draft). Restarted the branch from `main` because PR #6 was merged. Docs only. Merged as PR #7 (`17fdb58`).
- **Prompt 11:** Removed the stale `/steps.txt` open item. The file was not in the current container (checked `ls /steps.txt`, not found); it came from an earlier session's container. If a copy exists on the user's own computer, they can remove it there. Docs only.
- **Prompt 12:** Revised the owner's "The Harness" deck to present the shared rules, the pipeline and safe delivery. Read `instructions/`, `README.md`, `INSTALL-PROMPT.md`, `gwinrules.sh` and the pipeline kit (cloned read-only to the scratchpad) so every slide matches the files. Removed the Preference+ screenshot slides (no images in the repo). Kept the v0.30 catch story. Rendered it once at desktop and phone width: no horizontal overflow, no console errors.
- **Prompt 13:** Slide 14 (model routing ladder): added the relative cost per tier (Sonnet 1x, Opus 2x, Fable 4x) and the dated list prices. Prices come from the Claude API reference cached 2026-11-03. Republished the artifact. Push still blocked (403).
- **Prompt 14:** Slide 14 now shows dollars per completed task instead of ratios, as labelled estimates. Republished. Push still blocked (403).
- **Prompt 15:** Installed the `cachekeeper@claude-cache` plugin (v0.3.1, marketplace `the-cybersapien/claude-cache`) into this cloud session's `~/.claude`, at user scope. Read its hook code first: no network calls, and it runs only `tail` on the session transcript. Not part of this repo, and gone when the container is reclaimed. Push still blocked (403).
- **Prompt 16:** Wrote a paste-ready prompt to install cachekeeper for every cloud session (upload to claude.ai account plugins, plus setup scripts on each cloud environment, pinned to reviewed commit `af2b6c5`). cachekeeper is not in the Anthropic plugin directory (searched). Nothing changed in this repo except this line.
- **Prompt 17:** Write access came back. Pushed `claude/dreamy-pascal-f8f6ss` (5 commits plus this one). Draft PR creation failed twice with "invalid session" from the GitHub connector.
- **Prompt 18:** Opened draft PR #9 on the third try (the connector had reconnected). Subscribed to PR activity.
