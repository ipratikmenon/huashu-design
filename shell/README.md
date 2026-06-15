# Shell

The chat-window UI — the entire user-facing surface of typirOS (PRD §8),
typing-first and distraction-free (PRD §19).

## Phase 1 prototype (runnable now)

A dependency-free Python implementation of the single loop (PRD §3):
deterministic Tier 1 grammar parser → Bridge Layer → mock backends →
one-line confirmation.

```bash
cd shell
python3 -m typiros_shell              # interactive
python3 -m typiros_shell < demo.txt   # scripted M1 end-to-end demo
python3 -m typiros_shell < demo_m2.txt # scripted M2 conversation-depth demo
```

What works:

- **Grammar (PRD §10):** `call lena`, `call lena through secondary`,
  `message philip sharma running late`, `set alarm for 7am`,
  `set brightness to low`, `turn off wifi`, `remind me to call mom at 6pm`,
  `set a timer for 10 minutes`, `end call`
- **Slash fast paths (PRD §19.3):** `/call`, `/msg`, `/remind`, `/missed`,
  `/help`, `/quit`, `/again`
- **Disambiguation chips (PRD §11):** `message phil` → `[1] Philip Sharma  [2] Philip D'Souza`
- **Context strips (PRD §9):** active call and running timer render as a
  text header, max 3
- **Quiet queue (PRD §19.1):** inbound events queue silently (`/sim sms
  lena: hey` to simulate); only a `•N` prompt indicator appears; pull the
  digest with `what did i miss`
- **Session memory & pronoun resolution (PRD §13):** `call him back` /
  `message her back` resolve to the most recent inbound contact (falling
  back to the most recent contact interacted with)
- **Corrections (PRD §11, §19.3):** after any call or message, a bare
  `no, secondary` / `secondary` re-dispatches the last action on the other
  SIM; a bare channel name (`whatsapp`, `telegram`, …) re-sends the last
  message on that channel and remembers it as the contact's preferred
  channel (`channel_prefs`)
- **User-defined macros (PRD §19.3):** `when i type gm, turn off dnd and
  what did i miss` defines `gm`; typing `gm` afterwards runs both
  sub-commands through the same parse/dispatch pipeline
- **Recall last command (PRD §19.3):** `/again` (or `/redo`) re-runs the
  most recently typed line — handy after a typo or to repeat a digest pull

## Architecture

```
typiros_shell/
├── main.py           # REPL: prompt, strips header, pending-slot filling,
│                      #   macro invocation, /again recall, /sim injection
├── intent.py         # Tier 1 deterministic parser (grammar, slash
│                      #   commands, corrections, macro definitions,
│                      #   pronoun resolution)
├── bridge.py         # Bridge Layer: routing, last_action tracking,
│                      #   correction re-dispatch, error→language translation
├── contacts.py       # contact store, prefix resolution, 2-chip max
├── memory.py         # session memory (last SIM/contact, last_action,
│                      #   channel_prefs, macros, pending, last_raw)
├── notifications.py  # quiet queue + digest
└── backends/         # mocks with PRD §5 tool-manifest signatures
    ├── telephony.py  # make_call / end_call / send_message
    ├── device.py     # set_setting
    └── productivity.py # alarms, reminders, timers
```

The UI layer (main.py) is deliberately thin: M5 replaces it with a TUI and
later a mobile shell without touching intent/bridge/backends. Off-grammar
input currently fails in language; M4 adds the Tier 1 local-LLM fallback.

See [plans.md](../plans.md) for milestones M1–M5.
