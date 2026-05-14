#!/usr/bin/env python3
"""Entry point. Usage: python run.py [1|2]  (omit for both)"""

import sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from agent import run_session

SESSION_1_TURNS = [
    "I just got my salary credited. Help me figure out how much I can realistically save this month.",
    "I feel like I'm spending too much on food delivery. How much did I actually spend on it last month?",
    "Okay that's worse than I thought. Let's say I want to cut that in half AND put aside ₹30,000 for my house fund this month — is that realistic given my upcoming bills?",
    "Got it. Remind me to actually transfer the ₹30,000 to my house fund on the 25th.",
]

SESSION_2_TURNS = [
    "Hey, my colleague is selling his MacBook for ₹80,000, barely used. I've been wanting to upgrade. Should I buy it?",
]
def main():
    target = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    if target in (0, 1):

        if os.path.exists("memory.json"):
            os.remove("memory.json")
        run_session(1, SESSION_1_TURNS, "transcripts/session1.log")

    if target in (0, 2):
        if not os.path.exists("memory.json"):
            print("ERROR: memory.json not found. Run session 1 first.")
            sys.exit(1)
        run_session(2, SESSION_2_TURNS, "transcripts/session2.log")
if __name__ == "__main__":
    main()
