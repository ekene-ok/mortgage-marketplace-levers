"""Made-up mortgage marketplace for Harbourline, a fictional online mortgage lender in Toronto.

Six months of new-mortgage leads and a book of mortgages coming up for renewal share one team:
SDRs call new leads first and qualify them, then advisors take qualified leads to an application.
Advisors also call clients whose mortgage is renewing. In weeks 10 to 13, rates drop: leads jump,
more of them are rate shoppers, and renewing clients start shopping too.

build_world() draws everything random once (seeded), so every policy below faces the same
leads and the same clients. run_policy() plays the six months day by day under one set of choices.
"""
import numpy as np
import pandas as pd

SEED = 2026
DAYS = 182
START = pd.Timestamp("2027-01-04")
SPIKE = (63, 91)                       # rate drop: weeks 10 to 13

# Lead arrivals per day (normal, during the rate drop)
ORGANIC = (70, 1.6)
PARTNER = (40, 1.4)
PAID = (175, 2.2)
PAID_COST = (55.0, 80.0)               # cost per paid lead rises when every lender bids at once
PARTNER_FEE = 20.0

# Team capacity
SDR_LEADS_PER_DAY = {"full": 330, "short": 470}   # first calls the SDR team handles quickly
ADVISOR_HOURS = 24 * 8 * 0.70                     # 24 advisors, 70% of the day on call or ready
HOURS_PER_QUALIFIED_LEAD = 1.6
HOURS_PER_RENEWAL = 0.5
RENEWAL_DUE_SOON = 45                             # protected hours go to clients maturing within 45 days
RENEWAL_WINDOW = 60                               # renewal outreach opens 60 days before maturity
EARLY_DAYS = 30                                   # reached at least 30 days out: before they start shopping
RISK_IF_EARLY, RISK_IF_LATE = 0.35, 0.75          # share of leave risk that remains after an early or late call

# Conversion
QUALITY = {"Organic": 1.0, "Partner": 1.05, "Paid": 0.85}
PAID_QUALITY_IN_SPIKE = 0.62                      # rate shoppers
QUALIFY = 0.40
SHORT_QUAL_PASS, SHORT_QUAL_SUBMIT = 1.15, 0.80   # lighter screening passes more leads, fewer apply
SUBMIT, FUND = 0.60, 0.78
WAIT_DECAY = 0.85                                 # a qualified lead's chance to submit falls each day it waits
MAX_WAIT = 5

# Money (net income per event, Canadian dollars)
NET_NEW_FUNDED = 3200.0
NET_RENEWAL_KEPT = 2100.0
NET_HELOC_REFI = 1500.0
HELOC_TAKE_UP = 0.15                              # reached clients with plenty of equity who add a HELOC or refinance

N_RENEWALS = 5200


def build_world(seed=SEED):
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(DAYS):
        spike = SPIKE[0] <= d < SPIKE[1]
        for src, (base, lift) in [("Organic", ORGANIC), ("Partner", PARTNER), ("Paid", PAID)]:
            n = rng.poisson(base * (lift if spike else 1.0))
            for k in range(n):
                rows.append((d, src, k))
    leads = pd.DataFrame(rows, columns=["day", "source", "order"])
    n = len(leads)
    for col in ["u_connect", "u_qual", "u_sub", "u_fund"]:
        leads[col] = rng.random(n)
    leads["z_delay"] = rng.normal(0, 0.8, n)
    leads["minute_of_day"] = rng.integers(0, 600, n)
    leads.insert(0, "lead_id", np.arange(1, n + 1))

    r = pd.DataFrame({
        "mortgage_id": np.arange(1, N_RENEWALS + 1),
        "maturity_day": rng.integers(40, DAYS, N_RENEWALS),
        "balance": np.round(np.exp(rng.normal(np.log(480_000), 0.35, N_RENEWALS)), -3),
        "ltv": np.round(rng.uniform(0.30, 0.85, N_RENEWALS), 3),
        "u_keep": rng.random(N_RENEWALS), "u_heloc": rng.random(N_RENEWALS),
    })
    in_shopping_window = (r.maturity_day >= SPIKE[0]) & (r.maturity_day < SPIKE[1] + 60)
    r["leave_risk"] = 0.30 + 0.20 * (r.balance > 650_000) + 0.15 * in_shopping_window
    return leads, r


def run_policy(world, cap_paid=False, renewal_reserve=0.0, renewal_order="maturity", short_qual_in_spike=False,
               cap_when_behind=False):
    """Play the six months under one set of choices.

    cap_paid: hold paid leads to what the SDR team can call quickly, every day.
    cap_when_behind: the same cap, but only on days after advisors fell behind
        (qualified leads left waiting, or a renewal due within 35 days still not called).
    """
    leads, ren = world[0].copy(), world[1].copy()
    n = len(leads)
    day, src, order_ = leads.day.to_numpy(), leads.source.to_numpy(), leads["order"].to_numpy()
    z, u_c, u_q, u_s, u_f = (leads[c].to_numpy() for c in ["z_delay", "u_connect", "u_qual", "u_sub", "u_fund"])
    kept = np.ones(n, bool)
    delay = np.full(n, np.nan)
    conn, qual, served, sub, fund = (np.full(n, np.nan) for _ in range(5))
    quality = np.array([QUALITY[x] for x in src])
    is_paid = src == "Paid"
    day_start = np.searchsorted(day, np.arange(DAYS + 1))

    mat = ren.maturity_day.to_numpy()
    ren["value_at_risk"] = ren.leave_risk * 0.65 * NET_RENEWAL_KEPT * ren.balance / 480_000 \
        + (ren.ltv < 0.6) * HELOC_TAKE_UP * NET_HELOC_REFI
    prio = np.argsort(mat, kind="stable") if renewal_order == "maturity" \
        else np.argsort(-ren.value_at_risk.to_numpy(), kind="stable")
    contacted_day = np.full(len(ren), np.nan)
    queue, daily, behind = [], [], False

    for d in range(DAYS):
        spike = SPIKE[0] <= d < SPIKE[1]
        short = short_qual_in_spike and spike
        cap = SDR_LEADS_PER_DAY["short" if short else "full"]
        idx = np.arange(day_start[d], day_start[d + 1])
        if cap_paid or (cap_when_behind and behind):
            free = (~is_paid[idx]).sum()
            allowed = max(0, int(0.9 * cap) - free)
            drop = idx[is_paid[idx] & (order_[idx] >= allowed)]
            kept[drop] = False
            idx = idx[kept[idx]]
        load = len(idx) / cap
        median = 4.0 if load <= 0.85 else min(4.0 * np.exp(2.0 * (load - 0.85)), 1440.0)
        dl = np.minimum(median * np.exp(z[idx]), 2880.0)
        c = u_c[idx] < 0.28 + 0.40 * np.exp(-dl / 45.0)
        q = quality[idx].copy()
        if spike:
            q[is_paid[idx]] = PAID_QUALITY_IN_SPIKE
        qq = c & (u_q[idx] < QUALIFY * q * (SHORT_QUAL_PASS if short else 1.0))
        delay[idx], conn[idx], qual[idx] = np.round(dl, 1), c, qq
        queue.extend((i, d, SHORT_QUAL_SUBMIT if short else 1.0) for i in idx[qq])

        open_mask = np.isnan(contacted_day) & (mat - d >= 0) & (mat - d <= RENEWAL_WINDOW)

        def call_renewals(budget, due_soon_only=False):
            m = open_mask & ((mat - d <= RENEWAL_DUE_SOON) if due_soon_only else True)
            k = int(budget // HOURS_PER_RENEWAL)
            pick = prio[m[prio]][:k]
            contacted_day[pick] = d
            open_mask[pick] = False
            return len(pick) * HOURS_PER_RENEWAL

        hours = ADVISOR_HOURS
        used_ren = call_renewals(hours * renewal_reserve, due_soon_only=True)
        hours -= used_ren
        used_leads, kept_queue = 0.0, []
        for i, arrived, mult in queue:
            waited = d - arrived
            if used_leads + HOURS_PER_QUALIFIED_LEAD <= hours:
                used_leads += HOURS_PER_QUALIFIED_LEAD
                ok = u_s[i] < SUBMIT * mult * WAIT_DECAY ** waited
                served[i], sub[i], fund[i] = d, ok, ok and u_f[i] < FUND
            elif waited < MAX_WAIT:
                kept_queue.append((i, arrived, mult))
            else:
                served[i], sub[i], fund[i] = -1, 0, 0
        queue = kept_queue
        used_ren += call_renewals(hours - used_leads)
        due_uncalled = int((np.isnan(contacted_day) & (mat - d > 0) & (mat - d <= 35)).sum())
        behind = len(queue) > 10 or due_uncalled > 0
        daily.append((d, len(idx), cap, round(load, 3), round(float(np.median(dl)) if len(idx) else 0, 1),
                      round(ADVISOR_HOURS, 1), round(used_leads, 1), round(used_ren, 1), len(queue), due_uncalled))

    for i, _, _ in queue:
        sub[i], fund[i] = 0, 0
    for a in (qual, sub, fund):
        a[kept & np.isnan(a)] = 0
    leads["kept"] = kept
    leads["delay_min"], leads["served_day"] = delay, served
    for name, a in [("connected", conn), ("qualified", qual), ("submitted", sub), ("funded", fund)]:
        leads[name] = pd.array(np.where(np.isnan(a), None, a == 1), dtype="boolean")

    ren["contacted_day"] = contacted_day
    contacted = ren.contacted_day.notna()
    ren["contacted"] = contacted
    ren["days_before_maturity"] = (ren.maturity_day - ren.contacted_day).where(contacted)
    ren["reached_early"] = contacted & (ren.days_before_maturity >= EARLY_DAYS)
    remaining = np.where(ren.reached_early, RISK_IF_EARLY, np.where(contacted, RISK_IF_LATE, 1.0))
    ren["retained"] = ren.u_keep > ren.leave_risk * remaining
    ren["heloc_refi"] = ren.reached_early & (ren.ltv < 0.6) & (ren.u_heloc < HELOC_TAKE_UP)

    in_spike = (leads.day >= SPIKE[0]) & (leads.day < SPIKE[1])
    leads["marketing_cost"] = np.where(~kept, 0.0, np.where(leads.source == "Paid",
                                       np.where(in_spike, PAID_COST[1], PAID_COST[0]),
                                       np.where(leads.source == "Partner", PARTNER_FEE, 0.0)))
    daily = pd.DataFrame(daily, columns=["day", "leads", "sdr_capacity", "load_vs_capacity", "median_minutes_to_first_call",
                                         "advisor_hours", "hours_on_new_leads", "hours_on_renewals", "qualified_waiting",
                                         "renewals_due_in_35_days_not_called"])
    return leads, ren, daily


def summarize(leads, ren, policy_name):
    kept = leads[leads.kept]
    funded = int(kept.funded.sum())
    retained = int(ren.retained.sum())
    heloc = int(ren.heloc_refi.sum())
    spend = float(kept.marketing_cost.sum())
    net = funded * NET_NEW_FUNDED + retained * NET_RENEWAL_KEPT + heloc * NET_HELOC_REFI - spend
    return {
        "policy": policy_name, "leads": len(kept), "marketing_spend": spend,
        "median_minutes_to_first_call": float(kept.delay_min.median()),
        "lead_to_submission": float(kept.submitted.mean()), "funded": funded,
        "renewals_reached_early": float(ren.reached_early.mean()), "renewal_retention": float(ren.retained.mean()),
        "heloc_refi": heloc, "net_income": net,
        "net_new_lending": funded * NET_NEW_FUNDED - spend,
        "net_renewal_book": retained * NET_RENEWAL_KEPT + heloc * NET_HELOC_REFI,
    }


POLICIES = {
    "As run": {},
    "Cap paid leads at capacity": {"cap_paid": True},
    "Shorter SDR qualification in the rate drop": {"short_qual_in_spike": True},
    "Protect renewal hours": {"renewal_reserve": 0.12, "renewal_order": "value"},
    "Cap paid leads and protect renewal hours": {"cap_paid": True, "renewal_reserve": 0.12, "renewal_order": "value"},
    "Cap paid leads only when advisors fall behind": {"cap_when_behind": True},
}
