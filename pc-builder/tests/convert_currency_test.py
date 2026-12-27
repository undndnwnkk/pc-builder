import pytest

from pc_builder.tools import convert_currency

def test_converts_amount(monkeypatch) -> None:
    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 2.5)
    res = convert_currency(100, "USD", "RUB")
    assert res["converted"] == 250, res 

def test_same_currency_skips_fetch(monkeypatch) -> None:

    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 2.5)
    res = convert_currency(100, "rub", "rub")
    assert res["rate"] == 1, res
    assert res["converted"] == 100, res

def test_lowercase_codes(monkeypatch) -> None:
    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 2.5)
    res = convert_currency(100, "usd", "rub")
    assert res["converted"] == 250, res 

def test_rejects_non_positive_amount(monkeypatch) -> None:
    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 2.5)
    with pytest.raises(ValueError):
        convert_currency(0, "USD", "RUB")

    with pytest.raises(ValueError):
        convert_currency(-5, "USD", "RUB")

def test_rejects_bad_code(monkeypatch) -> None:
    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 2.5)
    with pytest.raises(ValueError):
        convert_currency(100, "rubles", "usd")

def test_rounds_converted_but_not_rate(monkeypatch) -> None:
    monkeypatch.setattr("pc_builder.tools.fetch_rate", lambda from_currency, to_currency: 0.934567)
    res = convert_currency(101, "USD", "EUR")
    assert res["converted"] == 94.39, res
    assert res["rate"] == 0.934567, res
