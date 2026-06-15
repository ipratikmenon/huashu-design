# typirOS — Progress Log

Reverse-chronological. Every working session gets an entry.

---

## 2026-06-15 — Session 3: Phase 1 M2 — conversation depth

- Extended `memory.py`: `last_inbound_contact`, `last_action`,
  `channel_prefs`, `macros`, `last_raw`.
- Extended `intent.py`: new `Correction` / `MacroDefine` result types;
  grammar branches for bare-channel/SIM corrections ("no, secondary",
  "whatsapp"), macro definitions ("when i type gm, ..."), and pronoun
  resolution ("call him back" / "message her back" — PRD §13).
- Extended `bridge.py`: tracks `memory.last_action` after `make_call` /
  `send_message`; added `_correct` routing and `_apply_correction()` (redo
  last action on the other SIM, or on a new channel — persisting channel
  corrections into `channel_prefs`, PRD §11).
- Rewrote `main.py`: wires up `/again` / `/redo` recall, macro invocation
  (`_run_macro`), and dispatch of the new `Correction` / `MacroDefine`
  results, alongside the existing pending-slot filling and `/sim` injection.
- **Bug fix:** macro-definition regex (`when i type (\S+)[,]?...`) was
  greedy and swallowed the trailing comma into the macro name (`gm,`
  instead of `gm`), so the macro never matched on invocation. Fixed with a
  lazy quantifier (`(\S+?)`).
- Added `shell/demo_m2.txt` covering all M2 scenarios: SIM correction,
  channel correction + `channel_prefs` persistence, `call him back` /
  `message him back` pronoun resolution, macro define + invoke (including a
  queue digest inside the macro), and `/again`. Verified end-to-end;
  re-ran `shell/demo.txt` to confirm no M1 regressions.
- Updated `shell/README.md` to document the new M2 features and demo.
- Logged WIF-010 (pending-prompt escape hatch) to `what-ifs.md`, surfaced
  directly by this session's testing.

## 2026-06-11 — Session 2: Tracking system + PRD v1.2 + Phase 1 M1 shell

- Added PRD §19 — Distraction-Free Typing-First Addendum (v1.2): pull-not-push
  notifications, focus sessions, slash commands, macros, visual minimalism,
  voice demoted to accessibility layer, physical keyboard first-class, What-If
  Protocol formalized.
- Created tracking system: plans.md (strategy + working agreement), tasks.md
  (work items), progress.md (this file), what-ifs.md (speculative backlog).
- Built Phase 1 M1: runnable typing-first chat shell prototype in
  `shell/typiros_shell/` — deterministic Tier 1 grammar parser, Bridge Layer
  with error translation, mock telephony/device/productivity backends, contact
  disambiguation chips, context strips, quiet notification queue.
- Verified end-to-end: scripted demo covering the Phase 1 success metric
  (call, SMS, alarm, setting change) passes.

## 2026-06-11 — Session 1: Repo reboot

- Removed all huashu-design content (AI design-generation skill — no overlap
  with an OS project). Kept and adapted LICENSE (MIT), .gitignore, README.
- Project named **typirOS** (PRD text used "VOXOS"; substituted throughout).
- Committed PRD.md v1.1, README rewrite, kernel/shell/bridge scaffold, and
  8 Managed Agent YAML definitions (agents/*.yaml).
- Noted: actual GitHub repo rename to `typiros` requires owner action in
  repo Settings (no rename API access from this session).
