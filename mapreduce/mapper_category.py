#!/usr/bin/env python3
"""MapReduce job 1 - revenue by product category (Hadoop-Streaming style: stdin -> stdout).
Input : order_items_flat.csv   Output lines: category <TAB> price,freight,1   (delivered orders only)"""
import csv
import sys

reader = csv.DictReader(sys.stdin)
for row in reader:
    if row["order_status"] != "delivered":
        continue
    print(f"{row['category']}\t{float(row['price']):.2f},{float(row['freight_value']):.2f},1")
