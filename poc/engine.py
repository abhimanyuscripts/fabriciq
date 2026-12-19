"""FabricIQ planning engine: forecast, purchase plan, dye-lot check, column mapping.

Plain pandas. No AI in here: every number the app shows is computed in this file.
"""
import difflib

import numpy as np
import pandas as pd

ROLL_M = 50   # metres per roll; purchases round up to whole rolls
WINDOW = 1    # festival effect covers the festival week and the week before
Z_95 = 1.65   # safety factor for about 95% in stock
FIELDS = ["date", "item", "size", "city", "qty"]


def to_week(dates):
    """Monday of the week each date falls in."""
    return pd.to_datetime(dates).dt.to_period("W-SUN").dt.start_time


def festival_map(festivals):
    """Week -> (festival, weeks before the festival). Uses each year's real date."""
    rows = []
    for fest, date in zip(festivals["festival"], pd.to_datetime(festivals["date"])):
        start = date.to_period("W-SUN").start_time
        for k in range(WINDOW + 1):
            rows.append((start - pd.Timedelta(weeks=k), fest, k))
    fm = pd.DataFrame(rows, columns=["week", "festival", "k"])
    return fm.sort_values("k").drop_duplicates("week").reset_index(drop=True)


def weekly(sales):
    s = sales.assign(week=to_week(sales["date"]))
    return s.groupby(["item", "week"], as_index=False)["qty"].sum()


def forecast(sales, festivals, weeks=16):
    """Weekly forecast per item = recent level x month pattern x festival uplift.

    The uplift is learned from past festivals and placed on this year's festival
    date, so a festival that moves (Diwali, Eid, Holi) moves the peak with it.
    """
    fm = festival_map(festivals)
    w = weekly(sales).merge(fm, on="week", how="left")
    w["month"] = w["week"].dt.month
    last = w["week"].max()
    future = pd.DataFrame({"week": pd.date_range(last + pd.Timedelta(weeks=1), periods=weeks, freq="W-MON")})
    future = future.merge(fm, on="week", how="left")

    out, uplifts = [], []
    for item, g in w.groupby("item"):
        g = g.sort_values("week")
        normal = g[g["festival"].isna()]
        month_idx = (normal.groupby("month")["qty"].mean() / normal["qty"].mean()).reindex(range(1, 13)).fillna(1.0)
        recent = normal.tail(8)
        level = (recent["qty"] / recent["month"].map(month_idx)).mean()

        up = {}
        for (fest, k), fg in g[g["festival"].notna()].groupby(["festival", "k"]):
            ratios = []
            for wk, q in zip(fg["week"], fg["qty"]):
                before = normal[(normal["week"] < wk) & (normal["week"] >= wk - pd.Timedelta(weeks=8))]
                if len(before):
                    ratios.append(q / before["qty"].mean())
            if ratios:
                up[(fest, int(k))] = float(np.mean(ratios))
                uplifts.append({"item": item, "festival": fest, "weeks_before": int(k),
                                "uplift": round(float(np.mean(ratios)), 2), "seen_times": len(ratios)})

        hist = g.set_index("week")["qty"]
        for wk, fest, k in zip(future["week"], future["festival"], future["k"]):
            factor = up.get((fest, int(k)), 1.0) if isinstance(fest, str) else 1.0
            out.append({"item": item, "week": wk,
                        "qty": int(round(level * month_idx[wk.month] * factor)),
                        "festival": fest if isinstance(fest, str) else "",
                        "same_week_last_year": int(hist.get(wk - pd.Timedelta(weeks=52), 0))})
    return pd.DataFrame(out), pd.DataFrame(uplifts, columns=["item", "festival", "weeks_before", "uplift", "seen_times"])


def purchase_plan(fc, bom, stock, suppliers, sales, prod_days=10, today=None):
    """What fabric to buy, how much, and the last day to order it."""
    today = pd.Timestamp(today) if today is not None else pd.Timestamp.today().normalize()
    need = fc.merge(bom, on="item")
    need["metres"] = need["qty"] * need["metres_per_piece"]
    hist = weekly(sales).merge(bom, on="item")
    hist["metres"] = hist["qty"] * hist["metres_per_piece"]
    weekly_std = hist.groupby(["fabric", "week"])["metres"].sum().groupby(level="fabric").std()
    sup = suppliers.set_index("fabric")

    rows = []
    for fabric, g in need.groupby("fabric"):
        g = g.groupby("week", as_index=False)["metres"].sum().sort_values("week")
        s = sup.loc[fabric]
        lots = stock[stock["fabric"] == fabric]
        in_stock = float(lots.loc[lots["status"] == "in_stock", "metres"].sum())
        on_order = float(lots.loc[lots["status"] == "on_order", "metres"].sum())
        safety = Z_95 * float(weekly_std.get(fabric, 0.0)) * np.sqrt(float(s["lead_days"]) / 7)
        demand = float(g["metres"].sum())
        gap = demand + safety - in_stock - on_order
        buy = max(np.ceil(gap / ROLL_M) * ROLL_M, float(s["min_order_m"])) if gap > 0 else 0.0

        short = g[g["metres"].cumsum() + safety > in_stock + on_order]
        runs_short = short["week"].iloc[0] if len(short) else pd.NaT
        order_by = runs_short - pd.Timedelta(days=int(s["lead_days"]) + int(prod_days)) if len(short) else pd.NaT
        if pd.isna(order_by):
            status = "Covered"
        elif order_by < today:
            status = f"Late by {(today - order_by).days} days: order now"
        elif order_by <= today + pd.Timedelta(days=7):
            status = "Order this week"
        else:
            status = "Order later"

        rows.append({"fabric": fabric, "status": status, "order_by": order_by, "runs_short": runs_short,
                     "need_m": round(demand), "safety_m": round(safety), "in_stock_m": round(in_stock),
                     "on_order_m": round(on_order), "buy_m": int(buy), "rolls": int(buy // ROLL_M),
                     "cost_inr": int(buy * float(s["price_per_m"])), "supplier": s["supplier"],
                     "lead_days": int(s["lead_days"])})
    plan = pd.DataFrame(rows)
    return plan.sort_values("order_by", na_position="last").reset_index(drop=True)


def allocate_lots(orders, bom, stock):
    """Check each open order against dye lots so no garment mixes two lots."""
    lots = stock[stock["status"] == "in_stock"].copy()
    lots["left"] = lots["metres"].astype(float)
    per_item = bom.set_index("item")
    out = []
    for _, o in orders.sort_values("due_date").iterrows():
        fabric = per_item.loc[o["item"], "fabric"]
        per = float(per_item.loc[o["item"], "metres_per_piece"])
        need = o["qty"] * per
        mine = lots[lots["fabric"] == fabric]
        fits = mine[mine["left"] >= need]
        if len(fits):
            i = fits["left"].idxmin()  # best fit: smallest lot that covers the order
            lots.loc[i, "left"] -= need
            status, plan_txt = "One lot", f"Cut all {int(o['qty'])} pcs from lot {lots.loc[i, 'lot_id']}"
        else:
            parts, left_pcs = [], int(o["qty"])
            for i in mine.sort_values("left", ascending=False).index:
                pcs = min(left_pcs, int(lots.loc[i, "left"] // per))
                if pcs > 0:
                    parts.append(f"{pcs} pcs from {lots.loc[i, 'lot_id']}")
                    lots.loc[i, "left"] -= pcs * per
                    left_pcs -= pcs
                if left_pcs == 0:
                    break
            status = "Needs more than one lot"
            plan_txt = ("Cut as separate batches: " + ", ".join(parts)) if parts else "No stock of this fabric"
            if left_pcs:
                plan_txt += f"; short {left_pcs} pcs ({left_pcs * per:,.0f} m)"
            plan_txt += f". Or buy one new lot of {need:,.0f} m so the whole order is one shade"
        out.append({"order": o["order_id"], "buyer": o["buyer"], "item": o["item"], "qty": int(o["qty"]),
                    "due": o["due_date"], "fabric": fabric, "metres_needed": round(need),
                    "status": status, "plan": plan_txt})
    return pd.DataFrame(out)


SYNONYMS = {
    "date": ["date", "vch date", "voucher date", "bill date", "invoice date", "dt"],
    "item": ["item", "item name", "particulars", "product", "style", "stock item", "description"],
    "size": ["size"],
    "city": ["city", "godown", "location", "branch", "store", "warehouse"],
    "qty": ["qty", "quantity", "billed qty", "pcs", "nos", "units"],
}


def guess_mapping(headers):
    """Rule-based column mapping, used when Claude is not connected."""
    scores = []
    for h in headers:
        hl = str(h).strip().lower()
        for field, syns in SYNONYMS.items():
            best = max(1.0 if (s == hl or s in hl.split()) else difflib.SequenceMatcher(None, hl, s).ratio()
                       for s in syns)
            scores.append((best, str(h), field))
    mapping, used = {}, set()
    for score, h, field in sorted(scores, reverse=True):
        if score >= 0.6 and h not in mapping and field not in used:
            mapping[h] = field
            used.add(field)
    return mapping


def apply_mapping(df, mapping):
    """Rename their columns to ours and clean dates and quantities like '12 Pcs'."""
    out = df.rename(columns={k: v for k, v in mapping.items() if k in df.columns})
    missing = [f for f in ["date", "item", "qty"] if f not in out.columns]
    if missing:
        raise ValueError("Could not find these columns: " + ", ".join(missing))
    for f in ["size", "city"]:
        if f not in out.columns:
            out[f] = ""
    out = out[FIELDS].copy()
    out["date"] = pd.to_datetime(out["date"], dayfirst=True, errors="coerce")
    out["qty"] = pd.to_numeric(out["qty"].astype(str).str.extract(r"(-?\d+(?:\.\d+)?)")[0], errors="coerce")
    out = out.dropna(subset=["date", "qty"])
    out["qty"] = out["qty"].astype(int)
    return out
