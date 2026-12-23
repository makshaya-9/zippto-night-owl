"""Step 3: live dashboard. Run: streamlit run app.py"""
import os
import pandas as pd, plotly.express as px, streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet(os.path.join(HERE, "outputs", "orders_clean.parquet"))
    d["week"] = pd.to_datetime(d.week).dt.strftime("%Y-%m-%d")
    return d

d = load()
st.title("Zippto Night Owl")
st.caption("Delivered orders, IST. Night = 00:00 to 04:00. Margin includes night store cost since 28 Sep 2026.")

for col, label in [("city", "City"), ("hour_band", "Hour band"), ("week", "Week starting"), ("grp", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()), placeholder="All")
    if pick:
        d = d[d[col].isin(pick)]
if d.empty:
    st.warning("No orders for these filters.")
    st.stop()

k = st.columns(6)
k[0].metric("Orders", f"{len(d):,}")
k[1].metric("GMV", f"₹{d.gmv.sum()/1e7:,.2f} Cr")
k[2].metric("AOV", f"₹{d.gmv.mean():,.0f}")
k[3].metric("Margin / order", f"₹{d.margin.mean():,.2f}")
k[4].metric("Repeat rate", f"{(d.customer_id.value_counts() >= 2).mean():.1%}")
k[5].metric("On-time", f"{d.on_time.mean():.1%}")

def summary(by):
    g = d.groupby(by).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                          margin_per_order=("margin", "mean"), on_time=("on_time", "mean"))
    g["on_time"] *= 100
    return g.round(2).reset_index()

weekly = summary("week")
a, b = st.columns(2)
a.plotly_chart(px.line(weekly, x="week", y="orders", title="Orders by week"), width="stretch")
b.plotly_chart(px.line(weekly, x="week", y="margin_per_order", title="Margin per order by week"), width="stretch")
st.plotly_chart(px.bar(d.groupby(["hour_band", "city"], as_index=False).margin.mean(),
                       x="hour_band", y="margin", color="city", barmode="group",
                       title="Margin per order by hour band and city"), width="stretch")

st.subheader("Drill-down: city → store → hour")
city = st.selectbox("City", sorted(d.city.unique()))
d = d[d.city == city]
st.dataframe(summary("store_id"), hide_index=True, width="stretch")
store = st.selectbox("Store", sorted(d.store_id.unique()))
d = d[d.store_id == store].assign(hour=lambda x: x.ts.dt.hour)
st.dataframe(summary("hour"), hide_index=True, width="stretch")
