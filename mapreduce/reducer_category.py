#!/usr/bin/env python3
"""MapReduce job 1 reducer - input is sorted by key; sums revenue, freight and item count per category."""
import sys

current, rev, frt, n = None, 0.0, 0.0, 0


def emit():
    if current is not None:
        print(f"{current}\t{rev:.2f},{frt:.2f},{n}")


for line in sys.stdin:
    key, val = line.rstrip("\n").split("\t")
    price, freight, cnt = val.split(",")
    if key != current:
        emit()
        current, rev, frt, n = key, 0.0, 0.0, 0
    rev += float(price)
    frt += float(freight)
    n += int(cnt)
emit()
