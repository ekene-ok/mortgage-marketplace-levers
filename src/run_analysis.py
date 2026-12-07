"""Run the queries on the as-run data, compare the levers, and check what would change the answer.

Writes every number used in the README to results/. Run from the repo root:
    python src/generate_data.py && python src/run_analysis.py
"""
import os
from pathlib import Path
import sys

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import simulate as s

ROOT = Path(__file__).resolve().parents[1]
SQL, RES = ROOT / "sql", ROOT / "results"
SEEDS = range(2026, 2076)            # fifty different six-month runs for a range on the main comparisons


def compare(world, names=("As run", "Cap paid leads at capacity", "Cap paid leads only when advisors fall behind",
                          "Shorter SDR qualification in the rate drop", "Protect renewal hours")):
    out = {}
    for n in names:
        leads, ren, _ = s.run_policy(world, **s.POLICIES[n])
        out[n] = s.summarize(leads, ren, n)
    return out


def main():
    os.chdir(ROOT)
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.sql((SQL / "00_views.sql").read_text())
    q = {"funnel_by_period": "01_funnel_by_period.sql", "speed_to_lead": "02_speed_to_lead.sql",
         "capacity_by_period": "03_capacity_by_period.sql", "renewal_book": "04_renewal_book.sql",
         "value_at_risk": "05_value_at_risk.sql"}
    f = {k: con.sql((SQL / v).read_text()).df() for k, v in q.items()}
    for k, d in f.items():
        d.to_csv(RES / f"{k}.csv", index=False)

    # 1. The levers, on the same six months
    world = s.build_world()
    pol = pd.DataFrame([s.summarize(*s.run_policy(world, **p)[:2], n) for n, p in s.POLICIES.items()])
    pol["vs_as_run"] = pol.net_income - pol.loc[pol.policy == "As run", "net_income"].iloc[0]
    pol.to_csv(RES / "policy_comparison.csv", index=False)
    P = pol.set_index("policy")
    asrun, cap = P.loc["As run"], P.loc["Cap paid leads at capacity"]

    # 2. The extra paid leads bought in the rate drop: what they looked like on a marketing report, and what they cost
    extra = {
        "extra_paid_leads": asrun.leads - cap.leads,
        "extra_spend": asrun.marketing_spend - cap.marketing_spend,
        "extra_funded": asrun.funded - cap.funded,
    }
    extra["spend_per_extra_funded"] = extra["extra_spend"] / extra["extra_funded"]
    extra["new_lending_gain"] = asrun.net_new_lending - cap.net_new_lending
    extra["renewal_book_loss"] = cap.net_renewal_book - asrun.net_renewal_book
    extra["net_effect"] = extra["new_lending_gain"] - extra["renewal_book_loss"]
    pd.Series(extra).to_csv(RES / "extra_paid_leads.csv", header=["value"])

    # 3. Same comparison over fifty different six-month runs
    runs = []
    for seed in SEEDS:
        c = compare(s.build_world(seed))
        base_net = c["As run"]["net_income"]
        runs.append({"seed": seed,
                     "always_cap_minus_as_run": c["Cap paid leads at capacity"]["net_income"] - base_net,
                     "cap_when_behind_minus_as_run": c["Cap paid leads only when advisors fall behind"]["net_income"] - base_net,
                     "short_qual_minus_as_run": c["Shorter SDR qualification in the rate drop"]["net_income"] - base_net,
                     "protect_minus_as_run": c["Protect renewal hours"]["net_income"] - base_net})
    runs = pd.DataFrame(runs)
    runs.to_csv(RES / "seed_runs.csv", index=False)

    # 4. What would change the answer
    sens = []
    base = {k: getattr(s, k) for k in ["PAID_QUALITY_IN_SPIKE", "ADVISOR_HOURS", "SPIKE"]}
    for label, changes in [("Paid leads in the drop as good as usual", {"PAID_QUALITY_IN_SPIKE": 0.85}),
                           ("Four more advisors", {"ADVISOR_HOURS": 28 * 8 * 0.70}),
                           ("Rate drop lasts eight weeks", {"SPIKE": (63, 119)})]:
        for k, v in changes.items():
            setattr(s, k, v)
        c = compare(s.build_world())
        base_net = c["As run"]["net_income"]
        sens.append({"scenario": label,
                     "always_cap_minus_as_run": c["Cap paid leads at capacity"]["net_income"] - base_net,
                     "cap_when_behind_minus_as_run": c["Cap paid leads only when advisors fall behind"]["net_income"] - base_net,
                     "short_qual_minus_as_run": c["Shorter SDR qualification in the rate drop"]["net_income"] - base_net})
        for k, v in base.items():
            setattr(s, k, v)
    sens = pd.DataFrame(sens)
    sens.to_csv(RES / "what_would_change_it.csv", index=False)

    fp = f["funnel_by_period"].set_index("period")
    st = f["speed_to_lead"].set_index("time_to_first_call")
    cp = f["capacity_by_period"].set_index("period")
    rb = f["renewal_book"].set_index("maturity_period")
    var = f["value_at_risk"].set_index("fifth")
    h = {
        "leads_per_day_before": fp.loc["1 Before the rate drop", "leads_per_day"],
        "leads_per_day_drop": fp.loc["2 Rate drop", "leads_per_day"],
        "minutes_before": fp.loc["1 Before the rate drop", "median_minutes_to_first_call"],
        "minutes_drop": fp.loc["2 Rate drop", "median_minutes_to_first_call"],
        "submission_before": fp.loc["1 Before the rate drop", "lead_to_submission"],
        "submission_drop": fp.loc["2 Rate drop", "lead_to_submission"],
        "cost_per_funded_before": fp.loc["1 Before the rate drop", "marketing_cost_per_funded"],
        "cost_per_funded_drop": fp.loc["2 Rate drop", "marketing_cost_per_funded"],
        "funded_per_day_before": fp.loc["1 Before the rate drop", "funded_per_day"],
        "funded_per_day_drop": fp.loc["2 Rate drop", "funded_per_day"],
        "submission_under_5": st.loc["1 Under 5 min", "lead_to_submission"],
        "submission_over_hour": st.loc["4 Over an hour", "lead_to_submission"],
        "connect_under_5": st.loc["1 Under 5 min", "connect_rate"],
        "connect_over_hour": st.loc["4 Over an hour", "connect_rate"],
        "sdr_load_drop": cp.loc["2 Rate drop", "leads_vs_sdr_capacity"],
        "advisor_renewal_share_before": cp.loc["1 Before the rate drop", "advisor_share_on_renewals"],
        "advisor_renewal_share_drop": cp.loc["2 Rate drop", "advisor_share_on_renewals"],
        "reached_early_later": rb.loc["4 Later", "reached_30_plus_days_out"],
        "retention_later": rb.loc["4 Later", "retention"],
        "retention_before": rb.loc["1 Before the rate drop", "retention"],
        "top_fifth_value_share": var.loc[1, "share_of_value_at_risk"],
        "net_as_run": asrun.net_income, "net_cap": cap.net_income,
        "net_short_qual": P.loc["Shorter SDR qualification in the rate drop", "net_income"],
        "net_protect": P.loc["Protect renewal hours", "net_income"],
        "net_cap_protect": P.loc["Cap paid leads and protect renewal hours", "net_income"],
        "cap_gain": cap.net_income - asrun.net_income,
        "short_qual_loss": asrun.net_income - P.loc["Shorter SDR qualification in the rate drop", "net_income"],
        "protect_loss": asrun.net_income - P.loc["Protect renewal hours", "net_income"],
        "cap_spend_saved": extra["extra_spend"], "cap_funded_lost": extra["extra_funded"],
        "spend_per_extra_funded": extra["spend_per_extra_funded"],
        "extra_new_lending_gain": extra["new_lending_gain"], "extra_renewal_loss": extra["renewal_book_loss"],
        "short_qual_submission": P.loc["Shorter SDR qualification in the rate drop", "lead_to_submission"],
        "short_qual_reached_early": P.loc["Shorter SDR qualification in the rate drop", "renewals_reached_early"],
        "as_run_reached_early": asrun.renewals_reached_early, "cap_reached_early": cap.renewals_reached_early,
        "as_run_retention": asrun.renewal_retention, "cap_retention": cap.renewal_retention,
        "seed_runs": len(runs),
        "net_cap_when_behind": P.loc["Cap paid leads only when advisors fall behind", "net_income"],
        "cap_when_behind_gain": P.loc["Cap paid leads only when advisors fall behind", "vs_as_run"],
        "cap_when_behind_spend_saved": asrun.marketing_spend - P.loc["Cap paid leads only when advisors fall behind", "marketing_spend"],
        "cap_when_behind_funded": P.loc["Cap paid leads only when advisors fall behind", "funded"],
        "as_run_funded": asrun.funded,
        "cap_when_behind_reached_early": P.loc["Cap paid leads only when advisors fall behind", "renewals_reached_early"],
    }
    for col, tag in [("always_cap_minus_as_run", "always_cap"), ("cap_when_behind_minus_as_run", "cap_when_behind"),
                     ("short_qual_minus_as_run", "short_qual"), ("protect_minus_as_run", "protect")]:
        h[f"seeds_{tag}_median"] = runs[col].median()
        h[f"seeds_{tag}_p10"] = runs[col].quantile(0.10)
        h[f"seeds_{tag}_p90"] = runs[col].quantile(0.90)
        h[f"seeds_{tag}_share_positive"] = (runs[col] > 0).mean()
    h["seeds_when_behind_beats_always"] = (runs.cap_when_behind_minus_as_run > runs.always_cap_minus_as_run).mean()
    for _, r in sens.iterrows():
        for col, tag in [("always_cap_minus_as_run", "always_cap"), ("cap_when_behind_minus_as_run", "cap_when_behind"),
                         ("short_qual_minus_as_run", "short_qual")]:
            h[f"sens_{tag}_{r.scenario}"] = r[col]
    pd.Series(h, name="value").to_csv(RES / "headline_numbers.csv", index_label="metric")
    for k, v in h.items():
        print(f"{k:55s} {v:,.4f}")


if __name__ == "__main__":
    main()
