#!/usr/bin/env python3
"""Seat-vs-usage check for AI tools.

Reads one row per person per tool (see templates/usage.csv) and prints a
recommendation for each row plus a summary. Standard library only.

    python3 plan_check.py usage.csv [--rates rates.json] [--json]

Each row is either a seat (a flat monthly plan) or usage-based (API /
pay-as-you-go). For every row the script works out the usage-based cost of
what that person actually did in the window, compares it with the flat price,
and says what to do: reclaim, downgrade, move to usage, keep, upgrade, or
move to a seat.

Prices change. Every price used comes from your CSV or your rates file, never
from this script, so check them against the vendor's pricing page first.
"""

import argparse
import csv
import json
import sys

DEFAULTS = {
    # a seat used on fewer than this many days in 30 is idle
    "idle_days": 4,
    # usage-based cost below this share of the seat price: the seat is too much
    "move_to_usage_ratio": 0.6,
    # usage-based cost above this multiple of the seat price: the seat is a deal
    "great_deal_ratio": 1.5,
    # this many rate-limit hits in 30 days means the person is outgrowing the plan
    "limit_hits_upgrade": 3,
    # usage-based spend above this multiple of a seat price: a seat would be cheaper
    "move_to_seat_ratio": 1.2,
}


def num(value, default=0.0):
    if value is None:
        return default
    text = str(value).strip().replace("$", "").replace(",", "")
    if text == "":
        return default
    try:
        return float(text)
    except ValueError:
        return default


def usage_cost(row, rates):
    """Usage-based cost of the window: an explicit figure wins, else tokens x rates."""
    explicit = str(row.get("usage_cost_30d", "")).strip()
    if explicit:
        return num(explicit), "given"
    model = (row.get("model") or "").strip()
    tokens_in = num(row.get("input_tokens_30d"))
    tokens_out = num(row.get("output_tokens_30d"))
    if not (tokens_in or tokens_out):
        return None, "no usage data"
    rate = rates.get("models", {}).get(model)
    if not rate:
        return None, f"no rate for model '{model}'"
    cost = tokens_in / 1e6 * num(rate.get("input_per_mtok")) + tokens_out / 1e6 * num(rate.get("output_per_mtok"))
    cached = num(row.get("cached_input_tokens_30d"))
    if cached and "cached_input_per_mtok" in rate:
        cost += cached / 1e6 * num(rate["cached_input_per_mtok"])
    return cost, f"tokens x {model} rates"


def judge(row, rates, t):
    billing = (row.get("billing") or "seat").strip().lower()
    seat_price = num(row.get("seat_price"))
    active = num(row.get("active_days_30d"), default=-1)
    hits = num(row.get("limit_hits_30d"))
    cheaper_price = num(row.get("cheaper_plan_price"), default=0)
    cost, basis = usage_cost(row, rates)
    out = {
        "user": row.get("user", ""),
        "tool": row.get("tool", ""),
        "plan": row.get("plan", ""),
        "billing": billing,
        "current_monthly": seat_price if billing == "seat" else (cost or 0.0),
        "usage_cost_30d": None if cost is None else round(cost, 2),
        "cost_basis": basis,
        "action": "",
        "why": "",
        "monthly_after": None,
    }

    if billing == "seat":
        if seat_price <= 0:
            out.update(action="check", why="no seat price in the row")
            return out
        if 0 <= active < t["idle_days"]:
            out.update(action="reclaim", monthly_after=0.0,
                       why=f"active {active:g} of 30 days; under {t['idle_days']} counts as idle")
            return out
        if hits >= t["limit_hits_upgrade"]:
            out.update(action="upgrade", monthly_after=seat_price,
                       why=f"hit the plan's limits {hits:g} times in 30 days; price the next tier, or route the heavy work to usage-based")
            return out
        if cost is None:
            out.update(action="keep (unverified)", monthly_after=seat_price,
                       why=f"seat is in use ({active:g} days) but there is no usage data to compare: {basis}")
            return out
        ratio = cost / seat_price
        if ratio < t["move_to_usage_ratio"]:
            if cheaper_price and cheaper_price < seat_price:
                # stay on a seat (people keep the app they work in); counted at
                # the cheaper plan's price, the conservative saving
                out.update(action="downgrade", monthly_after=round(cheaper_price, 2),
                           why=f"usage is worth ${cost:,.2f} against a ${seat_price:,.2f} seat ({ratio:.0%}); the ${cheaper_price:,.2f} plan covers it, pay-as-you-go would be ~${cost:,.2f}")
            else:
                out.update(action="move to usage", monthly_after=round(cost, 2),
                           why=f"usage is worth ${cost:,.2f} against a ${seat_price:,.2f} seat ({ratio:.0%}); paying per use is cheaper")
            return out
        if ratio > t["great_deal_ratio"]:
            out.update(action="keep (good deal)", monthly_after=seat_price,
                       why=f"usage would cost ${cost:,.2f} pay-as-you-go, {ratio:.1f}x the seat")
            return out
        out.update(action="keep", monthly_after=seat_price,
                   why=f"near break-even ({ratio:.0%} of the seat); the flat price buys predictability")
        return out

    # usage-based row
    if cost is None:
        out.update(action="check", why=basis)
        return out
    if seat_price > 0 and (row.get("interactive") or "").strip().lower() in ("yes", "y", "true", "1"):
        if cost > seat_price * t["move_to_seat_ratio"]:
            out.update(action="move to seat", monthly_after=seat_price,
                       why=f"${cost:,.2f} of interactive usage against a ${seat_price:,.2f} seat; confirm the seat's limits cover it")
            return out
    out.update(action="keep usage", monthly_after=round(cost, 2),
               why="pay-as-you-go is the cheaper or the only fit" if seat_price else "automated or no seat to compare")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("usage_csv")
    ap.add_argument("--rates", help="JSON with per-model token rates (see templates/rates.json)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    for key, value in DEFAULTS.items():
        ap.add_argument("--" + key.replace("_", "-"), type=float, default=value)
    args = ap.parse_args()

    rates = {}
    if args.rates:
        with open(args.rates, encoding="utf-8") as f:
            rates = json.load(f)
    thresholds = {k: getattr(args, k) for k in DEFAULTS}

    with open(args.usage_csv, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]
    results = [judge(r, rates, thresholds) for r in rows]

    now = sum(r["current_monthly"] or 0 for r in results)
    after = sum(r["monthly_after"] if r["monthly_after"] is not None else (r["current_monthly"] or 0) for r in results)
    summary = {
        "rows": len(results),
        "monthly_now": round(now, 2),
        "monthly_after": round(after, 2),
        "monthly_difference": round(now - after, 2),
        "actions": {},
        "rates_as_of": rates.get("as_of"),
        "thresholds": thresholds,
    }
    for r in results:
        summary["actions"][r["action"]] = summary["actions"].get(r["action"], 0) + 1

    if args.json:
        json.dump({"summary": summary, "rows": results}, sys.stdout, indent=2)
        print()
        return

    print(f"{'user':<16} {'tool':<14} {'plan':<12} {'now':>9} {'usage':>9}  action")
    for r in results:
        usage = "-" if r["usage_cost_30d"] is None else f"${r['usage_cost_30d']:,.2f}"
        print(f"{r['user'][:16]:<16} {r['tool'][:14]:<14} {r['plan'][:12]:<12} ${r['current_monthly'] or 0:>8,.2f} {usage:>9}  {r['action']}")
        print(f"{'':<16}   {r['why']}")
    print()
    print(f"Monthly now:   ${summary['monthly_now']:,.2f}")
    print(f"Monthly after: ${summary['monthly_after']:,.2f}  (difference ${summary['monthly_difference']:,.2f})")
    print("Actions: " + ", ".join(f"{k} {v}" for k, v in sorted(summary["actions"].items())))
    if rates.get("as_of"):
        print(f"Token rates as of {rates['as_of']}; check them against current pricing pages.")


if __name__ == "__main__":
    main()
