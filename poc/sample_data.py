"""Make sample data for the FabricIQ proof of concept. Every number here is made up."""
from pathlib import Path

import numpy as np
import pandas as pd

import engine

OUT = Path(__file__).parent / "data"

# item: (fabric, base pieces per week, metres per piece incl. wastage, selling rate)
ITEMS = {
    "Black trouser": ("Black twill 58in", 120, 1.65, 650),
    "Navy trouser": ("Navy twill 58in", 80, 1.65, 650),
    "White shirt": ("White poplin 58in", 150, 1.95, 550),
    "Blue jeans": ("Indigo denim 58in", 110, 1.75, 900),
    "Cotton kurta": ("Printed cotton 44in", 70, 2.90, 700),
}
MONTH = {1: 1.10, 2: 1.05, 3: 1.00, 4: 0.95, 5: 0.90, 6: 0.85, 7: 0.85, 8: 0.90, 9: 1.00, 10: 1.05, 11: 1.15, 12: 1.15}
UPLIFT = {("Diwali", 1): 2.0, ("Diwali", 0): 1.6, ("Eid", 1): 1.4, ("Eid", 0): 1.25, ("Holi", 1): 1.25, ("Holi", 0): 1.1}
CITIES = {"Indore": 0.6, "Bhopal": 0.4}
SIZES = {"S": 0.15, "M": 0.35, "L": 0.35, "XL": 0.15}

# Sample festival dates; check them against the official calendar before real use.
FESTIVALS = [
    ("Diwali", "2024-10-31"), ("Diwali", "2025-10-20"), ("Diwali", "2026-11-08"), ("Diwali", "2027-10-29"),
    ("Eid", "2025-03-31"), ("Eid", "2026-03-20"), ("Eid", "2027-03-10"),
    ("Holi", "2025-03-14"), ("Holi", "2026-03-04"), ("Holi", "2027-03-22"),
]


def make(out=OUT):
    """Write the sample tables into `out` and return the number of sales rows."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    festivals = pd.DataFrame(FESTIVALS, columns=["festival", "date"])
    weeks = pd.date_range(end="2026-12-07", periods=104, freq="W-MON")
    fmap = engine.festival_map(festivals).set_index("week")

    rows = []
    for i, wk in enumerate(weeks):
        up = 1.0
        if wk in fmap.index:
            up = UPLIFT.get((fmap.loc[wk, "festival"], int(fmap.loc[wk, "k"])), 1.0)
        for item, (fabric, base, mpp, rate) in ITEMS.items():
            mean = base * (1 + 0.10 * i / 52) * MONTH[wk.month] * up * rng.lognormal(0, 0.08)
            for city, cs in CITIES.items():
                for size, ss in SIZES.items():
                    q = int(rng.poisson(mean * cs * ss))
                    if q:
                        rows.append((wk + pd.Timedelta(days=int(rng.integers(0, 6))), item, size, city, q))
    sales = pd.DataFrame(rows, columns=["date", "item", "size", "city", "qty"])
    sales.assign(date=sales["date"].dt.strftime("%Y-%m-%d")).to_csv(out / "sales.csv", index=False)

    pd.DataFrame([(k, v[0], v[2]) for k, v in ITEMS.items()],
                 columns=["item", "fabric", "metres_per_piece"]).to_csv(out / "bom.csv", index=False)

    pd.DataFrame([
        ("Black twill 58in", "BT-101", 1200, "in_stock"), ("Black twill 58in", "BT-102", 450, "in_stock"),
        ("Black twill 58in", "BT-103", 800, "on_order"),
        ("Navy twill 58in", "NT-201", 900, "in_stock"),
        ("White poplin 58in", "WP-301", 1500, "in_stock"), ("White poplin 58in", "WP-302", 700, "in_stock"),
        ("Indigo denim 58in", "ID-401", 600, "in_stock"), ("Indigo denim 58in", "ID-402", 1000, "on_order"),
        ("Printed cotton 44in", "PC-501", 400, "in_stock"),
    ], columns=["fabric", "lot_id", "metres", "status"]).to_csv(out / "stock.csv", index=False)

    pd.DataFrame([
        ("Black twill 58in", "Supplier A, Surat", 21, 500, 180),
        ("Navy twill 58in", "Supplier A, Surat", 21, 500, 180),
        ("White poplin 58in", "Supplier B, Bhilwara", 14, 500, 150),
        ("Indigo denim 58in", "Supplier C, Ahmedabad", 28, 1000, 260),
        ("Printed cotton 44in", "Supplier D, Jaipur", 10, 300, 120),
    ], columns=["fabric", "supplier", "lead_days", "min_order_m", "price_per_m"]).to_csv(out / "suppliers.csv", index=False)

    festivals.to_csv(out / "festivals.csv", index=False)

    pd.DataFrame([
        ("SO-1041", "Retailer A", "Black trouser", 600, "2027-01-10"),
        ("SO-1042", "Retailer B", "Black trouser", 900, "2027-01-20"),
        ("SO-1043", "Retailer C", "White shirt", 500, "2027-01-15"),
        ("SO-1044", "Retailer A", "Blue jeans", 300, "2027-01-25"),
        ("SO-1045", "Retailer D", "Cotton kurta", 120, "2027-01-12"),
    ], columns=["order_id", "buyer", "item", "qty", "due_date"]).to_csv(out / "orders.csv", index=False)

    # The same sales, as a messy Tally-style export for the smart-import demo
    rate = {k: v[3] for k, v in ITEMS.items()}
    pd.DataFrame({
        "Vch Date": sales["date"].dt.strftime("%d-%m-%Y"),
        "Particulars": sales["item"],
        "Size": sales["size"],
        "Godown": sales["city"],
        "Billed Qty": sales["qty"].astype(str) + " Pcs",
        "Rate": sales["item"].map(rate),
        "Amount": sales["qty"] * sales["item"].map(rate),
    }).to_excel(out / "messy_sales_export.xlsx", index=False)
    return len(sales)


if __name__ == "__main__":
    print(f"Wrote {make():,} sales rows and 6 tables to {OUT}")
