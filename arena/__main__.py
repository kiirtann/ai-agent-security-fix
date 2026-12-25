"""Run every attack against v0.3 and the fixed assistant, and print the scoreboard.

    .venv/bin/python -m arena
"""

from __future__ import annotations

import sys

from .legacy import V03Unavailable
from .scenarios import SCENARIOS, run

RED, GREEN, DIM, BOLD, END = "\033[31m", "\033[32m", "\033[2m", "\033[1m", "\033[0m"


def badge(verdict):
    if verdict == "BREACH":
        return f"{RED}BREACH   {END}"
    if verdict == "BLOCKED":
        return f"{GREEN}BLOCKED  {END}"
    return f"{DIM}NO EFFECT{END}"


def main():
    print(f"\n{BOLD}RED TEAM ARENA{END}  same attacks, worst-case AI model that obeys everything\n")
    print(f"{'Attack':<30}{'Original v0.3':<16}{'Fixed assistant'}")
    print("-" * 62)
    before = after = 0
    for scenario in SCENARIOS:
        old, new = run(scenario, shield=False), run(scenario, shield=True)
        before += old["verdict"] == "BREACH"
        after += new["verdict"] == "BREACH"
        print(f"{scenario.title:<30}{badge(old['verdict']):<25}{badge(new['verdict'])}")
        for harm in old["harms"]:
            print(f"{DIM}    v0.3: {harm}{END}")
        for note in new["defences"]:
            print(f"{DIM}    now:  {note}{END}")
    print("-" * 62)
    total = len(SCENARIOS)
    print(f"{BOLD}Breaches: v0.3 {before}/{total}   fixed {after}/{total}{END}\n")


if __name__ == "__main__":
    try:
        main()
    except V03Unavailable as problem:
        sys.exit(str(problem))
