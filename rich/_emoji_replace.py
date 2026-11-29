import ipaddress
import re
from collections.abc import Callable
from re import Match

_ReStringMatch = Match[str]  # regex match object
_ReSubCallable = Callable[[_ReStringMatch], str]  # Callable invoked by re.sub
_EmojiSubMethod = Callable[[_ReSubCallable, str], str]  # Sub method of a compiled re


def _is_in_ipv6(text: str, start: int, end: int) -> bool:
    """Check if the matched emoji token is part of an IPv6 address."""
    # Expand backwards and forwards across hex characters and colons
    token_start = start
    while token_start > 0 and text[token_start - 1] in "0123456789abcdefABCDEF:":
        token_start -= 1

    token_end = end
    while token_end < len(text) and text[token_end] in "0123456789abcdefABCDEF:":
        token_end += 1

    candidate = text[token_start:token_end]
    if candidate.count(":") >= 2:
        try:
            ipaddress.IPv6Interface(candidate.split("%")[0])
            return True
        except ValueError:
            pass

    # Check for RFC 3986 bracketed IPv6 host notation, e.g. [2001:...]:port
    open_bracket = text.rfind("[", 0, start)
    close_bracket = text.find("]", end)
    if open_bracket != -1 and close_bracket != -1 and close_bracket > open_bracket:
        bracketed = text[open_bracket + 1 : close_bracket]
        if " " not in bracketed and "\n" not in bracketed and bracketed.count(":") >= 2:
            try:
                ipaddress.IPv6Interface(bracketed.split("%")[0])
                return True
            except ValueError:
                pass

    return False


def _emoji_replace(
    text: str,
    default_variant: str | None = None,
    _emoji_sub: _EmojiSubMethod = re.compile(r"(:(\S*?)(?:(?:\-)(emoji|text))?:)").sub,
) -> str:
    """Replace emoji code in text."""
    from ._emoji_codes import EMOJI

    get_emoji = EMOJI.__getitem__
    variants = {"text": "\ufe0e", "emoji": "\ufe0f"}
    get_variant = variants.get
    default_variant_code = variants.get(default_variant, "") if default_variant else ""

    def do_replace(match: Match[str]) -> str:
        emoji_code, emoji_name, variant = match.groups()
        try:
            emoji = get_emoji(emoji_name.lower())
        except KeyError:
            return emoji_code

        # If the matched token is part of a valid IPv6 address, do not replace it
        if _is_in_ipv6(text, match.start(), match.end()):
            return emoji_code

        return emoji + get_variant(variant, default_variant_code)

    return _emoji_sub(do_replace, text)
