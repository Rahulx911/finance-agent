# Finance Companion Agent

A chat-first AI finance agent that remembers users across sessions and proactively connects past commitments to new decisions.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐
│  run.py     │────▶│  agent.py    │────▶│  tools.py  │
│  (entry)    │     │  (loop +     │     │  (provided  │
│             │     │   dispatch)  │     │   stubs)    │
└─────────────┘     └──────┬───────┘     └────────────┘
                           │
                    ┌──────▼───────┐     ┌──────────────┐
                    │  Anthropic   │     │  memory.py   │
                    │  Messages    │     │  (3-tier      │
                    │  API         │     │   JSON ledger)│
                    └──────────────┘     └──────────────┘
```

**Three-tier memory:**
- **Facts** — stable user info (goals, preferences, habits)
- **Commitments** — promises with deadlines and status tracking
- **Snapshots** — point-in-time financial data, explicitly marked stale

**Key design principle:** Memory stores *what the user cares about*. Tools reveal *what's true right now*. The agent is instructed never to quote stale numbers from memory.

## Setup

```bash
pip install anthropic
export ANTHROPIC_API_KEY="sk-ant-..."
```

## Running

```bash
# Session 1 (Monday, Nov 3)
python run.py 1

# Session 2 (Thursday, Nov 6) — reads memory.json from Session 1
python run.py 2

# Both back-to-back (demo mode)
python run.py
```

Transcripts are saved to `transcripts/session1.log` and `transcripts/session2.log`.

## File structure

```
finance-agent/
├── agent.py          # Agent loop, tool dispatch, memory extraction (~140 lines)
├── memory.py         # Three-tier memory layer (~65 lines)
├── run.py            # Entry point (~40 lines)
├── tools.py          # Provided tool stubs (do not modify)
├── sessions.md       # Provided user messages (do not modify)
├── writeup.md        # One-page writeup
├── memory.json       # Created at runtime — persists between sessions
└── transcripts/
    ├── session1.log  # Full transcript with tool calls + memory ops
    └── session2.log
```

Total code (agent.py + memory.py + run.py): **~245 lines**.

## What Session 2 demonstrates

1. **Memory** — Agent recalls the ₹30,000/month house fund commitment and food delivery reduction goal.
2. **Judgment** — Connects the MacBook question to the savings plan without being prompted.
3. **Tool vs. memory discipline** — Calls `get_account_balance()` and `get_upcoming_bills()` fresh instead of quoting Monday's numbers.
4. **Tool calling** — Sets a reminder (e.g., to revisit the MacBook decision after the house fund transfer).
