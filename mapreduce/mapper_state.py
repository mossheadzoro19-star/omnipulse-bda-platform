#!/usr/bin/env python3
"""MapReduce job 2 - seller-state -> customer-state shipping lanes: revenue and items per lane."""
import csv
import sys

reader = csv.DictReader(sys.stdin)
for row in reader:
    if row["order_status"] != "delivered":
        continue
    print(f"{row['seller_state']}>{row['customer_state']}\t{float(row['price']):.2f},{float(row['freight_value']):.2f},1")
