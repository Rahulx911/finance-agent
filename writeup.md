# Writeup

## 1. Memory — What did you store after Session 1, and what did you deliberately *not* store?

**Stored:** User commitments (₹30,000 house fund transfer by Nov 25, goal to halve food delivery spending), behavioral facts (frustration with food delivery spending, interest in house down payment), and the reminder that was set. These are *durable* — they stay true across sessions and drive future advice.

**Deliberately not stored as memory:** Account balances, transaction totals, upcoming bill amounts. These are point-in-time numbers that go stale within hours. I store a labeled "snapshot" purely as a reference hint (so the agent knows *what kind of data* it saw before), but the system prompt explicitly warns the agent: "MAY BE STALE — re-check with tools." This forces Session 2 to call `get_account_balance()` and `get_upcoming_bills()` fresh rather than quoting Monday's numbers on Thursday.

**Why this split matters:** Memory tells the agent *what the user cares about*. Tools tell it *what's true right now*. Mixing the two produces the classic "stale data presented with confidence" failure mode.

## 2. Tools vs. LLM — One decision given to the LLM, one kept as code.

**Given to the LLM: whether to call a tool at all.** When Priya asks "should I buy this MacBook?", the agent must *judge* that it needs fresh balance data and upcoming bills before advising — that's not a rule I can hardcode. Different purchase questions might need different tool combinations.

**Kept as code: tool dispatch and arithmetic.** Once the LLM emits a `tool_use` block, my code parses the name and args, calls the Python function, and returns the raw result. The LLM never does `128000 - 25000 - 10000`; it reads the tool output which already contains computed totals. This eliminates the "LLM can't subtract" failure class entirely.

## 3. AI Usage

I used Claude (via Claude.ai and the API) throughout development. Specific examples:

- **Memory schema design:** Claude suggested storing full conversation transcripts as memory. I rejected this because (a) it bloats context on retrieval, (b) most of a conversation is ephemeral, and (c) it makes the agent lazy — it re-reads everything instead of learning to extract what matters. I replaced it with the three-tier system (facts, commitments, snapshots).

- **Prompt engineering:** Claude's first draft of the system prompt included detailed chain-of-thought instructions ("First check memory, then decide which tools..."). I removed this because Anthropic's tool_use already handles planning natively — adding metacognitive instructions just burned tokens and occasionally caused the model to narrate its reasoning instead of acting.

- **Code structure:** The agent loop's while-true pattern for handling multi-step tool calls was written with AI assistance, then simplified from a recursive approach to an iterative one for clarity.

## 4. One Week More — What would you redesign?

**Memory retrieval.** Right now `render_for_prompt` dumps all memory into the system prompt. With 50+ sessions this becomes a context-window problem. I'd add an embedding-based retrieval layer: on each turn, embed the user's message, retrieve the top-k relevant memories, and inject only those. The ledger structure already supports this — each entry is a self-contained chunk with metadata. I'd also add a "memory consolidation" pass that merges related facts periodically (e.g., multiple food-delivery complaints → single preference entry).
