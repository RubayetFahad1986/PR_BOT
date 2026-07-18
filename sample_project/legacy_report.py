"""LEGACY module kept for Step 8 comparison. Messy on purpose: deep nesting,
magic numbers, single letter names. report.py is the refactored replacement."""


def make_report(d):
    s = 0
    for x in d:
        t = int(x["qty"]) * float(x["price"])
        s = s + t
    if s > 1000.0:
        disc = s * 0.10
    else:
        disc = 0.0
    b = s - disc
    tx = b * 0.15
    r = {}
    r["subtotal"] = round(s, 2)
    r["discount"] = round(disc, 2)
    r["tax"] = round(tx, 2)
    r["total"] = round(b + tx, 2)
    return r
