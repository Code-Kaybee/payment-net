"""Reconcile signed flows for successful direct payments by asset and account in units of 10^-7."""

import argparse
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://horizon-testnet.stellar.org/payments?order=desc&limit=100"


def units(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{1,12}(?:[.][0-9]{1,7})?", value
    ):
        raise ValueError(
            "expected a nonnegative decimal string with up to seven fractional digits"
        )
    whole, _, fraction = value.partition(".")
    result = int(whole) * 10_000_000 + int(fraction.ljust(7, "0"))
    if result > 2**63 - 1:
        raise ValueError("amount exceeds signed 64-bit range")
    return result


def records(data):
    rows = data["_embedded"]["records"]
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("expected an array of Horizon records")
    return rows


def fetch_pages(count, fetch):
    combined = []
    cursors = set()
    url = URL
    for index in range(count):
        batch = records(fetch(url))
        if not batch:
            break
        combined.extend(batch)
        if index + 1 < count:
            cursor = batch[-1]["paging_token"]
            if not cursor or cursor in cursors:
                raise ValueError("missing or stalled Horizon cursor")
            cursors.add(cursor)
            url = URL + "&" + urlencode({"cursor": cursor})
    return {"_embedded": {"records": combined}}


def unique(rows):
    seen = {}
    for record in rows:
        key = record.get("id")
        if key is not None:
            if not isinstance(key, str) or not key:
                raise ValueError("invalid id")
            if key in seen:
                if seen[key] != record:
                    raise ValueError(f"conflicting records for {key}")
                continue
            seen[key] = record
        yield record


def analyze(data, muxed=False):
    rows = records(data)
    flows = {}
    skipped = 0
    for row in unique(rows):
        if row["type"] == "payment" and type(row["transaction_successful"]) is not bool:
            raise ValueError("expected boolean transaction status")
        if row["type"] != "payment" or not row["transaction_successful"]:
            skipped += 1
            continue
        key = (
            "XLM"
            if row["asset_type"] == "native"
            else row["asset_code"] + ":" + row["asset_issuer"]
        )
        balances = flows.setdefault(key, {})
        amount = units(row["amount"])
        for field, sign in [("from", -1), ("to", 1)]:
            account = (row.get(field + "_muxed") if muxed else None) or row[field]
            balances[account] = balances.get(account, 0) + sign * amount
    return {"flows": flows, "skipped": skipped}


def fetch(url):
    with urlopen(url, timeout=20) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--testnet",
        action="store_true",
        help="read from Stellar Testnet instead of stdin",
    )
    parser.add_argument(
        "--muxed",
        action="store_true",
        help="separate muxed account identifiers when present",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=None,
        help="fetch 1 to 20 Testnet pages of up to 100 records each",
    )
    args = parser.parse_args()
    if args.pages is not None and (not args.testnet or not 1 <= args.pages <= 20):
        parser.error("--pages requires --testnet and a value from 1 to 20")
    try:
        data = (
            fetch_pages(args.pages or 1, fetch)
            if args.testnet
            else json.load(sys.stdin)
        )
        result = analyze(data, muxed=args.muxed)

        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as error:
        print(f"Cannot process Horizon data: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
