"""Reprice identical facts using the frozen legacy switch and the dated release."""

from rules import adjudicate
from test_rules import cases


def run():
    hits = [0, 0]
    error = [0, 0]
    for name, args, network, old, target in cases:
        actual = [
            adjudicate(*args, network, legacy=x)["result"]["payable_amount"]
            for x in (True, False)
        ]
        for i, n in enumerate(actual):
            hits[i] += int(n == target)
            error[i] += abs(n - target)
        print(f"{name:25} {actual[0]:>8} {actual[1]:>8} {target:>8}")
        assert actual == [old, target]
    print(
        "Exact vs amended targets",
        hits,
        "of",
        len(cases),
        "MAE INR",
        [round(x / len(cases), 2) for x in error],
    )


if __name__ == "__main__":
    run()
