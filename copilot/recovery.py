"""Small, bounded repairs that do not authorize or recalculate a financial result."""

import re
from time import sleep

FENCE = re.compile(r"\A\s*```(?:json)?\s*({[\s\S]*})\s*```\s*\Z", re.I)
STRINGS_OR_TRAILING_COMMA = re.compile(r'"(?:\\.|[^"\\])*"|,(?=\s*[}\]])')


def normalize_json(raw):
    if not isinstance(raw, str) or len(raw) > 18_000:
        return raw, ()
    notes = []
    if match := FENCE.fullmatch(raw):
        raw = match[1]
        notes.append("Removed surrounding JSON code fence.")
    fixed = STRINGS_OR_TRAILING_COMMA.sub(lambda match: "" if match[0] == "," else match[0], raw)
    if fixed != raw:
        notes.append("Removed trailing JSON punctuation outside quoted values.")
    return fixed, tuple(notes)


def recoverable_format(reason):
    return any(term in reason.lower() for term in (
        "one json object", "missing required response fields", "response format", "outside the approved schema",
        "unknown or malformed source", "cited a source outside", "disclosure for both",
    ))


def correction_prompt(prompt):
    first, separator, rest = prompt.partition("\n")
    return (first + " Your last answer could not be read or did not match the required source or response format. "
            "Return one JSON object with all required fields, the original case version, and exact approved source identifiers. "
            "Do not request a tool in this correction or alter any calculation or preview." + separator + rest)


def provider_completion(send, prompt, *, selected_model=None, fallback_model=None, attempts=None):
    """Retry one transient error, then try one authenticated alternate if configured."""
    choices = [selected_model, selected_model]
    if fallback_model and fallback_model != selected_model:
        choices.append(fallback_model)
    audit = attempts if attempts is not None else []
    last = None
    for index, choice in enumerate(choices):
        if index == 1:
            if not getattr(last, "retryable", False):
                continue
            delay = getattr(last, "retry_after", None)
            if delay is not None and delay > 2:
                raise last
            sleep(max(.35, delay or 0.))
        if index == 2 and not getattr(last, "alternate_ok", False):
            break
        try:
            result = send(prompt, **({"selected_model": choice} if choice else {}))
        except RuntimeError as error:
            if not hasattr(error, "retryable"):
                raise
            last = error
            audit.append({"requested_model": choice, "failure": str(error)})
            if not getattr(error, "retryable", False) and not getattr(error, "alternate_ok", False):
                raise
            continue
        audit.append({"requested_model": choice, "served_model": result[1]})
        return result
    raise last
