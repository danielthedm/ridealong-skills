# Method

## The one formula

For a person on a flat plan:

    ratio = usage-based cost of what they did in 30 days / seat price per month

- ratio under 0.6: the seat is more than they need. Downgrade, or pay per use.
- 0.6 to 1.5: near break-even. Keep the seat. Predictable bills are worth something.
- over 1.5: the seat is a good deal. Keep it.

The 0.6 floor leaves room for error in the usage estimate, and for the fact that a seat also buys an app, memory, connectors and admin features that raw API calls don't. Don't move someone off a seat for a ratio of 0.9.

For someone working interactively on pay-as-you-go:

    if monthly spend > 1.2 x the seat price, a seat is probably cheaper,
    as long as the seat's limits cover how they work.

## Usage-based cost

    cost = input tokens / 1M x input rate
         + output tokens / 1M x output rate
         + cached input tokens / 1M x cached rate (if the vendor prices it)

Use the model the person actually uses. Agents and coding tools burn far more tokens than chat, so their ratio is usually high: heavy agent users are where seats pay off most.

If you only have a dollar figure (an invoice line, a ccusage total), put it in `usage_cost_30d` and skip the token columns.

## Columns in usage.csv

| Column | Meaning |
|---|---|
| user | person, or job name for automated work |
| tool | product name |
| plan | plan name as billed |
| billing | `seat` or `usage` |
| seat_price | monthly price per seat. For `usage` rows, the seat this person could move to (optional) |
| cheaper_plan_price | the next plan down, if one exists |
| active_days_30d | days with any use in the last 30 |
| limit_hits_30d | times they hit a rate or usage cap in the last 30 days |
| interactive | `yes` if a person is driving it, `no` for pipelines and agents running on their own |
| model | key into rates.json |
| input_tokens_30d, output_tokens_30d, cached_input_tokens_30d | token counts for the window |
| usage_cost_30d | dollar cost of the window, if known. Overrides the token math |

Annual seats: divide the annual price by 12.

## Thresholds

| Flag | Default | Why |
|---|---|---|
| --idle-days | 4 | Under one day a week is not a habit. Reclaim and reassign. |
| --move-to-usage-ratio | 0.6 | Leaves a margin for estimate error and seat-only features. |
| --great-deal-ratio | 1.5 | Above this, any change is likely to cost more. |
| --limit-hits-upgrade | 3 | Hitting a cap most weeks means the plan is costing them work time. |
| --move-to-seat-ratio | 1.2 | A seat needs a clear win to justify the switch effort. |

## Two kinds of saving

FinOps practice separates them, and it's worth saying which one each recommendation is:

- **Usage optimization:** use less, or stop paying for what isn't used. Reclaiming idle seats, killing duplicate tools, routing simple work to a cheaper model.
- **Rate optimization:** pay less for the same use. Right plan tier, seat versus usage, committed-use and volume discounts, batch and cached pricing.

Do usage first. There is no point negotiating a better rate on seats nobody opens.

## What this check doesn't do

It prices the plan, not the outcome. A seat that's "a good deal" by this math can still be spent on work that didn't need doing. Knowing what each dollar of AI spend produced needs the work itself, not just the bill.
