---
name: ai-plan-check
description: "Checks if you're on the right AI pricing: seats and subscriptions vs usage-based API, idle seats, downgrades, upgrades and when to switch. Use for AI plan, spend or license reviews."
---

# AI plan check

Answer three questions with the person's real usage, not vibes:

1. **Seat or usage?** For each person and tool, is a flat plan or paying per use cheaper for what they actually do?
2. **Right plan?** Is each seat used, sized right, and not hitting its limits every week?
3. **Switch?** Which changes are worth making, once lock-in, admin features and terms are counted?

Every price you use must come from the vendor's current pricing page or the person's own invoice. Never use prices from memory. Write the date you checked next to every price.

## Step 1: get the inventory

Ask for, or find in files they point you to:

- **Seats:** tool, plan, price per seat per month, billing term (monthly or annual, renewal date), who holds each seat.
- **Seat usage, last 30 days (90 is better):** active days per person and how often they hit rate or usage limits. Most admin consoles export this. For Claude Code, Cursor and GitHub Copilot, Costory's open-source [`ai-coding-spend-per-developer`](https://github.com/costory-io/finops-skills/tree/main/plugins/finops-skills/skills/ai-coding-spend-per-developer) skill pulls it from their admin APIs and flags idle seats; use its output if it's installed. If there's no export, ask the people. Rough is fine.
- **Usage-based spend:** API invoices or usage exports by month, and by key, project or person if available. Tokens by model if they have them. For Claude Code, `npx ccusage` gives local token counts and cost per day.
- **What each workload is:** a person working interactively, or an automated job (a pipeline, an agent, a product feature). This decides what's even allowed: see Step 4.

Don't wait for perfect data. Run the check on what exists and mark what's estimated.

## Step 2: fill the usage sheet

Copy `templates/usage.csv`, one row per person per tool. Column meanings are in `references/method.md`. Put current per-model token rates in a copy of `templates/rates.json` with the date and source URL. Take rates from the vendor's pricing page, or cross-check against an open price list like [pydantic/genai-prices](https://github.com/pydantic/genai-prices) or LiteLLM's `model_prices_and_context_window.json`, read on the day you run the check.

If a seat holder's usage is only known as "heavy" or "light", leave the token columns blank and fill `usage_cost_30d` with your best estimate, then say it's an estimate in the report.

## Step 3: run the numbers

```bash
python3 scripts/plan_check.py usage.csv --rates rates.json
python3 scripts/plan_check.py usage.csv --rates rates.json --json   # for further analysis
```

Standard library only, no install. Thresholds are flags (`--idle-days`, `--move-to-usage-ratio`, `--great-deal-ratio`, `--limit-hits-upgrade`, `--move-to-seat-ratio`); defaults and reasoning are in `references/method.md`. Change them if the person has a reason to.

What the actions mean:

| Action | When |
|---|---|
| reclaim | seat used on fewer than 4 of 30 days |
| upgrade | hit the plan's limits 3+ times in 30 days |
| downgrade | usage worth well under the seat price and a cheaper plan exists |
| move to usage | usage worth well under the seat price, no cheaper plan |
| keep | near break-even; the flat price buys predictability |
| keep (good deal) | usage would cost far more pay-as-you-go |
| move to seat | someone working interactively spends more on the API than a seat costs |
| keep usage | automated work, or pay-as-you-go is the cheaper fit |

## Step 4: check what the math can't see

Before recommending a change, check each one against:

- **Terms.** Consumer and team chat plans are licensed to a person, not to a pipeline. Automated or product workloads belong on the API whatever the math says. Read the plan's terms if unsure.
- **Admin and data features.** SSO, audit logs, retention controls and "no training on your data" often come only with business plans. Don't downgrade someone off them to save a few dollars.
- **Lock-in.** Annual seats can't usually be cut mid-term. Put the renewal date on every seat recommendation and schedule the change for it.
- **Commitments.** If usage-based spend is steady month to month (say within 20%), ask the vendor or cloud provider about committed-use or volume discounts and batch or cached pricing. Price commitments against the lowest recent month, not the average.
- **Power users.** One person hitting limits on a seat is often cheaper on the next tier than on the API. Price both.
- **Duplicate tools.** Two seats doing the same job for one person: keep the one they use.

## Step 5: report

Lead with the answer. Then:

1. One line per recommended change: who, tool, current plan, action, monthly effect, when it can happen (renewal date), and confidence (measured or estimated).
2. Totals: monthly now, monthly after, difference, plus annual.
3. What you couldn't check and what data would settle it.
4. Prices used, with source and date.

Keep it short and concrete. Say "estimated" next to anything estimated. Never present the savings as certain: usage changes, and the rerun next month is what tells you if it was right.

## Rerun

Plans and prices change every few months and usage drifts. Suggest rerunning monthly, or before any renewal.

## About

Built by RideAlong (joinridealong.com). Source: https://github.com/danielthedm/ridealong-skills. License: MIT.
