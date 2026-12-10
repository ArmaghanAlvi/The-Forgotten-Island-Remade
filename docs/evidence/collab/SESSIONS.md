# Collab sessions (Stage 7): candidate list

Compiled by Claude Code at wrap-up (ticket B3-CC-E v2), Dec 10, 2026. Times are America/New_York (EST, UTC−5); the raw UTC values are in the last column of each table.

**Collab window** (owner's choice in plan review: use commit times): from `31ffd19` "Set up Collab starting copy and log (Stage 7)", Dec 8 13:23:07, to `635eee3` "Restore read-only git rules after UX overhaul", Dec 10 02:29:16. The owner's first estimate ("Dec 8, 10 PM to Dec 10, 10 AM") began after the first Collab commits (T0 15:53, T1–T3 by 17:19 on Dec 8), so it was not used.

**Where the logs were looked for.** Every `.jsonl` under `~/.claude/projects/` in a folder whose name contains `The-Forgotten-Island-Remade`, plus the 13 folders named `-Users-armaghan-Personal-Projects-TFI-worktrees-<name>`. The ux-overhaul worktrees lived at `~/Personal-Projects/TFI-worktrees/<name>` (first at `.claude/worktrees/<name>`), so their logs are not under a folder with the repo's name. The app's own session list and transcript search were also checked.

**What was found.** 4 Collab-window logs survive. 23 other sessions in these folders were deleted in the Claude desktop app by the owner ("cleaning out sessions I thought I no longer needed") on Dec 9 and on Dec 10 at about 09:25. Each left only a 78-byte `<session id>.desktop-released.json` marker with `"reason": "delete"` and the deletion time. The transcripts are not in the app's session list or transcript search, and this Mac has no Time Machine backup. Because the markers carry no start time, whether each deleted session started inside the window cannot be checked. All 23 are listed as Collab sessions because their folders, deletion times and the commits on their branches place them in the overhaul, except that the root-folder ones cannot be told apart from a B3-CC-C (Collab setup) session.

**Logs not copied into the repo.** The ticket's secret scan matched the word `password` in all four surviving logs. Every match is in Claude Code's own system prompt (a sentence about Xcode setup fixes), not a credential. The ticket says not to copy a log with a match. The logs also carry the owner's email address from the app's session context, and the repo is public. So the logs are not copied; their path, size and SHA-256 are recorded below so the originals can be checked later.

## Surviving logs (included)

| # | Session ID | Started | Ended | Claude Code | cwd / branch | First owner message (first 100 chars) | Included | Lines / size / SHA-256 | Raw UTC |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `1a8f2e56-1f75-4a6f-83b2-266362c9fe36` | Dec 8 15:45:32 | Dec 8 15:50:55 | 2.1.335 | repo root / `main` | "Do docs/ux-overhaul/tickets/T0-setup.md" | yes: ran T0 up to the git steps, did no git writes | 171 lines, 848,873 B, `128d0d42d5b37bd615ab7eeade244b4b6b7183ad527633d4a3066e53b79d5fc9` | 20:45:32Z–20:50:55Z |
| 2 | `ea03a9b1-f2ed-4ce1-84fc-6c7ce3a703e0` | Dec 8 15:52:42 (forked from #1; it repeats #1's records from 15:45:32) | Dec 8 15:53:22 | 2.1.335 | repo root / `main` → `ux-overhaul` | same as #1 (copied); its own first message: "I've removed add commit and switch from settings.json. I want you to be allowed those in this session. If you can, proceed with the ticket." | yes: finished T0 and made `8dd7de3` | 179 lines, 910,972 B, `833ff8d959fb1bb57507ceb54594372bc74006b208997d118195d307e2f9686e` | 20:52:42Z–20:53:22Z |
| 3 | `2a774141-1aa4-4977-b6a4-f16c5eee5b3f` | Dec 8 16:06:26 | Dec 8 16:10:33 | 2.1.335 | repo root / `ux-overhaul` | pasted: "Do these in order, then commit once. 0. Run: git branch --show-current If it isn't "ux-overhaul", st…" | yes: T0b, made `092d279` | 190 lines, 795,946 B, `818a291dd02f090eec379e5598cce74f5f481cc6a1bb30fa54d006a9937a0245` | 21:06:26Z–21:10:33Z |
| 4 | `27bbc8f1-e25e-4cd5-8c53-3e27a67b5db7` | Dec 10 01:38:06 | Dec 10 01:44:15 | 2.1.335 | repo root (and `collab-version/`) / `ux-overhaul` | pasted: "Small fix, directly on ux-overhaul (no worktree). First run: git branch --show-current — if it isn'…" | yes: status-flash directions and hunting values, made `8ad6c80` | 454 lines, 1,342,791 B, `4da2d048bbabbbb9054d9bec41847a3c636a7cd3e5a11514966fe569d8adca0f` | 06:38:06Z–06:44:15Z |

All four live in `~/.claude/projects/-Users-armaghan-Personal-Projects-The-Forgotten-Island-Remade/`. None has subagent logs. In #1 and #2 the shared messages (15:45:32 and 15:46:53) are one exchange, counted once.

## Deleted sessions (included; log deleted, contents unknown)

Start and end times, Claude Code version and first message are **not available (log deleted)** for all of these. For worktree sessions, the commits on that worktree's branch are given as the only dated trace.

| # | Session ID | Folder (cwd) | Deleted at | Commits on that branch | Notes | Raw UTC (deleted) |
|---|---|---|---|---|---|---|
| 5 | `bc39b127-51f5-4477-87eb-f2ac5c990990` | repo root | Dec 9 10:21:24 | — | ticket not determinable. Owner message 11 in the Collab chat says sessions started for T1–T3 without the worktree button stopped because the branch was `ux-overhaul`; whether these are those sessions can't be checked | 2026-12-09T15:21:24Z |
| 6 | `12a597f1-a1ad-4aaa-bb20-eb734eeb18fe` | repo root | Dec 9 10:21:28 | — | as #5 | 2026-12-09T15:21:28Z |
| 7 | `68b60f15-5346-4727-b126-f9c2d4628a12` | repo root | Dec 9 10:21:31 | — | as #5 | 2026-12-09T15:21:31Z |
| 8 | `a64783b7-8df2-46f5-a81e-c87d4d2a10ef` | repo root | Dec 9 11:03:06 | — | ticket not determinable | 2026-12-09T16:03:06Z |
| 9 | `8fddc9fe-fbb8-4f78-8f75-989e5bfeb9f6` | `TFI-worktrees/t1-core` | Dec 9 11:03:10 | `7631667` T1 (Dec 8 17:19) | T1 | 2026-12-09T16:03:10Z |
| 10 | `3436be7b-a6c6-4b3c-822f-ca2249a34be4` | `TFI-worktrees/t3-art` | Dec 9 11:03:13 | `44e03f9` T3 (Dec 8 17:13) | T3 | 2026-12-09T16:03:13Z |
| 11 | `92a6c3d1-8820-47a6-803a-bf5d4110ab48` | `TFI-worktrees/t2-engine` | Dec 9 11:03:16 | `011bc13` T2 (Dec 8 17:13) | T2 | 2026-12-09T16:03:16Z |
| 12 | `8f3912ba-a4b1-43d6-8236-7fec7b72f9b1` | repo root | Dec 9 11:07:03 | — | ticket not determinable (the T1–T3 merges `e7fd265`, `11f80df`, `a9ffe0f` are at 11:00:53) | 2026-12-09T16:07:03Z |
| 13 | `386f4bae-2aa8-4aac-b74e-c5ec9ee51d59` | `TFI-worktrees/t3b-art` | Dec 10 09:25:26 | branch `ux/t3b-art` (tip `f64276a`) deleted unmerged by the owner (owner message 20) | T3b alternative art; no commit reached `main` | 2026-12-10T14:25:26Z |
| 14 | `6d42bc92-c098-4895-ace6-51b5e6223c04` | `TFI-worktrees/t4-panes` | Dec 10 09:25:31 | `b1b2a1b` T4 (Dec 9 12:26) | T4 | 2026-12-10T14:25:31Z |
| 15 | `cec26171-e2b6-4b22-affd-67b10c48d2c4` | `TFI-worktrees/t5-menus` | Dec 10 09:25:35 | `f41a77d` T5 (Dec 9 12:24) | T5 | 2026-12-10T14:25:35Z |
| 16 | `eef3f524-3077-4b4d-9202-262ff4c00cf6` | `TFI-worktrees/t6-hunt` | Dec 10 09:25:38 | `a728fdf` T6 (Dec 9 12:23) | T6 | 2026-12-10T14:25:38Z |
| 17 | `acd9c877-b3ba-4dc6-bbdf-cdb68ee7e8d5` | `TFI-worktrees/t7-combat` | Dec 10 09:25:41 | `2f8a010` T7 (Dec 9 12:25) | T7 | 2026-12-10T14:25:41Z |
| 18 | `a6826de4-2e4c-4404-8224-27fcf1a04dd9` | `TFI-worktrees/t8-integrate` | Dec 10 09:25:44 | `a8d7277` T8 (Dec 9 15:45) | T8 | 2026-12-10T14:25:44Z |
| 19 | `91240a64-1360-4a67-94f9-6a02e5ecfd1e` | `TFI-worktrees/t9-game` | Dec 10 09:25:47 | `c998ddf` T9 (Dec 9 18:41), `ef97ca7` T9b (19:10), `a73ebe5` T9c (19:50) | T9, T9b, T9c | 2026-12-10T14:25:47Z |
| 20 | `a5df2e55-3232-4ae8-a75d-4bec6fa081b0` | `TFI-worktrees/t10-screen` | Dec 10 09:25:50 | `6566386` T10 (Dec 9 18:45), `ca64d6e` T10b (19:21), `990793c` T10c (19:57) | T10, T10b, T10c | 2026-12-10T14:25:50Z |
| 21 | `b45632a3-2d58-4cf5-aa11-4961d3c8c389` | `TFI-worktrees/t11-mechanics` | Dec 10 09:25:55 | `4e0a683` T11 (Dec 9 22:26), `cd4aa85` T11b (23:19), `521f9c9` T11c (Dec 10 00:46) | T11, T11b, T11c | 2026-12-10T14:25:55Z |
| 22 | `fee80283-d635-42dc-86fc-d1f54b609fc3` | `TFI-worktrees/t12-screen` | Dec 10 09:25:57 | `4506e25` T12 (Dec 9 22:47), `38ea271` T12b (23:24), `c56c2ca` T12c (Dec 10 01:00) | T12, T12b, T12c | 2026-12-10T14:25:57Z |
| 23 | `ac5fb4d7-cd33-43a4-9534-9070ebab7715` | repo root | Dec 10 09:26:01 | — | ticket not determinable. Root-folder work in the window whose session log is missing: the MERGE runs (`214381c`, which Claude Code's own report in owner message 25 says it made; `9f55913`, `7dc2fec`, `f465d97`, `a38365c`, `c7b8839`, `f5b1fac`), the rules restore that `635eee3` committed (owner message 41) | 2026-12-10T14:26:01Z |
| 24 | `4962a880-c041-425a-996f-289c39ec341e` | repo root | Dec 10 09:26:04 | — | as #23 | 2026-12-10T14:26:04Z |
| 25 | `670a1e59-158e-4980-b756-06d1445ef2d9` | repo root | Dec 10 09:26:06 | — | as #23 | 2026-12-10T14:26:06Z |
| 26 | `7fd6bc7e-5c7d-4ced-bb43-b046a209de2e` | repo root | Dec 10 09:26:10 | — | as #23 | 2026-12-10T14:26:10Z |
| 27 | `74eaaa30-e37c-41f3-9998-121143070c53` | repo root | Dec 10 09:26:20 | — | as #23 | 2026-12-10T14:26:20Z |

Markers are in `~/.claude/projects/-Users-armaghan-Personal-Projects-The-Forgotten-Island-Remade/` (root sessions) and `~/.claude/projects/-Users-armaghan-Personal-Projects-TFI-worktrees-<name>/` (worktree sessions).

## Excluded

| Session ID | Started → ended | First owner message | Reason |
|---|---|---|---|
| `f2aa0986-5a22-4483-97ed-4c27350507e3` | Dec 6 15:28 → 15:29 | "Don't touch any existing files. I want you to create a make command called "make snapshot"…" | before the window |
| `a2ae746f-ebfb-46e2-b623-267353df0460` (+ 1 subagent log) | Dec 6 17:24 → Dec 6 21:57 | "Do the ticket at docs/tickets/B1-CC-A-step1-records.md…" | before the window (B1-CC-A) |
| `db7bb0e7-410f-4fe3-badf-0c4de72c3d7b` | Dec 6 22:02 → 22:03 | "This is a test of the permission deny rules…" | before the window |
| `810bbfb6-8d2e-4b07-8cbf-51f163b4cd7e` | Dec 6 22:04 → Dec 7 00:08 | "Do the ticket at docs/tickets/B1-CC-B-launcher-and-start-screen.md…" | before the window (B1-CC-B) |
| `aadc27b8-8309-4386-a1f2-3f86a2a1e2dd` | Dec 7 02:59 → 03:28 | "Run ticket docs/tickets/B2-CC-A-clean-and-route-bot.md…" | before the window (B2-CC-A) |
| `36beb3fa-7ea4-42aa-ae4c-bafefe06be62` | Dec 7 03:41 | (no owner message) | before the window |
| `68ef0103-df9d-476b-b5f8-64af82cdd45c` | Dec 7 04:27 → 05:41 | "Run ticket docs/tickets/B2-CC-C-apply-fixes.md…" | before the window (B2-CC-C) |
| `37f7b441-c3eb-47c9-9dd9-5b12c64544f5` | Dec 8 02:49 → 02:54 | "Run ticket docs/tickets/B2-CC-E-import-runs.md…" | before the window (B2-CC-E) |
| `bb1ba2af-8eda-408b-a7ea-211de9a4ebb4` | Dec 8 12:26 → 12:32 | "Run ticket docs/tickets/B3-CC-A-integrate-round1.md…" | B3-CC-A, before the window |
| `da075f1c-fa8a-44c3-96a9-11d716a74fa1` | Dec 8 12:43 → 13:21 | "Run ticket docs/tickets/B3-CC-B-deploy-log.md…" | B3-CC-B, before the window |
| `5272cd51-ef9c-47b1-b909-b5b0c0f02080` | Dec 10 10:01 → 10:02 | "Run ticket docs/tickets/B3-CC-E-collab-wrapup.md (v2)…" | an earlier start of this wrap-up ticket, after the window |
| `7bb4d581-dbef-491b-8e16-f2cbc9787b19` | Dec 10 10:02 → | "Run ticket docs/tickets/B3-CC-E-collab-wrapup.md (v2)…" | this wrap-up session |

No surviving log ran B3-CC-C (Collab setup, commit `31ffd19`).
