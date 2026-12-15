from decimal import Decimal

from core.exceptions import CurrencyMismatchError

CURRENCY = "ILS"


def parse_price(text: str) -> Decimal | None:
    """Parse an eBay price string in CURRENCY.

    Examples:
        "ILS 1,234.50"           -> Decimal("1234.50")
        "ILS 20.00 to ILS 40.00" -> None (price range, D3)
        "$12.99"                 -> CurrencyMismatchError (D2)
        "ILS abc"                -> ValueError

    Raises:
        CurrencyMismatchError: price is not in CURRENCY.
        ValueError: text is empty or not a valid price.
    """
    # split() with no args also drops edge whitespace, \n and \xa0
    parts = text.split()
    if not parts:
        raise ValueError("The price text is empty")

    # Currency check goes first, so "$5 to $10" is a mismatch, not a range
    if parts[0] != CURRENCY:
        raise CurrencyMismatchError(text, CURRENCY)

    # Range, e.g. "ILS 20.00 to ILS 40.00": caller decides what to do (D3)
    if "to" in parts:
        return None

    # Expect exactly ["ILS", "<number>"]
    if len(parts) != 2:
        raise ValueError(f"Unexpected price format: {text!r}")

    # Drop thousands separators: "1,234.50" -> "1234.50"
    number = parts[1].replace(",", "")

    # Digits with at most one dot; isdecimal() rejects "²" and other look-alikes
    if not number.replace(".", "", 1).isdecimal():
        raise ValueError(f"Not a valid price number: {text!r}")

    return Decimal(number)
