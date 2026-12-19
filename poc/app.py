"""FabricIQ proof of concept: AI fabric purchase planner for garment factories."""
import datetime
import hashlib
import hmac
import math
import os
import threading
import time
from pathlib import Path

import pandas as pd
import streamlit as st

import ai
import engine

DATA = Path(__file__).parent / "data"
TABLES = ["sales", "stock", "bom", "suppliers", "festivals", "orders"]

st.set_page_config(page_title="FabricIQ · Fabric purchase planner", page_icon="🧵", layout="wide")
st.markdown("<style>.block-container{padding-top:2.2rem;max-width:1250px}</style>", unsafe_allow_html=True)


def setting(name, default=None):
    """A value from the environment or Streamlit secrets (Community Cloud provides both)."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except Exception:  # no secrets file, e.g. when running locally
        return default


PER_VISITOR = int(setting("CLAUDE_CALLS_PER_VISITOR", 15))
PER_DAY = int(setting("CLAUDE_CALLS_PER_DAY", 200))
COOLDOWN_S = float(setting("CLAUDE_COOLDOWN_SECONDS", 5))
APP_PASSWORD = setting("APP_PASSWORD")

# Password gate: on only when APP_PASSWORD is set, e.g. in the deployed app's secrets
if APP_PASSWORD and not st.session_state.get("authed"):
    st.title("FabricIQ")
    st.caption("Fabric purchase planner for garment factories. Enter the team password to open it.")
    tries = st.session_state.get("pw_tries", 0)
    if tries >= 5:
        st.error("Too many wrong passwords. Reload the page to try again.")
        st.stop()
    pw = st.text_input("Password", type="password")
    if pw:
        if hmac.compare_digest(pw.encode(), str(APP_PASSWORD).encode()):
            st.session_state["authed"] = True
            st.rerun()
        st.session_state["pw_tries"] = tries + 1
        time.sleep(1)  # slows down guessing
        st.error("Wrong password.")
    st.stop()


@st.cache_resource(show_spinner="Creating sample data")
def ensure_sample_data():
    """Create the sample data on first run, e.g. on a fresh deploy without the data folder."""
    if not (DATA / "sales.csv").exists():
        import sample_data
        sample_data.make(DATA)
    return True


@st.cache_data
def load():
    return {name: pd.read_csv(DATA / f"{name}.csv") for name in TABLES}


@st.cache_resource
def claude_shared():
    """Shared by every visitor of this server: today's request count and saved answers."""
    return {"lock": threading.Lock(), "day": None, "used": 0, "answers": {}}


class LimitReached(Exception):
    pass


def claude_allowed(on_app_key):
    """Per-visitor cap, a short gap between requests, and a daily cap on the app's own key."""
    ss = st.session_state
    if ss.get("claude_calls", 0) >= PER_VISITOR:
        return f"You have used all {PER_VISITOR} Claude requests for this visit."
    wait = COOLDOWN_S - (time.time() - ss.get("claude_last", 0.0))
    if wait > 0:
        return f"Please wait {math.ceil(wait)} seconds before the next Claude request."
    if on_app_key:
        shared = claude_shared()
        with shared["lock"]:
            today = datetime.date.today()
            if shared["day"] != today:
                shared["day"], shared["used"] = today, 0
            if shared["used"] >= PER_DAY:
                return "Today's Claude limit for this app is used up. Try again tomorrow."
            shared["used"] += 1
    ss["claude_calls"] = ss.get("claude_calls", 0) + 1
    ss["claude_last"] = time.time()
    return None


def claude_cached(kind, payload, call, on_app_key):
    """Reuse the answer to an identical request; otherwise call Claude within the limits."""
    shared = claude_shared()
    key = hashlib.sha256(f"{kind}\n{payload}".encode()).hexdigest()
    with shared["lock"]:
        if key in shared["answers"]:
            return shared["answers"][key], True
    blocked = claude_allowed(on_app_key)
    if blocked:
        raise LimitReached(blocked)
    result = call()
    with shared["lock"]:
        if len(shared["answers"]) >= 500:
            shared["answers"].pop(next(iter(shared["answers"])))
        shared["answers"][key] = result
    return result, False


def fmt_date(s):
    return pd.to_datetime(s).dt.strftime("%d %b %Y").fillna("-")


def status_style(value):
    """Red = act now, amber = this week, green = fine."""
    value = str(value)
    if value.startswith("Late") or value == "Needs more than one lot":
        return "background-color:#fde2e4;color:#9b1c31"
    if value.startswith("Order this week"):
        return "background-color:#fff4cc;color:#7a5b00"
    return "background-color:#e6f4ea;color:#1e6b3a"


ensure_sample_data()
d = load()
sales = st.session_state.get("sales_override", d["sales"])

with st.sidebar:
    st.header("Plan settings")
    weeks = st.slider("Plan for the next (weeks)", 4, 52, 16, help="How far ahead to forecast demand and buy fabric.")
    prod_days = st.number_input("Production days (cutting to packing)", 1, 60, 10,
                                help="Fabric must arrive this many days before the week it is needed.")
    st.divider()
    st.subheader("AI (Claude)")
    key = st.text_input("Claude API key (optional)", type="password",
                        help="Not needed if the app already has a key. Used only by Import your data and Ask FabricIQ.")
    api_key = key or None
    on_app_key = api_key is None
    claude_ready = bool(api_key or os.environ.get("ANTHROPIC_API_KEY"))
    st.caption("Status: " + ("connected" if claude_ready else "not connected; the planner works without it"))
    usage_note = st.empty()
    if "sales_override" in st.session_state:
        st.success("Using your imported sales file")
        if st.button("Back to sample data"):
            del st.session_state["sales_override"]
            st.rerun()

fc, uplifts = engine.forecast(sales, d["festivals"], weeks)
plan = engine.purchase_plan(fc, d["bom"], d["stock"], d["suppliers"], sales, prod_days)
lots = engine.allocate_lots(d["orders"], d["bom"], d["stock"])

plan_view = plan.assign(order_by=fmt_date(plan["order_by"]), runs_short=fmt_date(plan["runs_short"])).rename(columns={
    "fabric": "Fabric", "status": "Status", "order_by": "Order by", "runs_short": "Runs short (week of)",
    "need_m": "Need (m)", "safety_m": "Safety stock (m)", "in_stock_m": "In stock (m)", "on_order_m": "On order (m)",
    "buy_m": "Buy (m)", "rolls": "Rolls of 50 m", "cost_inr": "Cost (₹)", "supplier": "Supplier",
    "lead_days": "Lead time (days)"})
urgent = plan[plan["status"].str.contains("Late|this week")]

# Header: what this is, in plain words
st.title("FabricIQ")
st.markdown("##### Fabric purchase planner for garment factories")
st.write("FabricIQ reads a factory's sales, stock and supplier data, forecasts demand with festivals included, "
         "and tells the owner **which fabric to buy, how much, and the last day to order it**.")

s1, s2, s3 = st.columns(3)
with s1.container(border=True):
    st.markdown("**1 · Data in**")
    st.caption("Sales, stock, suppliers and open orders from Tally or Excel. This demo uses sample data.")
with s2.container(border=True):
    st.markdown("**2 · Forecast**")
    st.caption("Weekly demand for each item, with each festival's sales jump placed on this year's date.")
with s3.container(border=True):
    st.markdown("**3 · Action**")
    st.caption("Fabric to buy with order-by dates, plus a dye-lot check so no order mixes shades.")

st.subheader("At a glance")
k1, k2 = st.columns(2)
k3, k4 = st.columns(2)
with k1.container(border=True):
    st.metric("Fabrics to order this week", len(urgent),
              help="Fabrics whose last order date has passed or falls in the next 7 days.")
with k2.container(border=True):
    st.metric(f"Fabric to buy, next {weeks} weeks", f"{int(plan['buy_m'].sum()):,} m",
              help="Total of the Buy column in the purchase plan.")
with k3.container(border=True):
    st.metric("Cash needed for fabric", f"₹{plan['cost_inr'].sum() / 1e5:,.2f} lakh",
              help="Metres to buy × each supplier's price per metre.")
with k4.container(border=True):
    st.metric("Orders at dye-lot risk", int((lots["status"] != "One lot").sum()),
              help="Open orders that no single dye lot in stock can cover.")

t1, t2, t3, t4, t5 = st.tabs(["Purchase plan", "Demand forecast", "Dye-lot check", "Import your data",
                              "Ask FabricIQ (AI)"])

with t1:
    st.markdown("**What to buy, how much, and by when.** One row per fabric, most urgent first.")
    late = plan.loc[plan["status"].str.startswith("Late"), "fabric"].tolist()
    this_week = plan.loc[plan["status"] == "Order this week", "fabric"].tolist()
    if late:
        st.error("Order today, already late: " + ", ".join(late))
    if this_week:
        st.warning("Order this week: " + ", ".join(this_week))
    cols = ["Fabric", "Status", "Order by", "Buy (m)", "Rolls of 50 m", "Cost (₹)", "Supplier", "Lead time (days)",
            "Runs short (week of)", "Need (m)", "Safety stock (m)", "In stock (m)", "On order (m)"]
    st.dataframe(plan_view[cols].style.map(status_style, subset=["Status"])
                 .format({"Cost (₹)": "₹{:,.0f}", "Buy (m)": "{:,.0f}", "Need (m)": "{:,.0f}"}), hide_index=True)
    st.caption("How it is worked out: buy = forecast × metres per piece + safety stock − in stock − on order, "
               "rounded up to 50 m rolls and the supplier's minimum. Order by = the week stock runs short − "
               "supplier lead time − production days.")

with t2:
    st.markdown("**Demand forecast.** Pieces sold each week over the last year, then the forecast for the plan period.")
    item = st.selectbox("Item", sorted(fc["item"].unique()))
    hist = engine.weekly(sales)
    actual = hist[hist["item"] == item].set_index("week")["qty"].tail(52).rename("Actual sales")
    f = fc[fc["item"] == item].set_index("week")
    chart = pd.concat([actual, f["qty"].rename("Festival-aware forecast"),
                       f["same_week_last_year"].rename("Same week last year")], axis=1)
    st.line_chart(chart, color=["#2f3e9e", "#d62f5f", "#b3b7c9"], y_label="Pieces per week")
    st.caption("Festival dates move every year (Diwali can fall in October or November). The forecast puts each "
               "festival's learned sales jump on this year's date; copying 'same week last year' puts the peak "
               "in the wrong week.")
    peaks = f[f["festival"] != ""].reset_index()[["week", "festival", "qty", "same_week_last_year"]]
    if len(peaks):
        st.markdown("**Festival weeks in this plan**")
        st.dataframe(peaks.assign(week=fmt_date(peaks["week"])).rename(columns={
            "week": "Week of", "festival": "Festival", "qty": "Forecast (pcs)",
            "same_week_last_year": "Same week last year (pcs)"}), hide_index=True)
    st.markdown("**Festival sales jump learned from past sales**")
    st.dataframe(uplifts[uplifts["item"] == item].drop(columns="item").rename(columns={
        "festival": "Festival", "weeks_before": "Weeks before festival", "uplift": "Sales × normal week",
        "seen_times": "Times seen"}), hide_index=True)

with t3:
    st.markdown("**Dye-lot check.** Rolls from different dye lots differ slightly in shade, so one garment's panels "
                "must come from one lot. Every open order is checked against the lots in stock.")
    st.dataframe(lots.rename(columns={
        "order": "Order", "buyer": "Buyer", "item": "Item", "qty": "Pieces", "due": "Due", "fabric": "Fabric",
        "metres_needed": "Metres needed", "status": "Status", "plan": "What to do"})
        .style.map(status_style, subset=["Status"]), hide_index=True)
    st.markdown("**Fabric lots in stock and on order**")
    st.dataframe(d["stock"].rename(columns={"fabric": "Fabric", "lot_id": "Lot", "metres": "Metres",
                                            "status": "Status"}), hide_index=True)

with t4:
    st.markdown("**Import your data.** Upload a sales export from Tally or Excel, whatever its column names. "
                "FabricIQ maps the columns to its own format and can re-run the whole plan on your data.")
    up = st.file_uploader("Upload a sales export (Excel or CSV)", type=["xlsx", "csv"])
    if st.button("Try the sample messy Tally export"):
        st.session_state["import_file"] = str(DATA / "messy_sales_export.xlsx")
    src = up if up is not None else st.session_state.get("import_file")
    if src is not None:
        name = getattr(src, "name", str(src))
        raw = pd.read_csv(src) if name.endswith(".csv") else pd.read_excel(src)
        st.write(f"Their file: {len(raw):,} rows")
        st.dataframe(raw.head(), hide_index=True)
        sample = raw.head(5).to_csv(index=False)
        map_key = "map:" + hashlib.sha256(sample.encode()).hexdigest()
        if st.button("Map columns with Claude"):
            try:
                st.session_state[map_key], _ = claude_cached(
                    "map", sample, lambda: ai.map_columns(raw, api_key), on_app_key)
            except LimitReached as e:
                st.warning(str(e))
            except Exception as e:
                st.warning(ai.friendly_error(e))
        mapping = st.session_state.get(map_key)
        how = "Claude" if mapping else "built-in rules"
        if not mapping:
            mapping = engine.guess_mapping(raw.columns)
        st.write(f"Column mapping ({how})")
        st.dataframe(pd.DataFrame({"Their column": list(mapping), "Our field": list(mapping.values())}), hide_index=True)
        try:
            clean = engine.apply_mapping(raw, mapping)
            st.write(f"Converted {len(clean):,} rows")
            st.dataframe(clean.head(), hide_index=True)
            if st.button("Use this data for the plan"):
                st.session_state["sales_override"] = clean
                st.rerun()
        except ValueError as e:
            st.error(str(e))

with t5:
    st.markdown("**Ask FabricIQ.** Ask in Hindi or English. Claude answers only from the plan, forecast and dye-lot "
                "tables on this page, so every number comes from the planner, not from the AI.")
    st.caption(f"Each visitor gets {PER_VISITOR} Claude requests; a repeated question gets the saved answer.")
    examples = ["Which fabric must I order first, and why?", "अगले हफ्ते तक कौन सा कपड़ा order करना है?",
                "Which order has a dye-lot problem?"]
    picked = None
    for i, (col, example) in enumerate(zip(st.columns(3), examples)):
        if col.button(example, key=f"example_{i}"):
            picked = example
    if "chat" not in st.session_state:
        st.session_state["chat"] = []
    for role, text in st.session_state["chat"]:
        st.chat_message(role).write(text)
    q = st.chat_input("e.g. अगले festival के लिए कितना कपड़ा order करना है?") or picked
    if q:
        st.session_state["chat"].append(("user", q))
        st.chat_message("user").write(q)
        tables = {"purchase_plan": plan_view, "dye_lot_check": lots,
                  "weekly_forecast": fc.assign(week=fmt_date(fc["week"]))}
        payload = " ".join(q.lower().split()) + "\n" + "\n".join(
            f"{name}\n{df.to_csv(index=False)}" for name, df in tables.items())
        cached = False
        try:
            with st.spinner("Thinking"):
                answer, cached = claude_cached("ask", payload, lambda: ai.ask(q, tables, api_key), on_app_key)
        except LimitReached as e:
            answer = str(e)
        except Exception as e:
            answer = ai.friendly_error(e)
        st.session_state["chat"].append(("assistant", answer))
        st.chat_message("assistant").write(answer)
        if cached:
            st.caption("Same question as before, so this is the saved answer: no new Claude request.")

st.divider()
st.caption("Proof of concept on sample data. The plan's numbers are computed in code; "
           "Claude only maps messy files and explains the plan.")
usage_note.caption(f"Claude requests left this visit: "
                   f"{max(0, PER_VISITOR - st.session_state.get('claude_calls', 0))} of {PER_VISITOR}")
