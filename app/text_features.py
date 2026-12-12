"""Shared training/inference features for Vietnamese delivery lead times.

The educational label policy is <= 24h: urgent, 2-7 days: normal,
> 7 days: deferred. These are features, not hard overrides of the model;
an overdue shipment or urgent administrative request can still be High.
"""
import re
import unicodedata


def fold_text(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
                   if unicodedata.category(c) != "Mn")


_WORDS = {
    "mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6,
    "bay": 7, "tam": 8, "chin": 9, "muoi": 10,
    "muoi bon": 14, "muoi lam": 15, "hai muoi": 20,
    "ba muoi": 30, "sau muoi": 60, "chin muoi": 90,
    "mot tram": 100, "tram": 100,
}
_NUMBER = r"(?:\d+(?:[.,]\d+)?|" + "|".join(sorted(_WORDS, key=len, reverse=True)) + r")"
_UNIT = r"(?:ngay(?: lam viec)?|tuan|thang|nam|gio|tieng|phut)"
_DURATION = re.compile(
    rf"\b(?:(?:trong(?: vong)?|sau)\s+(?P<before>{_NUMBER})\s+(?P<unit1>{_UNIT})"
    rf"|(?P<after>{_NUMBER})\s+(?P<unit2>{_UNIT})\s+(?:nua|toi))\b"
)
_DAYS = {"ngay": 1, "ngay lam viec": 1, "tuan": 7, "thang": 30,
         "nam": 365, "gio": 1 / 24, "tieng": 1 / 24, "phut": 1 / 1440}


def prepare_order_text(text):
    text = fold_text(text)

    def duration(match):
        number = match.group("before") or match.group("after")
        unit = match.group("unit1") or match.group("unit2")
        amount = _WORDS[number] if number in _WORDS else float(number.replace(",", "."))
        days = amount * _DAYS[unit]
        bucket = "deadline_urgent" if days <= 1 else "deadline_normal" if days <= 7 else "deadline_deferred"
        return f" {bucket} "

    return _DURATION.sub(duration, text)
