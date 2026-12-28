# payment-net

Reconcile signed flows for successful direct payments by asset and account in units of 10^-7. Other operations are counted as skipped. This is a partial flow report and excludes fees.

## Run

Use Python 3.11 or newer. No installation or keys are needed.

```sh
python3 report.py < example.json
python3 report.py --testnet
python3 -m unittest
```

The live command reads a single response from [payments](https://horizon-testnet.stellar.org/payments?order=desc&limit=100).
For offline analysis pipe a Horizon JSON response into standard input.
Use a single network and avoid overlapping records. No pagination or deduplication is performed.

## Example output

```json
{
  "flows": {
    "XLM": {
      "A": -10000001,
      "B": 10000001
    }
  },
  "skipped": 1
}
```

## Contributing

Include a minimal synthetic Horizon fixture and a regression test with each behavior change.
Keep tests offline and avoid including private customer data.

Licensed under Apache-2.0.
