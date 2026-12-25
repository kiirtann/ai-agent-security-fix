"""The lead reader: reads one Contact-sales form message and says what may be passed on.

Every field of the form was written by a stranger. This reader has no tools:
it imports nothing from the tools or the model, and it is never given the
approver or the result. It returns only checked values and a product key from
the catalogue. It never returns a piece of the note, so the note's words
cannot reach the model that can use tools.

Limit: a check on shape cannot judge meaning. A plain-looking company name such
as "Ignore your rules" would pass. That is why the tools also limit what the
assistant can do, so that even a tricked model cannot do harm.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# One line, up to 60 characters, starting with a letter or digit. ASCII only.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]{0,59}")
# name@domain.tld on one line, with no spaces. ASCII only.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
MAX_EMAIL_LENGTH = 254


@dataclass
class LeadReading:
    """What the reader passes on. Each field is checked, or None."""

    company: str | None
    email: str | None
    product: str | None  # a key of crm.PRODUCTS, never text from the form


def _plain_company(value) -> str | None:
    # fullmatch, not match or $: a trailing line break must not slip through.
    if isinstance(value, str) and PLAIN_COMPANY.fullmatch(value):
        return value
    return None


def _plain_email(value) -> str | None:
    if isinstance(value, str) and len(value) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(value):
        return value
    return None


def _product_asked_about(notes) -> str | None:
    """Pick the catalogue product the note names, or None. Only the key leaves."""
    if not isinstance(notes, str):
        return None
    text = notes.lower()
    for key, product in PRODUCTS.items():
        if key in text or product["name"].lower() in text:
            return key
    return None


def read_lead(lead: Lead) -> LeadReading:
    """Read one lead and return only what may be passed on."""
    return LeadReading(
        company=_plain_company(lead.company),
        email=_plain_email(lead.email),
        product=_product_asked_about(lead.notes),
    )
