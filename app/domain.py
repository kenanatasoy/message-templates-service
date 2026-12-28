"""Business-messaging template rules.

The rules are modelled on the kind of checks a business-messaging platform runs
before a template can be sent (placeholder numbering, length limits, category
specific restrictions). They are pure functions so they are easy to test and
easy for an agent to extend one rule at a time.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum

NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,511}$")
PLACEHOLDER_RE = re.compile(r"\{\{(\d+)\}\}")
URL_RE = re.compile(r"https?://", re.IGNORECASE)
LANGUAGE_RE = re.compile(r"^[a-z]{2}(_[A-Z]{2})?$")

MAX_BODY_CHARS = 1024
MAX_BUTTONS = 3
MAX_BUTTON_TEXT = 25


class Category(StrEnum):
    MARKETING = "MARKETING"
    UTILITY = "UTILITY"
    AUTHENTICATION = "AUTHENTICATION"


@dataclass(frozen=True)
class Template:
    name: str
    language: str
    category: Category
    body: str
    buttons: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Violation:
    rule: str
    message: str


def placeholders(body: str) -> list[int]:
    return [int(n) for n in PLACEHOLDER_RE.findall(body)]


def validate(t: Template) -> list[Violation]:
    """Return every rule the template breaks; an empty list means it is valid."""
    v: list[Violation] = []

    if not NAME_RE.match(t.name):
        v.append(Violation("name_format", "name must be lowercase snake_case, starting with a letter"))

    if not LANGUAGE_RE.match(t.language):
        v.append(Violation("language_format", "language must look like 'en' or 'en_US'"))

    body = t.body.strip()
    if not body:
        v.append(Violation("body_empty", "body must not be empty"))
    if len(t.body) > MAX_BODY_CHARS:
        v.append(Violation("body_too_long", f"body must be at most {MAX_BODY_CHARS} characters"))

    nums = placeholders(t.body)
    if nums:
        distinct = sorted(set(nums))
        if distinct != list(range(1, len(distinct) + 1)):
            v.append(Violation("placeholder_sequence", "placeholders must be numbered {{1}}, {{2}}, ... without gaps"))
        if PLACEHOLDER_RE.match(body) or re.search(r"\{\{\d+\}\}$", body):
            v.append(Violation("placeholder_edge", "body must not start or end with a placeholder"))
        if re.search(r"\{\{\d+\}\}\s*\{\{\d+\}\}", body):
            v.append(Violation("placeholder_adjacent", "placeholders must be separated by text"))
        words = len(PLACEHOLDER_RE.sub(" ", body).split())
        if words < 2 * len(nums):
            v.append(Violation("placeholder_density", "too many placeholders for the amount of text"))

    if len(t.buttons) > MAX_BUTTONS:
        v.append(Violation("too_many_buttons", f"at most {MAX_BUTTONS} buttons"))
    for b in t.buttons:
        if not b.strip() or len(b) > MAX_BUTTON_TEXT:
            v.append(Violation("button_text", f"button text must be 1-{MAX_BUTTON_TEXT} characters"))
    if len({b.strip().lower() for b in t.buttons}) != len(t.buttons):
        v.append(Violation("duplicate_buttons", "button texts must be unique"))

    if t.category is Category.AUTHENTICATION:
        if URL_RE.search(t.body):
            v.append(Violation("auth_no_urls", "authentication templates must not contain URLs"))
        if len(set(nums)) != 1:
            v.append(Violation("auth_one_code", "authentication templates need exactly one placeholder (the code)"))

    return v


class RenderError(ValueError):
    pass


def render(t: Template, params: list[str]) -> str:
    """Fill {{n}} placeholders with params[n-1]."""
    needed = len(set(placeholders(t.body)))
    if len(params) != needed:
        raise RenderError(f"template needs {needed} parameter(s), got {len(params)}")
    if any(not p.strip() for p in params):
        raise RenderError("parameters must not be empty")
    return PLACEHOLDER_RE.sub(lambda m: params[int(m.group(1)) - 1], t.body)
