"""Interface languages (D035): English, Telugu and Hindi.

Texts live in three JSON catalogues with identical keys. The language is a plain preference cookie. A missing key falls
back to English (and a test fails if any key is missing), so a half-finished catalogue can never crash a page."""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Mapping
from functools import cache
from pathlib import Path

from markupsafe import Markup, escape

log = logging.getLogger("discern.i18n")

HERE = Path(__file__).resolve().parent
DEFAULT = "en"
COOKIE = "discern_lang"
# `speech` is the BCP-47 tag handed to the browser's speech engine.
LANGS: dict[str, dict[str, str]] = {
    "en": {"name": "English", "speech": "en-IN"},
    "te": {"name": "తెలుగు", "speech": "te-IN"},
    "hi": {"name": "हिन्दी", "speech": "hi-IN"},
}
PLACEHOLDER = re.compile(r"\{(\w+)\}")
LOCATED = re.compile(r"^CSV line (\d+)(?:, column (\w+))?\. (.+)$", re.DOTALL)


@cache
def catalog(lang: str) -> Mapping[str, str]:
    if lang not in LANGS:
        raise KeyError(lang)
    return json.loads((HERE / f"{lang}.json").read_text(encoding="utf-8"))


def normalise(code: str | None) -> str:
    return code if code in LANGS else DEFAULT


def pick(cookies: Mapping[str, str]) -> str:
    """The chosen language, from the cookie only (no guessing from browser headers)."""
    return normalise(cookies.get(COOKIE))


def translator(lang: str) -> Callable[..., str]:
    chosen, fallback = catalog(normalise(lang)), catalog(DEFAULT)

    def t(key: str, **values: object) -> str:
        """The text for `key`, safe to place in a page. Values are escaped unless they are already `Markup`, so a
        template can pass `<strong>name</strong>` built with autoescaping and a user name can never inject HTML."""
        text = chosen.get(key) or fallback.get(key)
        if text is None:
            log.warning("missing text key: %s", key)
            return key
        safe = escape(text)
        return Markup(PLACEHOLDER.sub(lambda m: str(escape(values[m.group(1)])) if m.group(1) in values else m.group(0), safe))

    t.has = lambda key: key in chosen or key in fallback            # type: ignore[attr-defined]
    t.opt = lambda key, default: chosen.get(key) or fallback.get(key) or default   # type: ignore[attr-defined]
    # Messages that the server writes in English (errors, notices) are translated by their English text.
    def x(english: str) -> str:
        located = LOCATED.match(english)          # "CSV line 3, column frs. <message>" from the upload checks
        if located:
            line, column, message = located.groups()
            head = t("x.csv_line_column", line=line, column=column) if column else t("x.csv_line", line=line)
            return f"{head} {chosen.get('x:' + message) or message}"
        return chosen.get("x:" + english) or english

    t.x = x                                                           # type: ignore[attr-defined]
    return t


def script_texts(lang: str) -> dict[str, str]:
    """The `js.*` keys, for the messages the page scripts write (sent to the page as JSON)."""
    chosen, fallback = catalog(normalise(lang)), catalog(DEFAULT)
    return {key[3:]: chosen.get(key) or fallback[key] for key in fallback if key.startswith("js.")}


def local_path(value: str | None, default: str = "/") -> str:
    """Only a local path may be followed after a language change (no scheme, host or backslash)."""
    if value and value.startswith("/") and not value.startswith("//") and "\\" not in value and len(value) < 300:
        return value
    return default
