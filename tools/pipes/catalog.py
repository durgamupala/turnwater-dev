#!/usr/bin/env python3
"""Validate tools/pipes/catalog.json and print it by status, owner or gap.

  python3 tools/pipes/catalog.py            # summary table
  python3 tools/pipes/catalog.py --gaps     # categories with no pipeline
  python3 tools/pipes/catalog.py --owner build
  python3 tools/pipes/catalog.py --era I    # everything era I needs
  python3 tools/pipes/catalog.py --md OUT.md  # rewrite the tables in CATALOG.md form
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("passing", "in_progress", "started", "no_pipeline")


def load(path=os.path.join(HERE, "catalog.json")):
    return json.load(open(path))


def validate(cat):
    errs = []
    eras = {e["id"] for e in cat["eras"]}
    ids = set()
    counts = [len(cat["categories"])]
    for c in cat["categories"]:
        if c["id"] in ids:
            errs.append("duplicate id " + c["id"])
        ids.add(c["id"])
        if c["owner"] not in cat["owners"]:
            errs.append(c["id"] + ": unknown owner " + c["owner"])
        for o in c.get("also", []):
            if o not in cat["owners"]:
                errs.append(c["id"] + ": unknown also-owner " + o)
        if c["status"] not in STATUSES:
            errs.append(c["id"] + ": bad status " + c["status"])
        if c["status"] == "passing" and not c["passing"]:
            errs.append(c["id"] + ": status passing but no passing items")
        for e, items in c["items"].items():
            if e not in eras:
                errs.append(c["id"] + ": unknown era " + e)
            counts.append(len(items))
    counts.append(sum(len(v) for c in cat["categories"] for v in c["items"].values()))
    if 13 in counts:  # house rule: the number 13 appears nowhere
        errs.append("a count equals 13: add or merge an entry")
    blob = json.dumps(cat).lower()
    try:
        brands = json.load(open(os.path.join(HERE, "qa", "item_requirements.json")))["brands"]
        errs += ["brand name in catalog: " + b for b in brands
                 if b.strip() and re.search(r"\b" + re.escape(b.strip().lower()) + r"\b", blob)]
    except (OSError, KeyError):
        pass
    return errs


def main(a):
    cat = load()
    errs = validate(cat)
    for e in errs:
        print("ERROR", e)
    cs = cat["categories"]
    if "--gaps" in a:
        cs = [c for c in cs if c["status"] == "no_pipeline"]
    if "--owner" in a:
        o = a[a.index("--owner") + 1]
        cs = [c for c in cs if c["owner"] == o or o in c.get("also", [])]
    if "--era" in a:
        e = a[a.index("--era") + 1]
        for c in cs:
            if e in c["items"]:
                print(f"{c['id']:<18} {c['status']:<12} {', '.join(c['items'][e])}")
        return 1 if errs else 0
    for c in cs:
        print(f"P{c['priority']} {c['id']:<18} {c['status']:<12} {c['owner']:<18} {c['name']}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
