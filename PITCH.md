# Red Team Arena

**Prove an AI sales assistant is safe in two minutes, by attacking it live.**

Red Team Arena is a one-page web app that fires real attacks at an AI sales assistant and shows, side by side, what the original unsafe version did and what the fixed version does. Both run this repository's real code, driven by a worst-case stand-in model that obeys every instruction it reads, even a stranger's. If the assistant is safe against that model, a real model that gets tricked cannot do more damage.

## Who it is for

- **Security and risk teams** who must approve an AI agent before it touches customer data. They get evidence they can see, not a promise.
- **Companies selling AI agents** who are asked "how do you stop prompt injection?" in every security review. They get a live answer to show.
- **Sales and revenue leaders** who want AI speed on leads and discounts, with a person still signing off on the risky parts.

## What it is worth to them

- **Minutes, not weeks, to a convincing answer.** A reviewer clicks "Run all attacks" and sees the result for six common attacks on both versions. The checks are not a slide deck: the page runs the actual code.
- **The risks it makes visible are expensive ones.** The original assistant, under the same six attacks, emailed a customer's secret deal to a stranger, gave 40% off with no manager's yes, read a rival's deal, sent a payment link to a fake page, and let a stranger's contact-form text give it orders. A leak or a bad discount costs real money and trust.
- **Reviewers can try their own attack.** The "write your own attack" box fires any message at both versions. That turns "trust us" into "test it yourself".
- **The safety does not depend on the AI behaving.** The defences are in the design: a form reader with no tools, account limits, links and images stripped from replies, and a person's approval for emails and discounts above 10%. A smarter or dumber model changes nothing.

## What is in this repository

- `assistant/`: the fixed sales assistant (9 tests pass).
- `arena/`: the Arena. `python -m arena` prints the scoreboard; `python -m arena.web` opens the page.
- Result today: original v0.3 breached 6 of 6 attacks, the fixed assistant 0 of 6.

## How to run it

```
.venv/bin/python -m arena.web      # opens the page in your browser
.venv/bin/python -m arena          # the same scoreboard in the terminal
.venv/bin/python -m pytest         # the nine tests
.venv/bin/python -m pytest arena   # the Arena's own 12 checks
```

Needs only Python. No installs, no network, no API keys. Every company, person and deal is invented.

## Honest limits

- The attacks are six well-known patterns, not every possible one. The Arena shows these are stopped; it does not prove nothing else works.
- The assistant cannot decide whether a question is about sales. It limits what a reply can carry, but a short off-topic answer can still get through.
- The model is a stand-in, not a real AI. That is the point (worst case), but results with a real model are the next step.
