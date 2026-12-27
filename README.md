# Price List Converter (USD to UGX)

For each product, displays the name, USD price and converted price.

## Install
pip install -r requirements.txt

## How to run
1. Open your terminal.
2. Navigate to the project folder.
3. Run commands
```
python convert.py PRICES_FILE [--url URL] [--currency CODE]
```

## Example
Input:
```bash
python convert.py prices.txt --url http://127.0.0.1:8765/rates.json 
```

```text
Mug|1.0
Cup|2.5
Ink|3.5
Pen|1.5
Tape|1000000.0
```
Output:
```
Rate: 1 USD = 3650.5 UGX

Line 1: Mug: 1.00 USD = 3650.50 UGX
Line 2: Cup: 2.50 USD = 9126.25 UGX
Line 3: Ink: 3.50 USD = 12776.75 UGX
Line 4: Pen: 1.50 USD = 5475.75 UGX
Line 5: Tape: 1000000.00 USD = 3650500000.00 UGX

Total: 1000008.50 USD = 3650531029.25 UGX
```
## Limits
Only converts from USD.
Requires the internet.

## Message to client
Hello, this tool prints the name, USD price and converted price, using a rate from a rates service.
To run, open your terminal, navigate to the project folder and run the above commands.
I only tested this on windows and python version 3.13.15.

