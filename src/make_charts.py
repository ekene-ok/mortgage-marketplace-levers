"""README charts: one message per chart, one highlight colour, direct labels.
Run twice for light and dark: python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
OUT.mkdir(exist_ok=True)
HL = b.PROJECT["mortgage-marketplace-levers"]
SRC = "made-up data, Harbourline Mortgages, six months with a four-week rate drop"
h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"].astype(float)


def k(v):
    sign = "-" if v < 0 else "+"
    v = abs(v)
    return f"{sign}\\${v / 1e6:.1f}M" if v >= 1e6 else f"{sign}\\${v / 1e3:.0f}K"


# Chart 1: which change paid off across fifty runs
rows = [("Cut paid leads only when advisors fall behind", "cap_when_behind"),
        ("Cut paid leads for the whole rush", "always_cap"),
        ("Hold advisor hours for renewals", "protect"),
        ("Shorten SDR qualification in the rush", "short_qual")]
vals = [h[f"seeds_{t}_share_positive"] * 50 for _, t in rows]
subs = [f"typical result {k(h[f'seeds_{t}_median'])} over six months" for _, t in rows]
fig, ax = b.chart(height=4.4, label_in=3.3)
b.hbar(ax, [r[0] for r in rows], vals, {0}, lambda v: f"{v:.0f} of 50", HL, xmax=50, sublabels=subs, room=0.3)
b.titles(fig, "Only one change beat leaving things alone in most runs",
         "Runs out of 50 in which each change earned more net income than the six months as they ran")
b.credit(fig, SRC + ", 50 runs")
b.save(fig, OUT / "01_which_change_paid.png")

# Chart 2: speed to lead
st = pd.read_csv(RES / "speed_to_lead.csv")
labels = ["Under 5 minutes", "5 to 15 minutes", "15 to 60 minutes", "Over an hour"]
vals = list(st.lead_to_submission * 100)
fig, ax = b.chart(height=3.9, label_in=1.9)
b.hbar(ax, labels, vals, {0}, lambda v: f"{v:.1f}%", HL, room=0.7)
b.titles(fig, "Leads called within five minutes applied almost three times as often",
         "Share of new leads that submitted an application, by time to the first call")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[0]:.1f}%", f"{vals[0] / vals[3]:.1f} times the over-an-hour group")
b.save(fig, OUT / "02_speed_to_lead.png")

# Chart 3: who paid for the rush in the renewal book
rb = pd.read_csv(RES / "renewal_book.csv")
labels = ["Before the rate drop", "During the rate drop", "Up to a month after", "One to three months after"]
vals = list(rb.reached_30_plus_days_out * 100)
subs = [f"{r:.0%} kept" for r in rb.retention]
fig, ax = b.chart(height=4.0, label_in=2.6)
b.hbar(ax, labels, vals, {3}, lambda v: f"{v:.0f}%", HL, xmax=100, sublabels=subs, room=0.35)
b.titles(fig, "Clients renewing after the rush were the ones advisors missed",
         "Share of renewing clients called at least 30 days before maturity, by when their mortgage matured")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[3]:.0f}%", "calls slipped during the rush")
b.save(fig, OUT / "03_renewals_reached_in_time.png")
print("charts saved")
