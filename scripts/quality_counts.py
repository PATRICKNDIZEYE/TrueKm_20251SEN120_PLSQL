#!/usr/bin/env python3
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
"""Count-only quality checks on the raw MOT extract. Usage: python3 -I scripts/quality_counts.py data/raw/mot_test_result_sample.txt"""
import sys, csv, collections, datetime as dt
rows = list(csv.reader(open(sys.argv[1], encoding='utf-8', newline=''), delimiter='|', quoting=csv.QUOTE_NONE))
h, d = rows[0], rows[1:]
ix = {c: i for i, c in enumerate(h)}
P = lambda k, v: print(f"{k}: {v}")
P("columns", h); P("rows", len(d))
P("rows with wrong field count", sum(len(r) != len(h) for r in d))
veh = collections.defaultdict(list)
for r in d: veh[r[ix['vehicle_id']]].append(r)
n = [len(v) for v in veh.values()]
P("distinct vehicles", len(veh)); P("tests/vehicle min/avg/max", (min(n), round(sum(n)/len(n), 2), max(n)))
P("vehicles with >=2 tests", sum(x >= 2 for x in n)); P("vehicles with >=3 tests", sum(x >= 3 for x in n))
def mil(r):
    v = r[ix['test_mileage']].strip()
    return int(v) if v.isdigit() else None
P("missing mileage (blank)", sum(r[ix['test_mileage']].strip() == '' for r in d))
P("non-numeric mileage", sum(r[ix['test_mileage']].strip() != '' and mil(r) is None for r in d))
P("zero mileage", sum(mil(r) == 0 for r in d))
P("mileage > 500000", sum((mil(r) or 0) > 500000 for r in d))
P("mileage >= 99999 and in (99999,999999)", sum(mil(r) in (99999, 999999) for r in d))
P("duplicate rows (identical full line, extra copies)", len(d) - len({tuple(r) for r in d}))
c = collections.Counter(r[ix['test_id']] for r in d)
P("duplicate test_ids (ids appearing >1x)", sum(x > 1 for x in c.values())); P("extra rows from duplicate test_ids", sum(x-1 for x in c.values() if x > 1))
def okdate(s):
    try: dt.datetime.strptime(s, '%Y-%m-%d'); return True
    except Exception: return False
for col in ('test_date', 'first_use_date'):
    P(f"{col} missing", sum(r[ix[col]].strip() == '' for r in d)); P(f"{col} invalid", sum(r[ix[col]].strip() != '' and not okdate(r[ix[col]]) for r in d))
P("first_use_date = 1971-01-01 (unknown placeholder)", sum(r[ix['first_use_date']] == '1971-01-01' for r in d))
P("first_use_date after test_date", sum(okdate(r[ix['first_use_date']]) and okdate(r[ix['test_date']]) and r[ix['first_use_date']] > r[ix['test_date']] for r in d))
for col in ('make', 'model', 'colour', 'fuel_type', 'postcode_area', 'test_type', 'test_result', 'test_class_id'):
    vals = [r[ix[col]] for r in d]
    P(f"{col} missing/blank", sum(v.strip() == '' for v in vals)); P(f"{col} distinct", len(set(vals)))
    P(f"{col} with leading/trailing space", sum(v != v.strip() for v in vals)); P(f"{col} not upper-case", sum(v != v.upper() for v in vals))
    g = collections.defaultdict(set)
    for v in set(vals): g[''.join(ch for ch in v.upper() if ch.isalnum())].add(v)
    P(f"{col} groups with >1 spelling", sum(len(s) > 1 for s in g.values()))
P("test_type counts", dict(collections.Counter(r[ix['test_type']] for r in d))); P("test_result counts", dict(collections.Counter(r[ix['test_result']] for r in d)))
P("fuel_type counts", dict(collections.Counter(r[ix['fuel_type']] for r in d)))
P("cylinder_capacity missing/non-numeric", sum(not r[ix['cylinder_capacity']].isdigit() for r in d))
# consecutive readings per vehicle ordered by test_date, then file order (test_id tie-break not used)
pairs = down = eq = 0; dveh = set(); skipped = 0
for v, rs in veh.items():
    rs = sorted(rs, key=lambda r: r[ix['test_date']])
    prev = None
    for r in rs:
        m = mil(r)
        if m is None or m == 0: skipped += 1; continue
        if prev is not None:
            pairs += 1
            if m < prev: down += 1; dveh.add(v)
            elif m == prev: eq += 1
        prev = m
P("readings skipped (missing/zero)", skipped); P("consecutive valid reading pairs", pairs)
P("consecutive pairs DOWN", down); P("vehicles with >=1 DOWN", len(dveh)); P("consecutive pairs equal", eq)
dmax = 0
for v, rs in veh.items():
    rs = sorted(rs, key=lambda r: r[ix['test_date']]); pm = None
    for r in rs:
        m = mil(r)
        if not m: continue
        if pm and m < pm: dmax = max(dmax, pm - m)
        pm = m
P("largest single drop", dmax)
