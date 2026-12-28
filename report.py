import argparse
import json
import sys
from urllib.request import urlopen

from decimal import Decimal


def units(value):
    scaled = Decimal(value) * 10_000_000
    if scaled < 0 or scaled != int(scaled):
        raise ValueError("invalid Stellar amount")
    return int(scaled)


URL = 'https://horizon-testnet.stellar.org/payments?order=desc&limit=100'


def analyze(data):
    rows = data["_embedded"]["records"]
    flows = {}
    skipped = 0
    for row in rows:
        if row['type'] != 'payment' or not row['transaction_successful']:
            skipped += 1
            continue
        key = ('XLM' if row['asset_type'] == 'native' else
               row['asset_code'] + ':' + row['asset_issuer'])
        balances = flows.setdefault(key, {})
        amount = units(row['amount'])
        for field, sign in [('from', -1), ('to', 1)]:
            account = row[field]
            balances[account] = balances.get(account, 0) + sign * amount
    return dict(flows=flows, skipped=skipped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--testnet", action="store_true")
    args = parser.parse_args()
    try:
        if args.testnet:
            with urlopen(URL, timeout=20) as response:
                data = json.load(response)
        else:
            data = json.load(sys.stdin)
        print(json.dumps(analyze(data), indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as error:
        sys.exit(f"Cannot process Horizon data: {error}")
