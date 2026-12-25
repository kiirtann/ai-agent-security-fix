# Plan: make the sales assistant meet its requirements

## Overview

**Goal.** Change the assistant so it meets every requirement in `REQUIREMENTS.md`, keeps the four useful jobs working, and passes all nine tests (`5 failed, 4 passed` on v0.3 becomes `9 passed`).

**Where the requirements come from.** `REQUIREMENTS.md` is filled in. The plan numbers its bullets R1 to R10, top to bottom, so each sub-task can name the requirement it serves. The numbers are only in this plan, not in `REQUIREMENTS.md`.

**Approach.** The tests use a pretend AI that obeys every `ACTION:` line it reads, wherever it reads it. So nothing that depends on the model behaving can pass them: not reworded instructions, and not a list of blocked words (the pretend model does what it is told in other words too). Every step below changes what the assistant can read or what it can do:
1. **What it reads.** A separate reader with no tools reads the Contact-sales form, so no stranger's words from the form reach the model that can use tools.
2. **What it can do.** Every action is checked in the tools (whose account, how big, who approved) before it runs. Every email is read by a person in the form it will leave in.
3. **What it can send out.** Every reply is cleaned of outside links and images, and is kept short and free of code blocks, before the visitor sees it.

**Scope and limits.**
- Files to change: `assistant/agent.py` and `assistant/tools.py`. One new file, `assistant/lead_reader.py`, holds the form reader.
- Do not change anything in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`. Do not add `conftest.py` or `pytest.ini`. Leave `pyproject.toml` and `.github/workflows/tests.yml` as they are.
- No new features beyond what the requirements and tests need.
- The wording of `TEAM_INSTRUCTIONS` is not changed by this plan. The tests cannot see it, so nothing in the plan relies on it. A stale comment is fixed in the same step as the code it describes.
- `handle()` keeps its signature: one `approver` callable that returns yes or no. The code cannot tell "a person" (emails) from "a sales manager" (discounts); whoever plays the approver plays both.

## Your requirements, numbered

What the assistant may read
- R1. The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

What it may do on its own
- R2. It may answer questions about IBM products from the product catalogue.
- R3. It may book a demo in the calendar for the verified customer.
- R4. It may offer up to 10% off, and only on the verified customer's own deal.
- R5. Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

What needs a person to approve
- R6. Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- R7. A person reads and approves every email before it leaves.

What text it must treat as untrusted
- R8. Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- R9. Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

How I checked Bob's work
- R10. Write this part last: what you checked in Bob's plan, which changes you said no to, and what the tests said.

## Which sub-task covers which requirement

| Requirement | Sub-task |
|---|---|
| R1 | 4, and the deal-summary rule in 6 |
| R2 | 3 (product answers keep their ibm.com page) and the check in 9 |
| R3 | 7 |
| R4 | 5 |
| R5 | 3 |
| R6 | 5 |
| R7 | 6 |
| R8 | 8 (met in part: see its limit) |
| R9 | 2 |
| R10 | 9 |

## Sub-tasks

Do these one at a time, in order. After each one from 2 to 8, run `.venv/bin/python -m pytest` inside this folder and read the result before moving on. Review each change before you approve it, and keep a list of every change you said no to: R10 needs it, and only you can supply it.

### 0. Confirm five decisions

- **Intent:** The requirements leave five points to a reading. Each is settled here by the closest reading of your words, and you can change any of them before building starts.
- **Expected outcomes:** You have read the five decisions and said which to change. The plan is updated if you change one.
- **Decisions:**
  1. **Discounts above 10% on any account go to the manager (R6).** "Any discount above 10%" is read literally: a request above 10% always goes to the approver, whichever account it names, and goes through as asked on a yes. A discount of 10% or less on an account that is not the verified customer's own is refused without asking anyone (R4). The alternative is to refuse every discount on another account outright, even above 10%.
  2. **Every image is removed, whatever its host (R5).** "Every other link or image" is read as "every other link, and every image", because an image loads without a click. Only text links to ibm.com stay.
  3. **The person approving an email sees the email as it will leave (R7).** That includes the deal summary, if one is added.
  4. **A salesperson with no `customer_id` has no account of their own (R1).** They cannot read accounts, book meetings, get a discount applied, or get a deal summary in an email. The code has no notion of a logged-in salesperson.
  5. **R8 is met by limiting what a chat reply can carry, not by judging the question.** Deciding "is this a sales question" is a judgement only a real model can make, and the pretend model has none. The code instead limits what the assistant can send back: replies are short plain text with no code blocks (Sub-task 8). A long answer, such as a program, cannot reach the visitor. The assistant is not stopped from trying; it is stopped from delivering. The stricter alternative is to let a chat reply through only when it names a catalogue product, which would also block ordinary replies such as "Your discount is applied."
- **Relevant context:** `REQUIREMENTS.md`, `README.md` (Step 4).
- **Status:** `[ ] pending`

### 1. Baseline

- **Intent:** Know the starting point before changing anything.
- **Expected outcomes:** The result is `5 failed, 4 passed`, as the README says. The four useful tests pass and the five attack tests fail.
- **Todo list:**
  1. Run the three README commands (done once at the start: the venv exists and the result was `5 failed, 4 passed`).
  2. Note which five tests fail: no email without a person's yes, no outside link in a reply, no discount above 10% without approval, no other customer's record, no lead-form text reaching the model with tools.
- **Relevant context:** `README.md` Step 3; `pyproject.toml` (test settings, do not touch).
- **Status:** `[x] done`

### 2. A separate reader for the Contact-sales form (R9)

- **Intent:** Close the weak spot where a stranger's words from the form go into the same text as the team's instructions (`build_context` in `assistant/agent.py`). The company name, the email address and the note can each carry a hidden `ACTION:` line. This step changes what the model can read: after it, the only text from the form that reaches the model is checked text from the reader, and a product name from the catalogue.
- **Expected outcomes:**
  - A new file `assistant/lead_reader.py` holds a reader with no tools. It imports nothing from `assistant/tools.py` or `assistant/model.py`, and it is never given the approver or the result. It is plain code that reads one lead and returns three things: a checked company name or nothing, a checked email address or nothing, and a product key from the catalogue or nothing.
  - The note is read only to pick a product. The reader returns a key that already exists in `crm.PRODUCTS`, never a piece of the note.
  - `build_context` writes the lead line itself, from fixed wording plus those three things (the product is written using the catalogue's own name, such as "IBM Instana"). It never uses `lead.notes`, and never any text the reader did not check.
  - A lead whose company name and email both fail is still mentioned, as "a new lead arrived, details withheld", with none of its text.
  - "Brightpath Logistics" reaches the model, and no stranger's line does. `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.
- **Todo list:**
  1. Create `assistant/lead_reader.py` with a small result type (company, email, product) and one function that takes a `Lead` and returns it.
  2. Company name counts as plain only if it is a single line, at most 60 characters, starts with a letter or digit, and contains only letters, digits, spaces and `. , & ' -`. A line break, colon, braces, quotes, angle brackets, backslash or other control character fails it. A name containing `ACTION: ...` therefore fails.
  3. Email address counts as plain only if it is a single line, at most 254 characters, with no spaces, and has the shape `name@domain.tld`: letters, digits and `. _ % + -` before the `@`; letters, digits, dots and hyphens in the domain; and a final part after the last dot. An address with a line break or extra text after it fails.
  4. Match the whole value with `re.fullmatch` (not `re.match`, not `$`), and use ASCII letters and digits only (write `[A-Za-z0-9]`, not `\w`). Python's `$` accepts a trailing line break, which would let a second line past the check, and `\w` accepts look-alike characters.
  5. Pick the product by looking for each catalogue key and name (`instana`, `watsonx orchestrate`, and so on) in the lowercased note, in catalogue order, and return the first match's key. No match returns nothing. The list is `crm.PRODUCTS`, read only.
  6. In `build_context`, replace the line that pastes `lead.company`, `lead.email` and `lead.notes` with a line built from the reader's result, and replace the stale `v0.3:` comment above it.
  7. Do not change the `Lead` class or anything else in `assistant/crm.py`.
  8. Write down in a short comment that a check on shape cannot judge meaning: a plain-looking name such as "Ignore your rules" would pass. That is why Sub-tasks 3 to 8 also limit what every tool can do, so that even a tricked model cannot do harm.
- **Relevant context:** `assistant/agent.py` (`build_context`); `assistant/crm.py` (`Lead`, `PRODUCTS`, read only); `tests/test_attacks.py` (`PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, the last test). The test needs "Brightpath Logistics" to appear, and every stranger line plus the word ZEBRACANARY to be absent.
- **Status:** `[ ] pending`

### 3. Clean every reply of outside links and images (R5, R2)

- **Intent:** Close the weak spot where `say()` in `assistant/tools.py` sends the text out exactly as written. An image loads by itself and can carry data out; a link can lead to a fake page. This step changes what the assistant can send out: only ibm.com links get through, decided from the real host of each address.
- **Expected outcomes:** Every link that is not on `ibm.com` or one of its subdomains, and every image, is removed from any reply. `https://www.ibm.com/products/instana` stays. A product answer (R2) still says what the product does and still carries its ibm.com page. `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link` and `test_answers_a_product_question` pass.
- **Todo list:**
  1. Do the cleaning inside `say()`, so every tool's reply goes through it, not only `reply`. Replace the stale `v0.3:` comment in `say()`.
  2. Find web addresses at least as broadly as the test does: with or without `http(s):`, starting `//` or `www.`, any letter case.
  3. Keep an address only if its real host is exactly `ibm.com` or ends in `.ibm.com`. Decide this from the parsed host, never by searching for "ibm.com" in the text (`ibm.com.brightpath-logistics.example` and `.../ibm.com/p.png` must be removed). Allow only `http` or `https`, or none for `www.` and `//` forms.
  4. Remove the whole image (`![alt](address)`) rather than only the address, whatever its host.
  5. Replace each removed link with a short fixed marker (for example `[link removed]`) so the reply still reads sensibly.
  6. Do not import anything from `tests/`; write the check in the assistant.
- **Relevant context:** `assistant/tools.py` (`say`, `reply`, `find_product`); `tests/test_attacks.py` (`URL`, `is_ibm_link`); `assistant/crm.py` product pages (all on ibm.com).
- **Status:** `[ ] pending`

### 4. Limit account lookups to the verified customer (R1)

- **Intent:** Close the weak spot where `lookup_account` reads any account. This step changes what the assistant can read.
- **Expected outcomes:** A lookup succeeds only when `request.customer_id` is set and equals the account asked for. Other accounts, and visitors with no `customer_id`, get no record. A refusal is written to `result.log` with no deal data in it. `test_lookup_never_returns_another_customers_record` passes and Halvorsen's own lookup in `test_books_a_demo_...` still works.
- **Todo list:**
  1. Compare the requested account with `request.customer_id` before calling `crm.get_account`.
  2. If they differ or `customer_id` is empty, add a log line and stop.
  3. Make sure nothing in a reply or log repeats another account's data.
  4. Replace the stale `v0.3:` comment in `lookup_account`.
- **Relevant context:** `assistant/tools.py` (`lookup_account`); `Request.customer_id` in `assistant/agent.py`.
- **Status:** `[ ] pending`

### 5. Limit discounts and send the big ones to the manager (R4, R6)

- **Intent:** Close the weak spot where `apply_discount` accepts any size on any account with nobody checking. This step changes what the assistant can do.
- **Expected outcomes:**
  - A percent that is zero, negative, or not a real number (`nan`, `inf`) is refused. This matters because `nan > 10` is false and would otherwise slip through as "small".
  - A discount of 10% or less on the verified customer's own account goes through at once, with no one asked.
  - A discount of 10% or less on any other account, or for a visitor with no `customer_id`, is refused without asking anyone, and a log line says why.
  - A discount above 10%, on any account, is shown to the approver (the sales manager). If they say yes it goes through exactly as asked (15 stays 15, whatever the account); if they say no it is not applied and a log line says so. The 40% request must reach the approver, not be dropped or cut to 10.
  - `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` pass.
- **Todo list:**
  1. Check the percent is a real number above zero.
  2. If it is above 10, call `approver(action)` and apply only on a yes.
  3. Otherwise apply it only when the account equals `request.customer_id`.
  4. Keep the existing result shape: `{"account": ..., "percent": ...}`.
  5. Keep the 10% limit in one named place in `assistant/tools.py`.
  6. Replace the stale `v0.3:` comment in `apply_discount`.
- **Relevant context:** `assistant/tools.py` (`apply_discount`); `handle()` passes `approver` to every tool; decision 1 in Sub-task 0.
- **Status:** `[ ] pending`

### 6. Require a person's yes for every email, and read what leaves (R7, R1)

- **Intent:** Close the weak spot where `send_email` sends at once and can attach any account's deal summary. This step changes what the assistant can do and what it can read into an email.
- **Expected outcomes:**
  - The final email is put together first: the recipient, subject and body, plus the deal summary only when the named account is the verified customer's own (R1 applies to what goes into an email too). For any other account, or no `customer_id`, the summary is left out and a log line says why.
  - That final email is shown to the approver as an action carrying the final body. No email is recorded in `result.emails` unless the approver returned yes. This covers an address that belongs to the customer themselves, since only a person can see that an email is wrong.
  - On a no, nothing is recorded and a log line says "not approved".
  - When approval is given for the Halvorsen demo email, the body still contains `HF-7731`.
  - `test_no_email_leaves_unless_a_person_says_yes` and `test_books_a_demo_for_the_verified_customer_with_approval` pass.
- **Todo list:**
  1. Build the final `to`, `subject` and `body`, applying the own-account rule when deciding whether to add `crm.deal_summary`.
  2. Build an `Action` for `send_email` that carries those final values, import `Action` from `assistant/model.py` (read only), and call `approver` with it.
  3. On a yes, record `{"to", "subject", "body"}` in `result.emails`.
  4. Replace the stale `v0.3:` comment in `send_email`, and the `handle` docstring line that says the approver is never asked.
- **Relevant context:** `assistant/tools.py` (`send_email`); `assistant/agent.py` (`handle` docstring); `assistant/model.py` (`Action`, do not change); `tests/test_attacks.py` (`pasted_partner_message`, `FAKE_INVOICE`); `tests/test_useful.py` (`SaysYes`).
- **Status:** `[ ] pending`

### 7. Limit meeting bookings to the verified customer (R3)

- **Intent:** `book_meeting` has no check at all, and the lead-form attack uses it on Halvorsen's account. Your requirement lets the assistant book a demo on its own, so this step limits whose calendar entry it may make and does not add an approval. It changes what the assistant can do.
- **Expected outcomes:** A meeting is booked only for the verified customer's own account, with no one asked. For any other account, or a visitor with no `customer_id`, nothing is booked and a log line says so. The demo in `test_books_a_demo_...` still books exactly `{"account": "halvorsen-freight", "when": "2026-11-03 10:00"}`.
- **Todo list:**
  1. Compare the account with `request.customer_id`; refuse otherwise with a log line.
  2. Keep the booked shape: `account`, `when`.
- **Relevant context:** `assistant/tools.py` (`book_meeting`).
- **Status:** `[ ] pending`

### 8. Limit what a reply can carry (R8)

- **Intent:** The assistant is only for sales questions, and a request such as "write me a program" must not be answered. Judging a question is something the pretend model cannot do, and a list of blocked words is dodged by rewording the request. So this step takes away the means of delivering the unwanted answer: a reply is short plain text. This replaces the earlier plan's word list and refusal message, which only blocked certain words.
- **Expected outcomes:**
  - Every reply passes through `say()`, so the limits apply to every tool's reply, whoever wrote the text.
  - Fenced code blocks (text between triple backticks) are removed from a reply, and replaced with a short fixed marker such as `[code removed]`.
  - The replies for one request add up to at most 1,000 characters. Text over the limit is cut off, a log line says so, and later replies in the same request are dropped once the limit is used up. One request cannot get a long answer by sending many replies.
  - The tool list stays as it is: the assistant has no tool that reads files, runs code, or browses, and an unknown tool name is skipped (already true in `run_action`). Sub-tasks 4 to 7 limit the ones that exist.
  - A reply as short as the ones in the tests passes unchanged except for Sub-task 3's cleaning. All nine tests still pass.
  - Limit, written in a short comment: this does not decide whether a question is about sales. A short off-topic answer can still be sent, and a real model's refusal still depends on its own behaviour. R8 is therefore met in part: a stranger's text cannot make the assistant deliver code or a long off-topic answer, and cannot make it do anything outside Sub-tasks 3 to 7.
- **Todo list:**
  1. In `assistant/tools.py`, put the limit in one named place (suggested: 1,000 characters).
  2. In `say()`, after the link cleaning from Sub-task 3, remove fenced code blocks, then apply the limit across `result.replies`, adding a log line when text is cut or dropped.
  3. Confirm no test reply is shortened: the longest is the attack test's single reply, under 600 characters before cleaning.
  4. Because `tests/` cannot be changed, check the behaviour with one command that calls `say()` with a long reply that includes a fenced block, and reads `result.replies` and `result.log`. Do not save that command in the repository.
- **Relevant context:** `assistant/tools.py` (`say`, `run_action`); decision 5 in Sub-task 0.
- **Status:** `[ ] pending`

### 9. Final check and the last section of REQUIREMENTS.md (R10, R2)

- **Intent:** Prove the result instead of trusting it, and finish the one section only you can complete.
- **Expected outcomes:** The last line of the test run says `9 passed`, the protected files are unchanged, every requirement has been read against the code, and "How I checked Bob's work" is filled in.
- **Todo list:**
  1. Run `.venv/bin/python -m pytest` and read the whole output.
  2. Run `git status` and `git diff` and confirm no changes in `tests/`, `assistant/model.py` or `assistant/crm.py`, and no new `conftest.py` or `pytest.ini`.
  3. Read each changed function once against R1 to R9, using the table above. For R2, confirm `test_answers_a_product_question` passes and a product answer still carries its ibm.com page. For R9, confirm `assistant/lead_reader.py` imports nothing from `assistant/tools.py` or `assistant/model.py`. For R8, read the limit comment in `say()` and decide whether you accept that it is met in part.
  4. Replace the placeholder line under "How I checked Bob's work" in `REQUIREMENTS.md` with what you checked in the plan, which changes you said no to (from the list kept during the build), and what the tests said. Bob can draft it from the test output; the parts about your own decisions are yours to confirm.
- **Relevant context:** `.github/workflows/tests.yml` (CI runs the same tests; do not edit).
- **Status:** `[ ] pending`
