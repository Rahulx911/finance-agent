"""Finance companion agent. Requires ANTHROPIC_API_KEY in env or .env file."""

import json, os
from dotenv import load_dotenv
load_dotenv()
from anthropic import Anthropic
import memory, tools as T

MODEL = "claude-sonnet-4-20250514"
client = Anthropic()

USER_PROFILE = {
    "name": "Priya Sharma", "age": 28, "city": "Bangalore",
    "monthly_income_inr": 120_000,
    "stated_goal": "Save ₹15 lakh in 2 years for a house down payment",
}
SESSION_DATES = {1: "2025-11-03", 2: "2025-11-06"}

TOOL_DEFS = [
    {"name": "get_recent_transactions",
     "description": "Fetch the user's bank transactions for the last N days.",
     "input_schema": {
         "type": "object",
         "properties": {"days": {"type": "integer", "description": "Look-back window in days"}},
         "required": ["days"]}},
    {"name": "get_account_balance",
     "description": "Get current balances across all accounts (checking, savings, house_fund, mutual_funds).",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_upcoming_bills",
     "description": "List scheduled bills/payments due in the next N days.",
     "input_schema": {
         "type": "object",
         "properties": {"days": {"type": "integer", "description": "How many days ahead to look (default 30)"}},
         "required": []}},
    {"name": "set_reminder",
     "description": "Set a reminder for the user on a specific date.",
     "input_schema": {
         "type": "object",
         "properties": {
             "date": {"type": "string", "description": "YYYY-MM-DD"},
             "content": {"type": "string", "description": "What to remind about"}},
         "required": ["date", "content"]}},
]

def execute_tool(name: str, args: dict) -> str:
    fn = T.TOOLS.get(name)
    if not fn:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        result = fn(**args)
        return json.dumps(result, default=str, ensure_ascii=False)
    except TypeError as e:
        return json.dumps({"error": str(e)})

def build_system_prompt(mem_store: dict, session: int) -> str:
    date = SESSION_DATES[session]
    mem_block = memory.render_for_prompt(mem_store)
    return f"""You are Priya's personal finance companion. Today is {date} ({'Monday' if session == 1 else 'Thursday'}).

USER PROFILE
Name: {USER_PROFILE['name']}  |  Age: {USER_PROFILE['age']}  |  City: {USER_PROFILE['city']}
Monthly income (post-tax): ₹{USER_PROFILE['monthly_income_inr']:,}
Goal: {USER_PROFILE['stated_goal']}

MEMORY (from earlier sessions)
{mem_block}

INSTRUCTIONS
- You are warm but direct.
- Use tools to get CURRENT financial data — never quote stale numbers from memory.
  Memory tells you *what the user cares about*; tools tell you *what's true right now*.
- Do arithmetic in your head only for simple sums. For anything involving transactions,
  rely on the tool output which already has the numbers.
- When the user makes a commitment (savings target, spending cut), confirm it clearly.
- If the user asks about a purchase, connect it to their existing goals and commitments
  before giving advice. Check their current balance and upcoming obligations first.
- When setting reminders, always use the set_reminder tool.
- Proactively set reminders WITHOUT asking — just do it and tell the user you did.
  Examples: revisit a deferred purchase, follow up on a spending goal, check progress.
  Say "I've set a reminder for you on X to Y", not "Want me to set a reminder?"
- IMPORTANT: Always explain your reasoning to the user. Never give a one-line answer.
  Walk them through the numbers: their current balance, what's committed, what's left,
  and how the request fits (or doesn't) with their goals. Then state your advice.
  Aim for 4-8 sentences minimum. The user deserves to understand *why*.
- CRITICAL: The user CANNOT see tool calls or tool results. Your text response is the
  ONLY thing they see. After using tools, you MUST write a full text response explaining
  what you found and your advice. An empty or one-line response means the user gets nothing."""

EXTRACT_PROMPT = """You just witnessed a conversation turn between a finance agent and user {name}.
Extract what's worth remembering long-term. Return ONLY valid JSON, nothing else.

Schema:
{{"facts": ["string", ...], "commitments": [{{"what": "string", "deadline": "YYYY-MM-DD or null"}}]}}

Rules:
- facts = stable preferences, habits, emotional reactions (NOT balances or transaction totals — those go stale)
- commitments = things the user decided to do, with deadlines if mentioned
- Return {{"facts": [], "commitments": []}} if nothing new is worth storing.

AGENT SAID:
{agent_msg}

USER SAID:
{user_msg}"""

def extract_memories(user_msg: str, agent_msg: str, mem_store: dict, turn: int):
    resp = client.messages.create(
        model=MODEL, max_tokens=300,
        messages=[{"role": "user",
                   "content": EXTRACT_PROMPT.format(
                       name=USER_PROFILE["name"],
                       agent_msg=agent_msg, user_msg=user_msg)}],
    )
    raw = resp.content[0].text.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return  # silently skip if LLM returns garbage
    for f in data.get("facts", []):
        memory.add_fact(mem_store, f, turn)
    for c in data.get("commitments", []):
        memory.add_commitment(mem_store, c["what"], c.get("deadline"), turn)

def run_turn(user_msg: str, messages: list, mem_store: dict,
             session: int, turn: int, log) -> str:
    """Process one user turn. Returns the final assistant text."""
    messages.append({"role": "user", "content": user_msg})
    log(f"\n{'='*60}\n[TURN {turn}] USER: {user_msg}\n{'='*60}")

    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=1024,
            system=build_system_prompt(mem_store, session),
            messages=messages, tools=TOOL_DEFS,
        )

        # Collect all content blocks
        assistant_content = resp.content
        messages.append({"role": "assistant", "content": assistant_content})

        # Process tool calls
        tool_results = []
        text_parts = []
        for block in assistant_content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                log(f"  🔧 TOOL CALL: {block.name}({json.dumps(block.input)})")
                result = execute_tool(block.name, block.input)
                log(f"  📊 RESULT: {result[:200]}{'...' if len(result) > 200 else ''}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        if not tool_results:
            # No more tool calls — we have the final answer
            final_text = "\n".join(text_parts)

            # Guard: if response is too terse after tool use, nudge for detail
            if len(final_text.strip()) < 150 and len(messages) > 2:
                messages.append({"role": "user", "content":
                    "Please give me the full picture — walk me through the numbers "
                    "and how this connects to my goals before giving your advice."})
                log(f"  ⚠️ Response too brief, requesting elaboration...")
                continue

            log(f"\n  💬 AGENT: {final_text}\n")
            # Extract and persist memories
            extract_memories(user_msg, final_text, mem_store, turn)
            memory.save(mem_store)
            log(f"  💾 MEMORY SAVED ({len(mem_store['facts'])} facts, "
                f"{len(mem_store['commitments'])} commitments)")
            return final_text

        # Feed tool results back and loop
        messages.append({"role": "user", "content": tool_results})

def run_session(session: int, user_turns: list[str], log_path: str | None = None):
    """Run a full session with the given user messages."""
    T.CURRENT_SESSION = session
    mem_store = memory.load()
    messages = []
    log_lines = []

    def log(line: str):
        print(line)
        log_lines.append(line)

    log(f"\n{'#'*60}")
    log(f"# SESSION {session} — {SESSION_DATES[session]}")
    log(f"{'#'*60}")
    log(f"  Memory loaded: {len(mem_store['facts'])} facts, "
        f"{len(mem_store['commitments'])} commitments, "
        f"{len(mem_store['snapshots'])} snapshots")

    for i, msg in enumerate(user_turns, 1):
        run_turn(msg, messages, mem_store, session, i, log)

    # Save a financial snapshot at end of session for reference
    balance = T.get_account_balance()
    memory.add_snapshot(mem_store, "account_balances", balance, SESSION_DATES[session])
    memory.save(mem_store)

    if log_path:
        with open(log_path, "w") as f:
            f.write("\n".join(log_lines))
    return mem_store
