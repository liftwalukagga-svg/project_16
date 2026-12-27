import json
from decimal import Decimal

import pytest
import requests

from convert import (
    TIMEOUT,
    FetchError,
    InvalidLine,
    ParsingError,
    ProjectError,
    ValidLine,
    fetch_rate,
    form_line_messages,
    get_total_line,
    parse_json,
    parse_line,
    process_data,
    validate_rate,
)

FAKE_URL = "https://api.example.com"


class DummyResponse:
    def __init__(self, status_code=200, json_data=None, raw_text=None):
        self.status_code = status_code
        self._json_data = json_data
        self.text = raw_text

    def json(self, parse_float=None):
        if self._json_data is not None:
            rates = self._json_data["rates"]
            if parse_float is not None:
                if isinstance(rates["UGX"], float):
                    rates["UGX"] = parse_float(str(rates["UGX"]))
            return self._json_data
        if self.text is not None:
            json_data = json.loads(self.text)
            if parse_float is not None:
                rates = json_data["rates"]
                if isinstance(rates["UGX"], float):
                    rates["UGX"] = parse_float(str(rates["UGX"]))
            return json_data


def test_rate_shown(monkeypatch):
    def fake_data(url, timeout=TIMEOUT):
        json = {
            "result": "success",
            "base_code": "USD",
            "rates": {"UGX": 3650.50},
        }
        return DummyResponse(200, json_data=json)

    monkeypatch.setattr(requests, "get", fake_data)
    assert str(fetch_rate(FAKE_URL, "UGX")) == "3650.5"

def test_unavailable_currency(monkeypatch):
    def fake_response(url, timeout=TIMEOUT):
        json = {
            "result": "success",
            "base_code": "USD",
            "rates": {"UGX": 3650.50},
        }
        return DummyResponse(200, json_data=json)

    monkeypatch.setattr(requests, "get", fake_response)
    with pytest.raises(ProjectError):
        fetch_rate(FAKE_URL, "ABC")


def test_blank_line_numbering():
    data = ["Dog|2.00", "", "Invalid|ten"]
    result = list(process_data(data))
    assert len(result) == 2
    assert result[0] == ValidLine(number=1, name="Dog", price=Decimal("2.00"))
    assert result[1] == InvalidLine(number=3, err_message="Invalid price")


def test_price_formatting():
    valid_line = ValidLine(number=1, name="Cat", price=Decimal("4"))
    processed_data = [valid_line]
    expected_result = "Cat: 4.00 USD"
    result = list(form_line_messages(Decimal("0.00"), "TEST_RATE", processed_data))
    assert expected_result in result[0]


@pytest.mark.parametrize(
    "bad_input, expected_result",
    [
        ("Invalid fields", "Wrong number of fields"),
        ("|10.00", "Missing name"),
        ("Dog|abc", "Invalid price"),
    ],
)
def test_the_three_lines_reasons(bad_input, expected_result):
    with pytest.raises(ParsingError, match=expected_result):
        parse_line(bad_input)


def test_no_converted_price():
    data = ["Mug|abc", "|5", "Cup", "Ink|0"]
    processed_data = list(process_data(data))
    total_line = get_total_line(Decimal(123), "TEST_RATE", processed_data)
    assert total_line == "No prices converted."


def test_total_line():
    valid_line_1 = ValidLine(number=1, name="Demo1", price=Decimal("5.00"))
    valid_line_2 = ValidLine(number=2, name="Demo2", price=Decimal("10.00"))
    processed_data = [valid_line_1, valid_line_2]
    total_line = get_total_line(Decimal("10.00"), "TEST_RATE", processed_data)
    expected_total_line = "Total: 15.00 USD = 150.00 TEST_RATE"
    assert total_line == expected_total_line


def test_timeout(monkeypatch):
    def get_demo_timeout(url, timeout=TIMEOUT):
        raise requests.exceptions.Timeout

    monkeypatch.setattr(requests, "get", get_demo_timeout)
    with pytest.raises(ProjectError, match="Error: could not reach the rates service."):
        fetch_rate(FAKE_URL, "UGX")


def test_server_cannot_be_reached(monkeypatch):
    def get_demo_connection_error(url, timeout=TIMEOUT):
        raise requests.exceptions.ConnectionError

    monkeypatch.setattr(requests, "get", get_demo_connection_error)
    with pytest.raises(ProjectError, match="Error: could not reach the rates service."):
        fetch_rate(FAKE_URL, "UGX")


@pytest.mark.parametrize(
    "bad_rate",
    (0, "abc", True),
)
def test_bad_rate(bad_rate):
    message = "Error: unexpected response from the rates service."
    with pytest.raises(FetchError, match=message):
        validate_rate(bad_rate)


def test_successful_conversion():
    rate = Decimal("3650.5")
    processed_data = [ValidLine(number=1, name="Bag", price=Decimal("0.01"))]
    line_conversion = list(form_line_messages(rate, "UGX", processed_data))
    expected_conversion = "Line 1: Bag: 0.01 USD = 36.51 UGX"
    assert line_conversion[0] == expected_conversion


def test_404_error(monkeypatch):
    def fake_404_error(url, timeout=TIMEOUT):
        return DummyResponse(404)

    monkeypatch.setattr(requests, "get", fake_404_error)
    with pytest.raises(ProjectError, match="Error: rates service returned status 404."):
        fetch_rate(FAKE_URL, "UGX")


def test_no_success_result():
    data = {"result": "error", "error-type": "unsupported-code"}
    message = "Error: unexpected response from the rates service."

    with pytest.raises(FetchError, match=message):
        parse_json(data, "UGX")








def test_extra_keys(monkeypatch):
    def fake_realistic_json(url, timeout=TIMEOUT):
        json = {
            "result": "success",
            "realistic": True,
            "base_code": "USD",
            "rates": {"UGX": 3650.50},
        }
        return DummyResponse(200, json_data=json)

    monkeypatch.setattr(requests, "get", fake_realistic_json)
    assert str(fetch_rate(FAKE_URL, "UGX")) == "3650.5"


def test_invalid_json(monkeypatch):
    def dummy_response(url, timeout=TIMEOUT):
        json = '{"result": "success", "rates": {'
        return DummyResponse(200, raw_text=json)

    monkeypatch.setattr(requests, "get", dummy_response)
    with pytest.raises(ProjectError):
        fetch_rate(FAKE_URL, "UGX")
