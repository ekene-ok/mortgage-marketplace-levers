"""Write the six months as they actually ran (no changes to how the team worked) to data/.

Tables look like exports from a CRM and dialer: one row per lead, one per renewing mortgage,
and one per day of team capacity. All data is synthetic and seeded.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import simulate as s

OUT = Path(__file__).resolve().parents[1] / "data"


def main():
    OUT.mkdir(exist_ok=True)
    leads, ren, daily = s.run_policy(s.build_world())
    leads["created_at"] = s.START + leads.day.apply(lambda d: s.pd.Timedelta(days=int(d))) \
        + leads.minute_of_day.apply(lambda m: s.pd.Timedelta(minutes=int(480 + m)))
    leads[["lead_id", "created_at", "day", "source", "marketing_cost", "delay_min", "connected", "qualified",
           "served_day", "submitted", "funded"]].rename(columns={"delay_min": "minutes_to_first_call"}) \
        .to_csv(OUT / "leads.csv", index=False)
    ren = ren.assign(leave_risk=ren.leave_risk.round(2), value_at_risk=ren.value_at_risk.round(0))
    ren[["mortgage_id", "maturity_day", "balance", "ltv", "leave_risk", "value_at_risk", "contacted",
         "days_before_maturity", "reached_early", "retained", "heloc_refi"]].to_csv(OUT / "renewals.csv", index=False)
    daily.to_csv(OUT / "daily_capacity.csv", index=False)
    print(f"{len(leads):,} leads, {len(ren):,} renewals, {len(daily)} days written to {OUT}")


if __name__ == "__main__":
    main()
