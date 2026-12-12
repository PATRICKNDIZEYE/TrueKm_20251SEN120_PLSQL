# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
"""Check functional dependencies in the raw MOT sample (read-only).
Usage: python3 -I scripts/check_fds.py data/raw"""
import csv, sys, collections as C, os
raw = sys.argv[1]
def rd(p):
    with open(os.path.join(raw, p), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="|"))
res = rd("mot_test_result_sample.txt"); items = rd("mot_test_item_sample.txt")
print("result rows", len(res), "item rows", len(items))
byv = C.defaultdict(list)
for r in res: byv[r["vehicle_id"]].append(r)
print("vehicles", len(byv))
for col in ["make","model","colour","fuel_type","cylinder_capacity","first_use_date"]:
    n = sum(1 for v in byv.values() if len({r[col] for r in v}) > 1)
    print(f"vehicle_id -> {col}: {n} of {len(byv)} vehicles vary")
n = sum(1 for v in byv.values() if len({r["model"].upper() for r in v}) > 1)
print("vehicle_id -> model (case-insensitive):", n, "vary")
norm=lambda s:s.replace("-"," ")
n = sum(1 for v in byv.values() if len({norm(r["make"]) for r in v}) > 1)
print("vehicle_id -> make (hyphen-normalised):", n)
mm = C.defaultdict(set)
for r in res: mm[r["model"].upper()].add(norm(r["make"]))
bad = {m:s for m,s in mm.items() if len(s)>1}
print("model(upper) -> make: models with >1 make:", len(bad), "of", len(mm), list(bad.items())[:8])
mm2 = C.defaultdict(set)
for r in res: mm2[(norm(r["make"]),r["model"].upper())].add(r["vehicle_id"])
print("distinct (make,model upper):", len(mm2))
print("distinct test_id", len({r["test_id"] for r in res}))
for col in ["postcode_area","test_class_id"]:
    n = sum(1 for v in byv.values() if len({r[col] for r in v}) > 1)
    print(f"vehicle_id -> {col}: {n} of {len(byv)} vehicles vary")
print("makes HARLEY:", C.Counter(r["make"] for r in res if r["make"].startswith("HARLEY")))
print("vehicles with both Harley spellings:", sum(1 for v in byv.values() if len({r['make'] for r in v if r['make'].startswith('HARLEY')})>1))
print("models not upper:", sorted({r["model"] for r in res if r["model"]!=r["model"].upper()})[:25])
fu={r["type_code"] for r in rd("lookup/mdr_fuel_types.csv")}
tt={r["type_code"] for r in rd("lookup/mdr_test_type.csv")}
to={r["result_code"] for r in rd("lookup/mdr_test_outcome.csv")}
print("fuel codes unmatched", {r["fuel_type"] for r in res}-fu, "type unmatched", {r["test_type"] for r in res}-tt, "result unmatched", {r["test_result"] for r in res}-to)
print("fuel used", C.Counter(r["fuel_type"] for r in res)); print("type",C.Counter(r["test_type"] for r in res)); print("result",C.Counter(r["test_result"] for r in res)); print("class",C.Counter(r["test_class_id"] for r in res))
det = rd("lookup/item_detail.csv")
print("item_detail rows", len(det), "distinct rfr_id", len({d['rfr_id'] for d in det}))
byr = C.defaultdict(list)
for d in det: byr[d["rfr_id"]].append(d)
for col in ["minor_item","rfr_deficiency_category","rfr_desc","rfr_loc_marker","rfr_insp_manual_desc","rfr_advisory_text","test_item_set_section_id","test_item_id"]:
    print(f"rfr_id -> {col}: varies for", sum(1 for v in byr.values() if len({d[col] for d in v})>1), "of", len(byr))
ids={i["rfr_id"] for i in items}
print("item rfr_ids", len(ids), "unmatched in item_detail", len(ids-set(byr)))
loc={l["id"] for l in rd("lookup/mdr_rfr_location.csv")}
print("item locations distinct", len({i['location_id'] for i in items}), "unmatched", {i['location_id'] for i in items}-loc)
tid={r["test_id"] for r in res}
print("items with test_id not in results", sum(1 for i in items if i["test_id"] not in tid))
print("rfr_type", C.Counter(i["rfr_type_code"] for i in items), "dmark", C.Counter(i["dangerous_mark"] for i in items))
c=C.Counter(tuple(i.values()) for i in items); d=[k for k,v in c.items() if v>1]
print("dup item rows (extra copies)", sum(v-1 for v in c.values() if v>1), "groups", len(d), d[:3])
k=C.Counter((i["test_id"],i["rfr_id"],i["location_id"]) for i in items)
print("distinct (test,rfr,loc)", len(k), " dup keys", sum(1 for v in k.values() if v>1))
rt=C.defaultdict(set)
for i in items: rt[i["rfr_id"]].add(i["rfr_type_code"])
print("rfr_id -> rfr_type varies for", sum(1 for s in rt.values() if len(s)>1), "of", len(rt))
drops=[]
for v,rows in byv.items():
    rows=[r for r in rows if r["test_mileage"]]
    rows.sort(key=lambda r:r["test_date"])
    for a,b in zip(rows,rows[1:]):
        if int(b["test_mileage"])<int(a["test_mileage"]): drops.append((v,a,b))
print("drops",len(drops))
itc=C.Counter(i["test_id"] for i in items)
for v,a,b in drops:
    print(v,a["test_id"],a["test_date"],a["test_mileage"],"->",b["test_id"],b["test_date"],b["test_mileage"],"items:",itc[a["test_id"]],itc[b["test_id"]])
print("blank mileage", sum(1 for r in res if not r["test_mileage"]), "blank cc", sum(1 for r in res if not r["cylinder_capacity"]))
print("tests with items", len(itc))
print("rfr_ids with >1 item_detail rows:", sum(1 for v in byr.values() if len(v)>1))
