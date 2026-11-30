# Data dictionary and analysis rules

The project uses five synthetic CSV tables in `data/raw/`. Primary IDs are numeric and preserved for relational joins.

| Table | Row grain | Primary key | Foreign keys |
|---|---|---|---|
| `households` | One household registration | `household_id` | — |
| `donors` | One donor profile | `donor_id` | — |
| `programs` | One program | `program_id` | — |
| `donations` | One donation transaction | `donation_id` | `donor_id`, `program_id` |
| `assistance` | One assistance delivery | `assistance_id` | `household_id`, `program_id` |

## Measures and interpretation

- **Registered households**: distinct `household_id` values in the household table.
- **Households reached**: distinct registered household IDs appearing in assistance. A household with multiple deliveries is counted once for coverage.
- **Delivery events**: assistance rows. These are not unique people or households.
- **Coverage**: households reached divided by registered households in the group.
- **Verification lag**: verified date minus delivery date in days; negative intervals are a quality issue.
- **Program target reach**: distinct households with a program delivery divided by the program target. Values above 100% indicate recorded reach exceeded the target, not necessarily successful outcomes.
- **Donation currency**: source donations can be PKR or USD. Raw amounts must be grouped by currency. Python analysis can calculate an illustrative PKR equivalent with a configured flat rate; use dated FX rates for finance work.
- **Aid value and budget**: modeled PKR values, not audited costs or reconciled cash disbursement.
- **Poverty ranking**: categories are grouped as supplied. In the report they are ordered by median monthly household income; this does not independently validate eligibility or poverty status.

## Cleaning policy

`ngo-analysis clean` writes `*_cleaned.csv` files and leaves raw CSVs unchanged. It trims and normalizes selected text, maps known district aliases, parses dates, coerces malformed numeric values to missing, and flags children counts that are at least the family size by setting them missing. Negative assistance values and donation amounts are set missing. Missing income and child counts remain missing, because zero would imply a known value. The default flat USD conversion rate is illustrative and configurable.

## Known limitations

The source is simulated and is not calibrated to population totals. It has no household-member detail, validated poverty measure, aid eligibility history, or accounting reconciliation. Treat every finding as an analysis exercise rather than evidence of real-world impact.
