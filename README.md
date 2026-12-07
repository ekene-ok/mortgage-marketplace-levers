# What should an online mortgage lender do when a rate drop floods it with leads?

**In one line:** cut paid leads only on days advisors fall behind. That paid off in 43 of 50 runs, while cutting for the whole rush or shortening qualification lost money almost every time.

Harbourline Mortgages is a made-up online lender in Toronto. One team calls new leads and also calls clients whose mortgage is up for renewal. For four weeks, rates drop: leads double, many are rate shoppers, and renewing clients start shopping too. I followed every lead and renewal, then replayed the six months 50 times under different choices.

## What I found

- **The rush slowed first calls.** Leads went from 287 to 562 a day, and the typical wait for a first call from 4 to 22 minutes. Leads called within five minutes applied almost three times as often as those left an hour
- **Renewals paid for it later.** Advisors spent 18% of their time on renewals before the rush and almost none during it. Clients renewing one to three months later got fewer early calls, and only 77% stayed
- **A cut for the whole rush usually lost money.** While advisors keep up, rush leads earn more than they cost. That cut lost money in 46 of 50 runs
- **A cut only when advisors fall behind won.** It beat the whole-rush cut in every run
- **A shorter qualification call backfired.** It sent more leads to advisors who were already full, and lost about \$3.1M in every run

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_which_change_paid_dark.png">
  <img alt="Only one change beat leaving things alone in most runs" src="charts/01_which_change_paid.png">
</picture>

**How to read it:** each bar counts the runs, out of 50, where that change earned more than the six months as they ran. The smaller text gives the typical gain or loss.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_renewals_reached_in_time_dark.png">
  <img alt="Clients renewing after the rush were the ones advisors missed" src="charts/03_renewals_reached_in_time.png">
</picture>

**How to read it:** each bar is the share of renewing clients called at least 30 days before their mortgage ends, grouped by when it ends.

## What I'd do

1. **Cut paid leads the day after advisors fall behind.** That means more than 10 qualified leads waiting, or a renewal due within 35 days with no call yet
2. **Leave SDR qualification alone when advisors are full.** Add advisor hours instead. With four more advisors, the cut never needed to switch on
3. **Call renewals in order of value at risk.** The top fifth of clients holds 37% of it ([daily levers guide](docs/daily_levers.md))

## Why it matters

Over six months, the cut added about \$76K in a typical run and \$267K or more when advisors fell far behind. In an eight-week rate drop it adds about \$2.2M, and when advisors keep up it costs almost nothing.

## Words used here

- **SDR:** makes the first call and checks a lead is a real prospect
- **Advisor:** takes a qualified lead to an application, and calls renewing clients
- **Renewal:** the end of a mortgage term, when a client can stay or switch lenders
- **Value at risk:** what a renewing client is worth, times the chance they leave
- **Net income:** money from funded loans, kept renewals and add-ons, minus marketing

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/simulate.py` (seed 2026) builds six months, January to June 2027: 60,015 leads and 5,200 renewing mortgages. `src/generate_data.py` writes the months as they ran to `data/` as three CRM-style tables: `leads.csv`, `renewals.csv` and `daily_capacity.csv`. All data is synthetic.

**How the team works:**
- SDRs can call about 330 leads a day quickly. Above 85% of that, the median wait for a first call rises exponentially
- Connect rates fall with the wait, from about 66% under five minutes to 32% after an hour
- 24 advisors have about 134 call hours a day. A qualified lead takes 1.6 hours and a renewal call 0.5. New leads come first; renewals get what's left
- A qualified lead's chance of applying falls by 15% for each day it waits, and it's lost after five days
- Renewal outreach opens 60 days before maturity. A client called 30 or more days out keeps 35% of their chance of leaving; a late call keeps 75%; no call keeps all of it. Large balances and clients maturing during or soon after the drop are more likely to leave
- Net income: \$3,200 per funded loan, \$2,100 per kept renewal, \$1,500 per HELOC or refinance (offered to clients reached early with more than 40% equity)

**The rate drop (weeks 10 to 13):** paid leads 2.2 times normal, organic 1.6, partner 1.4. Paid leads cost \$80 instead of \$55, and qualify at 62% of the usual rate.

### Method

1. `sql/01_funnel_by_period.sql` to `sql/05_value_at_risk.sql` describe the six months as they ran
2. `src/run_analysis.py` replays the same six months under each policy, with the same leads and clients, then repeats the main comparison over 50 different six-month runs (seeds 2026 to 2075)
3. It also reruns the comparison with paid rush leads as good as usual, with four more advisors, and with an eight-week drop

### The six months as they ran

| Period | Leads a day | Median minutes to first call | Lead to submission | Marketing cost per funded loan |
|---|---|---|---|---|
| Before the rate drop | 287 | 4.3 | 14.2% | \$328 |
| Rate drop | 562 | 22.1 | 8.6% | \$849 |
| After | 288 | 4.3 | 14.1% | \$334 |

| Time to first call | Connect rate | Lead to submission |
|---|---|---|
| Under 5 minutes | 65.9% | 14.5% |
| 5 to 15 minutes | 61.4% | 13.0% |
| 15 to 60 minutes | 50.8% | 9.2% |
| Over an hour | 31.6% | 5.1% |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_speed_to_lead_dark.png">
  <img alt="Leads called within five minutes applied almost three times as often" src="charts/02_speed_to_lead.png">
</picture>

### Policies on the same six months

| Policy | Net income | Against as run | Funded | Renewals called early | Renewals kept |
|---|---|---|---|---|---|
| As run | \$25.92M | | 5,955 | 82.9% | 81.3% |
| Cut paid leads only when advisors fall behind | \$26.75M | +\$825K | 6,000 | 100% | 84.9% |
| Cut paid leads for the whole rush | \$26.33M | +\$410K | 5,722 | 100% | 84.9% |
| Cut for the whole rush and hold renewal hours | \$26.30M | +\$383K | 5,722 | 97.6% | 84.7% |
| Hold 12% of advisor hours for renewals due soon | \$25.08M | -\$844K | 5,549 | 93.7% | 84.2% |
| Shorter SDR qualification in the rush | \$22.80M | -\$3.12M | 5,149 | 58.0% | 77.5% |

These six months were a bad case for the as-run approach, because advisors fell far behind. That's why the gains here sit above the typical run.

In this run, the 7,852 extra paid leads from not cutting cost \$617K and produced 233 more funded loans, or \$2,649 of marketing per loan. On a marketing report that looks profitable. It added \$128K of new-lending income but cost \$538K in the renewal book.

### Over 50 runs

| Policy | Median against as run | 10th to 90th percentile | Runs ahead of as run |
|---|---|---|---|
| Cut paid leads only when advisors fall behind | +\$76K | -\$4K to +\$267K | 43 |
| Cut paid leads for the whole rush | -\$243K | -\$386K to -\$75K | 4 |
| Hold advisor hours for renewals | -\$531K | -\$736K to -\$344K | 0 |
| Shorter SDR qualification in the rush | -\$3.12M | -\$3.34M to -\$2.87M | 0 |

### What would change the answer

| Scenario | Cut when behind | Cut for the whole rush | Shorter qualification |
|---|---|---|---|
| Paid rush leads as good as usual | +\$3.33M | +\$3.06M | -\$0.91M |
| Four more advisors | \$0 | -\$0.55M | -\$2.42M |
| Rate drop lasts eight weeks | +\$2.17M | +\$1.80M | -\$3.96M |

The cut matters more the longer advisors stay full. With enough advisors, it never switches on, and paid spend in the rush pays for itself.

### Limitations

- The data is synthetic and the team's behaviour is a model with stated assumptions, so the results show how the levers interact and not what a real lender would see
- Net income per loan and per renewal is a single average; real margins vary by product and term
- Lead sources don't compete for the same buyers here, and rate shoppers don't come back later

### How to run it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/run_analysis.py
python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
python -m pytest tests
```

### Repo contents

| Path | What it holds |
|---|---|
| `src/simulate.py` | The seeded six months, the team's capacity and each policy |
| `src/generate_data.py` | Writes the months as they ran to CRM-style tables |
| `sql/` | DuckDB queries on those tables, numbered in order |
| `src/run_analysis.py` | Policy comparison, 50-run ranges and what would change the answer |
| `src/make_charts.py`, `src/brand_style.py` | Charts in light and dark |
| `results/` | Every number in this README |
| `docs/daily_levers.md` | The daily signals, what to do when they trip, and the weekly review |
| `tests/` | Checks that the pipeline reproduces the findings |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest

</details>
