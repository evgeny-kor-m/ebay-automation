"""Unit tests for utils.price.parse_price (decisions D2, D3 in docs/DECISIONS.md)."""

from decimal import Decimal

import pytest

from core.exceptions import CurrencyMismatchError
from utils.price import CURRENCY, parse_price


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ILS 25.90", "25.90"),
        ("ILS 1,234.50", "1234.50"),
        ("ILS 5", "5"),
        ("  ILS 25.90\n", "25.90"),
        # Non-breaking space between currency and number, as in eBay's HTML.
        ("ILS\xa025.90", "25.90"),
    ],
    ids=["plain", "thousands-separator", "integer", "edge-whitespace", "nbsp"],
)
def test_parse_price_returns_decimal(text, expected):
    result = parse_price(text)

    # Money is Decimal, never float.
    assert type(result) is Decimal
    assert result == Decimal(expected)


@pytest.mark.parametrize("text", ["ILS 20.00 to ILS 40.00"], ids=["range"])
def test_parse_price_range_returns_none(text):
    # D3: a range has no single price -> None, the caller skips the card.
    assert parse_price(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "$12.99",
        # Currency prefix is a separate token: "US", not CURRENCY.
        "US $12.99",
        "EUR 10.00",
        # Currency is checked before the range: mismatch, not None.
        "$5 to $10",
    ],
    ids=["dollar", "us-dollar", "euro", "foreign-range"],
)
def test_parse_price_currency_mismatch(text):
    # D2: only CURRENCY is accepted.
    with pytest.raises(CurrencyMismatchError) as exc_info:
        parse_price(text)

    assert exc_info.value.expected == CURRENCY
    assert exc_info.value.price_text == text


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "ILS",
        "ILS abc",
        "ILS 5 extra",
        # Two dots: only one may be removed before the isdecimal() check.
        "ILS 1.2.3",
        # Superscript two: isdigit() would accept it, isdecimal() doesn't.
        "ILS ²",
        # Current + crossed-out price in one text (real eBay case): ambiguous.
        "ILS 212.38 ILS 431.39",
    ],
    ids=[
        "empty",
        "whitespace-only",
        "currency-only",
        "not-a-number",
        "trailing-word",
        "two-dots",
        "superscript",
        "current-and-old-price",
    ],
)
def test_parse_price_invalid_raises_value_error(text):
    # CurrencyMismatchError is not a ValueError subclass, so this also proves
    # empty text is reported as invalid, not as a wrong currency.
    with pytest.raises(ValueError):
        parse_price(text)
