import argparse
import re
import sys
from collections import namedtuple
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import requests

DEFAULT_URL = "https://open.er-api.com/v6/latest/USD"
DEFAULT_CURRENCY = "UGX"
PRICE_PATTERN = re.compile(r"^[0-9]+(\.[0-9]{1,2})?$")
PRICE_LIMIT = Decimal("1000000.00")
VALIDATION_MESSAGE = "Error: unexpected response from the rates service."
TIMEOUT = 10

ValidLine = namedtuple("ValidLine", ["number", "name", "price"])
InvalidLine = namedtuple("InvalidLine", ["number", "err_message"])


class ProjectError(Exception):
    "Raised when there is an error in text file reading."


class ParsingError(Exception):
    "Raised when a line or a line field is invalid."


class FetchError(Exception):
    "Raised when json data or rate is invalid, if a currency is missing."


def main() -> None:
    "Print report and handle a general project error."
    try:
        parsed_args = get_parsed_args()
        code = str(parsed_args.CODE).upper()
        url = parsed_args.URL
        price_data = read_price_file(parsed_args.PRICES_FILE)
        rate = fetch_rate(url, code)
        processed_data = process_data(price_data)
        report = form_report(rate, code, processed_data)
        print(report)
    except ProjectError as error:
        print(error)
        sys.exit(1)


def fetch_rate(url: str, code: str) -> Decimal | int:
    "Safely requests a rate as a decimal from the rates service."
    try:
        response = requests.get(url, timeout=TIMEOUT)
        if response.status_code >= 400:
            raise FetchError(
                f"Error: rates service returned status {response.status_code}."
            )
        try:
            data = response.json(parse_float=Decimal)
        except (requests.exceptions.JSONDecodeError, ValueError):
            raise ProjectError(VALIDATION_MESSAGE)
        rate = parse_json(data, code)
        return rate
    except requests.exceptions.RequestException:
        raise ProjectError("Error: could not reach the rates service.")
    except FetchError as error:
        raise ProjectError(str(error))


def parse_json(data: dict, code: str) -> Decimal | int:
    "Check data structure, and return the rate as a decimal or integer."
    if not isinstance(data, dict):
        raise FetchError(VALIDATION_MESSAGE)
    keys = set(data.keys())
    if "result" not in keys or "rates" not in keys:
        raise FetchError(VALIDATION_MESSAGE)
    if not data["result"] == "success":
        raise FetchError(VALIDATION_MESSAGE)
    rates = data["rates"]
    if not isinstance(rates, dict):
        raise FetchError(VALIDATION_MESSAGE)
    if code not in rates:
        raise FetchError(f"Error: currency '{code}' is not available.")
    rate = rates.get(code)
    return validate_rate(rate)


def validate_rate(rate: Any) -> Decimal | int:
    "Check whether the rate is valid."
    if (
        rate is None
        or (not (isinstance(rate, Decimal | int) and rate > 0))
        or isinstance(rate, bool)
    ):
        raise FetchError(VALIDATION_MESSAGE)
    return rate


def get_parsed_args() -> argparse.Namespace:
    "Add and return command line arguments as a namespace object."
    parser = argparse.ArgumentParser(description="""
Asks a rates service for the rate, and prints the UGX prices and a total.
""")
    parser.add_argument(
        "PRICES_FILE", type=str, help="A text file with the prices in USD."
    )
    parser.add_argument(
        "--url",
        type=str,
        help="The url to the rates service.",
        dest="URL",
        default=DEFAULT_URL,
    )
    parser.add_argument(
        "--currency",
        type=str,
        help="Currency to convert to.",
        dest="CODE",
        default=DEFAULT_CURRENCY,
    )
    parsed_args = parser.parse_args()
    return parsed_args


def read_price_file(filename: str) -> list[str]:
    "Safely read prices file and return contents of each line as a list."
    try:
        data = Path(filename).read_text(encoding="utf-8")
        return data.splitlines()
    except FileNotFoundError:
        raise ProjectError(f"Error: file '{filename}' not found.")
    except (PermissionError, IsADirectoryError, UnicodeDecodeError, OSError):
        raise ProjectError(f"Error: could not read '{filename}'.")


def round_2(value: Decimal) -> Decimal:
    "Convert a value to a decimal with 2 decimal places."
    decimal_value = Decimal(str(value)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return decimal_value


def process_data(data: list[str]) -> Iterable[ValidLine | InvalidLine]:
    "Parse and validate each line, and return a message about each line."
    clean_data = list(map(str.strip, data))
    for number, line in enumerate(clean_data, start=1):
        if line == "":
            continue
        try:
            name, price = parse_line(line)
            yield ValidLine(number, name, price)
        except ParsingError as error:
            yield InvalidLine(number, str(error))


def form_line_messages(
    rate: Decimal | int, code: str, processed_data: list[ValidLine | InvalidLine]
) -> Iterable[str]:
    "Yields one report line per line."
    for line in processed_data:
        if isinstance(line, ValidLine):
            converted_price = get_converted_price(rate, line.price)
            yield f"Line {line.number}: {line.name}: {round_2(line.price)} USD = {converted_price} {code}"
        else:
            yield f"Line {line.number}: Error: {line.err_message}"


def form_report(
    rate: Decimal | int, code: str, processed_data: Iterable[ValidLine | InvalidLine]
) -> str:
    "Forms final report and returns it as a string."
    list_processed_data = list(processed_data)
    lines = list(form_line_messages(rate, code, list_processed_data))
    totals = get_total_line(rate, code, list_processed_data)
    report = [f"Rate: 1 USD = {rate} {code}"]
    if lines:
        report.append("")
        report.extend(lines)
    report.append("")
    report.append(totals)
    return "\n".join(report)


def get_total_line(
    rate: Decimal | int, code: str, processed_data: list[ValidLine | InvalidLine]
) -> str:
    "Calculate totals and return the line for printing."
    valid_lines = [line for line in processed_data if isinstance(line, ValidLine)]
    usd_total = sum((line.price for line in valid_lines), Decimal("0.00"))
    converted_total = sum(
        (get_converted_price(rate, line.price) for line in valid_lines), Decimal("0.00")
    )
    if not valid_lines:
        return "No prices converted."
    else:
        return f"Total: {round_2(usd_total)} USD = {round_2(converted_total)} {code}"


def get_converted_price(rate: Decimal | int, price: Decimal) -> Decimal:
    "Calculate the converted price for a line."
    return round_2(rate * price)


def parse_line(line: str) -> tuple[str, Decimal]:
    "Check for valid number of fields and validate each field."
    if line.count("|") != 1:
        raise ParsingError("Wrong number of fields")
    clean_fields = tuple(map(str.strip, line.split("|")))
    name, price = clean_fields
    if not name:
        raise ParsingError("Missing name")
    try:
        if not (
            PRICE_PATTERN.fullmatch(price)
            and Decimal(0) < (decimal_price := Decimal(price)) <= PRICE_LIMIT
        ):
            raise ParsingError("Invalid price")
    except InvalidOperation:
        raise ParsingError("Invalid price")
    return name, decimal_price


if __name__ == "__main__":
    main()
