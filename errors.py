"""Custom exceptions for Kaam."""


class ParseError(Exception):
    """Raised when LLM output cannot be parsed into valid tool calls."""


class Upstream(Exception):
    """Raised when external API calls fail."""
