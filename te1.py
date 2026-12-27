import csv
from typing import TypedDict, Any, cast
from collections.abc import Callable
from collections import Counter
from dataclasses import dataclass

@dataclass
class DataQuality:
    total_customers: int
    valid_customers: int
    invalid_customers: int
    active_customers: int
    inactive_customers: int
    city_counts: dict[str, int]
    duplicate_customers: int

class Customer(TypedDict):
    name: str
    email: str
    phone: str
    city: str
    status: str

def main():
    customers = get_customer_info("customers.csv")

    if customers is None:
        print("Warning: Data set up incomplete, some features may not work!\n")

    print_menu()

    while True:
        option = prompt_int(
            prompt="\nChoose an option: ",
            err_message="Choose between options 1 and 8!",
            validator=lambda option: 1 <= option <= 9,
        )

        if option != 9:
            call_option_functions(
                option,
                customers,
                "Option unavailable: Data file is missing!\nOption [8] to exit.",
            )
        else:
            print("Goodbye!\n")
            break

def call_option_functions(
    option: int,
    customers: list[Customer] | None,
    err_message: str,
) -> None:
    """Matches the option the user chooses to its corresponding function."""

    if customers is None:
        print("Option unavailable: Data file is missing!")
    else:
        functions = {
            1: view_all_customers,
            2: search_customers,
            3: filter_customers,
            4: clean_data,
            5: remove_duplicates,
            6: show_data_quality_report,
            7: export_cleaned_data,
            8: generate_text_report,
        }

        function = functions.get(option)

        if function:
            function(customers)
        else:
            print("Error: Function not found!")

def prompt_int(
    prompt: str,
    err_message: str,
    validator: Callable[[int], bool],
) -> int:
    """Validates whether the input is an int."""

    while True:
        try:
            number = int(input(prompt))

            if not validator(number):
                print(err_message)
                continue

            return number

        except ValueError:
            print("Try putting in a number!")
            continue

def print_menu() -> None:
    """Prints the list of options available."""

    options = (
        "View All Customers",
        "Search Customers",
        "Filter Customers",
        "Clean Data",
        "Remove Duplicates",
        "Show Data Quality Report",
        "Export Cleaned Data",
        "Generate Text Report",
        "Exit",
    )

    print(f"{'=' * 10} WELCOME {'=' * 10}\n")

    for number, option in enumerate(options, start=1):
        print(f"{number}. {option}")

def get_customer_info(filename: str) -> list[Customer] | None:
    """Loads the data in a CSV file and executes its validation."""

    try:
        with open(filename, encoding="utf-8") as csv_file:
            csv_reader = csv.DictReader(csv_file)
            data = list(csv_reader)

            if data:
                customer = next(customer for customer in data)

                if set(customer.keys()) == {
                    "name",
                    "email",
                    "phone",
                    "city",
                    "status",
                }:
                    return cast(list[Customer], data)

                print("Error: data found wasn't in the Customer format.")
                return None

            print("No customers available!")
            return None

    except OSError as e:
        print(f"System or file I/O error occurred: {e}")

    except csv.Error as e:
        print(f"CSV parsing error: The file format is invalid. {e}")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

    return None

def is_valid_customer(customer: Customer) -> bool:
    """Validates whether a customer is valid and in the expected format."""

    if not customer["name"].strip():
        return False

    email = customer["email"].strip().lower()

    email_endings = (
        "@gmail.com",
        "@yahoo.com",
        "@hotmail.com",
        "@outlook.com",
        "@aol.com",
        "@icloud.com",
    )

    if (
        " " in email
        or not email.endswith(email_endings)
        or email.count("@") > 1
        or len(email) < len("@gmail.com")
    ):
        return False

    email_name, _ = email.split("@")

    if not email_name.isalnum():
        return False

    phone = customer["phone"].strip()

    if not (phone.isdigit() or phone.startswith("07")):
        return False

    if not customer["city"].strip():
        return False

    statuses = {"active", "inactive"}

    if customer["status"].lower() not in statuses:
        return False

    return True

# 1

def view_all_customers(customers: list[Customer]) -> None:
    """Prints each customer in the list of customers."""

    if customers:
        if any(map(is_valid_customer, customers)):
            valid_customers = (
                customer
                for customer in customers
                if is_valid_customer(customer)
            )

            header = f"{'=' * 10} CUSTOMERS {'=' * 10}"

            all_customers = (
                f"""
{number}. {customer['name'].strip().title()}
    Email: {customer['email'].strip().lower()}
    Phone: {customer['phone'].strip()}
    City: {customer['city'].strip().title()}
    Status: {customer['status'].strip().lower()}"""
                for number, customer in enumerate(valid_customers, start=1)
            )

            print(header, *all_customers)

        else:
            print("No valid customers available.")

    else:
        print("No customers available.")

# 2

def search_customers(customers: list[Customer]) -> None:
    """Prompts for a field to search and prints the matches."""

    fields = ("name", "email", "phone", "city")

    for number, field in enumerate(fields, start=1):
        print(f"{number}. {field.title()}")

    search_field = get_str_input(
        prompt="\nSearch field: ",
        validator=lambda field: field in fields,
        err_message="Choose from the fields!",
    )

    search_value = get_str_input(
        prompt=f"\nSearch {search_field}: ",
        validator=lambda value: isinstance(value, str),
        err_message="Invalid value!",
    )

    matched_values = [
        customer[search_field]
        for customer in customers
        if (
            search_value.lower() in customer[search_field].lower()
            and is_valid_customer(customer)
        )
    ]

    if matched_values:
        for value in matched_values:
            print(value)
    else:
        print("No valid customers found.")

def get_str_input(
    prompt: str,
    validator: Callable[[str], bool],
    err_message: str,
) -> str:
    """Prompts for input and validates whether it is a valid string."""

    while True:
        value = input(prompt).strip().lower()

        if value == "":
            print("Enter a value!")
            continue

        if not validator(value):
            print(err_message)
            continue

        return value

# 3

def filter_customers(customers: list[Customer]) -> None:
    """Prompts for what the user wants to filter by."""

    fields = ("phone", "city")

    for number, field in enumerate(fields, start=1):
        print(f"{number}. {field.title()}")

    filter_field = get_str_input(
        prompt="\nFilter by: ",
        validator=lambda field: field in fields,
        err_message="Choose from the fields!",
    )

    if filter_field == "status":
        validator = lambda value: value in ("active", "inactive")
        message = "Invalid status!"
    else:
        validator = lambda value: not value.isnumeric()
        message = "Invalid city!"

    filter_value = get_str_input(
        prompt=f"\n{filter_field.title()}: ",
        validator=validator,
        err_message=message,
    )

    filtered_customers = [
        customer
        for customer in customers
        if (
            filter_value == customer[filter_field].lower()
            and is_valid_customer(customer)
        )
    ]

    if filtered_customers:
        for customer in filtered_customers:
            print(customer["name"].title())
    else:
        print("No valid customers found.")

# 4

def clean_data(customers: list[Customer]) -> None:
    """Transforms and organises inconsistent data into a consistent format."""

    for customer in customers:
        if is_valid_customer(customer):
            customer["name"] = customer["name"].strip().title()
            customer["email"] = customer["email"].strip().lower()
            customer["phone"] = customer["phone"].strip()
            customer["city"] = customer["city"].strip().title()
            customer["status"] = customer["status"].strip().lower()

    print("Data cleaned successfully!")

# 5

def remove_duplicates(customers: list[Customer]) -> None:
    """Checks for customers with the same email and removes duplicates."""

    emails = [
        customer["email"].strip().lower()
        for customer in customers
        if is_valid_customer(customer)
    ]

    duplicates = any(emails.count(email) > 1 for email in emails)

    if duplicates:
        while True:
            email_counts = Counter(emails)
            no_duplicates = all(
                count == 1 for count in email_counts.values()
            )

            if no_duplicates:
                break

            for email, count in email_counts.items():
                if count > 1:
                    customer = next(
                        customer
                        for customer in customers[:]
                        if customer["email"].strip().lower() == email
                    )

                    customers.remove(customer)

            emails = [
                customer["email"].strip().lower()
                for customer in customers
                if is_valid_customer(customer)
            ]

    else:
        print("No duplicates found.")

# 6

def show_data_quality_report(customers: list[Customer]) -> None:
    """Retrieves data for the quality report and prints it."""

    data_quality_report = generate_data_quality_report(
        customers,
        ("DATA QUALITY REPORT", "", "", "Customers by city:", ""),
    )

    print(data_quality_report)

def generate_data_quality_report(
    customers: list[Customer],
    sections: tuple[str, str, str, str, str],
) -> str:
    """Generates the data quality report format to be printed."""

    report = calculate_data_quality(customers)

    cities = (
        f"{city}: {count}\n"
        for city, count in report.city_counts.items()
    )

    return f"""
========== {sections[0]} ==========
{sections[1]}
Total customers: {report.total_customers}
Valid customers: {report.valid_customers}
Invalid customers: {report.invalid_customers}
{sections[2]}
Active customers: {report.active_customers}
Inactive customers: {report.inactive_customers}

{sections[3]}

{''.join(cities)}
{sections[4]}
Duplicate customers: {report.duplicate_customers}
"""

def calculate_data_quality(customers: list[Customer]) -> DataQuality:
    """Calculates the values needed to assess the customers' data."""

    valid = is_valid_customer

    total_customers = len(customers)

    valid_customers = sum(
        1 for customer in customers if valid(customer)
    )

    invalid_customers = sum(
        1 for customer in customers if not valid(customer)
    )

    active_customers = sum(
        1
        for customer in customers
        if customer["status"].strip().lower() == "active"
        if valid(customer)
    )

    inactive_customers = sum(
        1
        for customer in customers
        if customer["status"].strip().lower() == "inactive"
        if valid(customer)
    )

    emails = [
        customer["email"].strip().lower()
        for customer in customers
        if valid(customer)
    ]

    duplicate_customers = len(emails) - len(set(emails))

    cities = (
        customer["city"].strip().title()
        for customer in customers
        if valid(customer)
    )

    city_counts = Counter(cities)

    return DataQuality(
        total_customers=total_customers,
        valid_customers=valid_customers,
        invalid_customers=invalid_customers,
        active_customers=active_customers,
        inactive_customers=inactive_customers,
        city_counts=city_counts,
        duplicate_customers=duplicate_customers,
    )

# 7

def export_cleaned_data(customers: list[Customer]) -> None:
    """Writes cleaned version of data to a file."""

    clean_data(customers)

    try:
        with open(
            "cleaned_customers.csv",
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            field_names = [
                "name",
                "email",
                "phone",
                "city",
                "status",
            ]

            csv_writer = csv.DictWriter(
                file,
                fieldnames=field_names,
            )

            csv_writer.writeheader()

            for customer in customers:
                csv_writer.writerow(customer)

        print("Cleaned data exported successfully!")

    except OSError as e:
        print(f"Error: Could not clean data: {e}")

    except csv.Error as e:
        print(f"CSV parsing error: The file format is invalid. {e}")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

# 8

def generate_text_report(customers: list[Customer]) -> None:
    """Generates text report and writes it to a text file."""

    text_report = generate_data_quality_report(
        customers,
        (
            "CUSTOMER REPORT",
            "\nDATA QUALITY SUMMARY\n",
            "\nCUSTOMER STATUS\n",
            "CUSTOMERS BY CITY",
            "\nDUPLICATE SUMMARY\n",
        ),
    )

    try:
        with open(
            "customer_report.txt",
            "w",
            encoding="utf-8",
        ) as file:
            file.write(text_report)

        print("Report generated successfully!")

    except OSError as error:
        print(
            f"Error: Could not access 'customer_report.txt' ({error})!"
        )

if __name__ == "__main__":
    main()

