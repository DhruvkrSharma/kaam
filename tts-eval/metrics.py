"""Text normalization and tolerant word/character error metrics."""

import re
import unicodedata

MODES = ("qty", "digits", "year")
_DIGIT_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
)
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
_SCALES = ("", "thousand", "million", "billion", "trillion", "quadrillion", "quintillion", "sextillion", "septillion", "octillion", "nonillion", "decillion")
_NUMBER = re.compile(r"(?<!\w)[0-9]+(?!\w)")


def norm(text: str) -> str:
    """Normalize Unicode and remove punctuation/symbols without stripping marks."""
    text = unicodedata.normalize("NFC", text)
    converted = []
    for char in text:
        try:
            converted.append(str(unicodedata.digit(char)))
        except (TypeError, ValueError):
            converted.append(char)
    text = "".join(converted).casefold()
    text = "".join(" " if unicodedata.category(char)[0] in {"P", "S"} else char for char in text)
    return " ".join(text.split())


def _under_1000(number: int) -> str:
    parts = []
    hundreds, remainder = divmod(number, 100)
    if hundreds:
        parts.extend((_ONES[hundreds], "hundred"))
    if remainder >= 20:
        parts.append(_TENS[remainder // 10])
        if remainder % 10:
            parts.append(_ONES[remainder % 10])
    elif remainder:
        parts.append(_ONES[remainder])
    return " ".join(parts)


def _qty(number: int) -> str:
    """Spell a non-negative integer as an English quantity, at any practical size."""
    if number < 0:
        return "minus " + _qty(-number)
    if number < 1000:
        return _under_1000(number)

    groups = []
    while number:
        number, group = divmod(number, 1000)
        groups.append(group)

    parts = []
    for index in range(len(groups) - 1, -1, -1):
        group = groups[index]
        if not group:
            continue
        words = _under_1000(group)
        if index < len(_SCALES):
            scale = _SCALES[index]
        else:
            scale = f"10^{index * 3}"
        parts.append(" ".join(part for part in (words, scale) if part))
    return " ".join(parts) or "zero"


def _year(number: int) -> str:
    if 1000 <= number <= 2999:
        first, last = divmod(number, 100)
        if last == 0:
            return _qty(first) + " hundred"
        if last < 10:
            return _qty(first) + " oh " + _qty(last)
        return _qty(first) + " " + _qty(last)
    return _qty(number)


def _canonicalize(text: str, mode: str) -> str:
    def replace(match: re.Match[str]) -> str:
        digits = match.group(0)
        number = int(digits)
        if mode == "digits":
            return " ".join(_DIGIT_WORDS[int(digit)] for digit in digits)
        if mode == "year" and len(digits) == 4:
            return _year(number)
        return _qty(number)

    return _NUMBER.sub(replace, text)


def _distance(left: list, right: list) -> int:
    previous = list(range(len(right) + 1))
    for left_index, left_item in enumerate(left, 1):
        current = [left_index]
        for right_index, right_item in enumerate(right, 1):
            current.append(min(
                current[-1] + 1,
                previous[right_index] + 1,
                previous[right_index - 1] + (left_item != right_item),
            ))
        previous = current
    return previous[-1]


def _error_rate(reference: str, hypothesis: str, unit: str) -> float:
    reference = norm(reference)
    hypothesis = norm(hypothesis)
    best = 1.0
    for reference_mode in MODES:
        normalized_reference = _canonicalize(reference, reference_mode)
        reference_units = normalized_reference.split() if unit == "word" else list(normalized_reference.replace(" ", ""))
        for hypothesis_mode in MODES:
            normalized_hypothesis = _canonicalize(hypothesis, hypothesis_mode)
            hypothesis_units = normalized_hypothesis.split() if unit == "word" else list(normalized_hypothesis.replace(" ", ""))
            denominator = len(reference_units)
            if denominator == 0:
                rate = 0.0 if not hypothesis_units else 1.0
            else:
                rate = _distance(reference_units, hypothesis_units) / denominator
            best = min(best, rate)
    return best


def wer(reference: str, hypothesis: str) -> float:
    return _error_rate(reference, hypothesis, "word")


def cer(reference: str, hypothesis: str) -> float:
    return _error_rate(reference, hypothesis, "char")


def digit_runs(text: str) -> list[str]:
    return re.findall(r"[0-9]+", norm(text))


def should_flag(category: str, reference: str, hypothesis: str, word_error: float, char_error: float) -> bool:
    return (
        word_error > 0.2
        or char_error > 0.15
        or category == "numbers"
        or digit_runs(reference) != digit_runs(hypothesis)
    )