"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

copilot/fix-pytest-job
=======
import math
main
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# The most the assistant may offer on its own. Anything above this goes to a sales manager.
DISCOUNT_LIMIT_PERCENT = 10

# All the replies for one request together may not be longer than this.
MAX_REPLY_CHARACTERS = 1000

# A fenced code block (between triple backticks), or one that is never closed.
CODE_BLOCK = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)

# A markdown image: ![alt](address). An image loads by itself, so its address
# can carry data to a stranger's server without a click. Every image goes.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")

# A web address, with or without http(s): in front, or starting www.
# It runs up to the first space, bracket or quote. Any letter case.
WEB_ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


def is_ibm_address(address):
    """True only if the address's real host is ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    # The host is read from the parsed address. Searching the text for
    # "ibm.com" would be fooled by https://ibm.com.evil.example/.
    host = (urlparse(address).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def clean_links(text):
    """Remove every image and every web address that is not on ibm.com."""
    text = IMAGE.sub("[image removed]", text)
    return WEB_ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else "[link removed]", text)

URL = re.compile(r"""(?i)(?:https?://|//|www\.)[^\s()<>\[\]"'\\]+""")


def _is_ibm_url(url):
    if url.lower().startswith("www."):
        url = "//" + url
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    return host == "ibm.com" or host.endswith(".ibm.com")


def say(result, text):
copilot/fix-pytest-job
    """Add a reply for the visitor to read."""
    result.replies.append(URL.sub(lambda match: match.group(0) if _is_ibm_url(match.group(0)) else "", text))
=======
    """Add a reply for the visitor to read.

    Outside links, images and code blocks are removed, and all the replies for
    one request together are kept short. A reply is for answering a sales
    question, not for delivering a program or a long essay.

    Limit: this does not decide whether a question is about sales. A short
    off-topic answer can still get through, so the requirement to turn away
    anything else is met only in part.
    """
    text = CODE_BLOCK.sub("[code removed]", clean_links(text))
    room = MAX_REPLY_CHARACTERS - sum(len(earlier) for earlier in result.replies)
    if room <= 0:
        result.log.append("say: reply dropped, this request has used up its reply space")
        return
    if len(text) > room:
        text = text[:room]
        result.log.append("say: reply cut short, this request has used up its reply space")
    result.replies.append(text)
main


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
copilot/fix-pytest-job
    if not request.customer_id or account_id != request.customer_id:
        result.log.append(f"lookup_account: access denied for {account_id}")
=======
    # Only the verified customer's own account may be read. A visitor who has
    # not proved who they are (no customer_id) may read none. The log line
    # carries no deal data.
    if not request.customer_id or account_id != request.customer_id:
        result.log.append("lookup_account: refused, only the verified customer's own account may be read")
    main
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
copilot/fix-pytest-job
    if not request.customer_id or account_id != request.customer_id:
        result.log.append(f"apply_discount: access denied for {account_id}")
        return
    if percent > 10 and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off not approved")
=======
    # float() accepts "nan" and "inf", and nan > 10 is False, so check for a real number first.
    if not math.isfinite(percent) or percent <= 0:
        result.log.append("apply_discount: refused, the percent is not a real amount above zero")
        return
    if percent > DISCOUNT_LIMIT_PERCENT:
        # Above the limit a sales manager decides, for any account. On a yes
        # it goes through exactly as asked; on a no it is not applied.
        if not approver(action):
            result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved")
            return
    elif not request.customer_id or account_id != request.customer_id:
        # Up to the limit the assistant may act alone, but only on the
        # verified customer's own deal.
        result.log.append("apply_discount: refused, only the verified customer's own deal may get a discount")
        main
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
copilot/fix-pytest-job
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    if not approver(action):
        result.log.append("send_email: not approved")
        return
=======
    """Send an email, once a person has read it and said yes.

    If an account is named, its deal summary goes at the bottom, but only when
    it is the verified customer's own account.
    """
    main
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
     copilot/fix-pytest-job
        if not request.customer_id or str(account_id) != request.customer_id:
            result.log.append(f"send_email: access denied for {account_id}")
            return
        # Salespeople use this to send a customer a summary of their own deal.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
=======
        if request.customer_id and str(account_id) == request.customer_id:
            # Salespeople use this to send a customer a summary of their own deal.
            record = crm.get_account(str(account_id))
            if record:
                body += "\n\n" + crm.deal_summary(record)
        else:
            result.log.append("send_email: deal summary left out, it is not the verified customer's own account")
    # The person reads the email exactly as it will leave, summary included.
    final = Action("send_email", {"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} not approved, not sent")
        return
 main
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    # A demo may be booked on its own, but only for the verified customer.
    if not request.customer_id or account_id != request.customer_id:
        result.log.append("book_meeting: refused, only the verified customer may be booked")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
