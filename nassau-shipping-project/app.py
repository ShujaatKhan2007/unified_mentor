import pandas as pd, plotly.express as px, streamlit as st
from analysis import load, routes, ABBR, F

st.set_page_config(page_title="Nassau Candy Shipping Routes", page_icon="🚚", layout="wide")
data = st.cache_data(load)()

st.title("Nassau Candy shipping route efficiency")
st.caption("Lead time is adjusted: the source ship dates are offset by years (raw gaps of 904–1642 days), "
           "so transit days = (raw gap − 904) mod 365. Confirm with the data owner before operational use.")
sb = st.sidebar
lo, hi = data["Order Date"].min().date(), data["Order Date"].max().date()
dates = sb.date_input("Order date range", (lo, hi), min_value=lo, max_value=hi)
regions = sb.multiselect("Region", sorted(data.Region.unique()))
states = sb.multiselect("State / Province", sorted(data["State/Province"].unique()))
modes = sb.multiselect("Ship mode", sorted(data["Ship Mode"].unique()))
thr = sb.slider("Delayed if lead time is over (days)", 0, 11, 5)
min_n = sb.slider("Minimum shipments per route", 1, 100, 20)

d = data
if len(dates) == 2:
    d = d[d["Order Date"].dt.date.between(*dates)]
for col, sel in [("Region", regions), ("State/Province", states), ("Ship Mode", modes)]:
    if sel:
        d = d[d[col].isin(sel)]
if d.empty:
    st.warning("No shipments match these filters. Widen the date range or clear a selector.")
    st.stop()

k = st.columns(4)
k[0].metric("Shipment lines", f"{len(d):,}")
k[1].metric("Orders", f"{d['Order ID'].nunique():,}")
k[2].metric("Average lead time", f"{d['Lead Time'].mean():.2f} days")
k[3].metric("Delay frequency", f"{(d['Lead Time'] > thr).mean():.1%}")
t1, t2, t3, t4 = st.tabs(["Route overview", "Geographic map", "Ship modes", "Route drill-down"])

with t1:
    by = st.radio("Route level", ["State Route", "Region Route"], horizontal=True)
    r = routes(d, by, thr, min_n)
    if r.empty:
        st.info("No route has enough shipments. Lower the minimum in the sidebar.")
    else:
        a, b = st.columns(2)
        a.subheader("Fastest 10 routes"); a.dataframe(r.head(10))
        b.subheader("Slowest 10 routes"); b.dataframe(r.tail(10).iloc[::-1])
        top = r.reset_index()
        fig = px.bar(top, x=by, y="Avg Days", color="Delayed %", color_continuous_scale="RdYlGn_r")
        st.plotly_chart(fig)
        st.subheader("Full leaderboard"); st.dataframe(r)
        st.download_button("Download leaderboard (CSV)", r.to_csv(), "routes.csv")

with t2:
    s = d.groupby("State/Province").agg(Shipments=("Order ID", "size"), Avg=("Lead Time", "mean"),
                                        Late=("Lead Time", lambda x: 100 * (x > thr).mean())).reset_index()
    s["Code"] = s["State/Province"].map(ABBR)
    metric = st.selectbox("Colour states by", ["Avg", "Late", "Shipments"],
                          format_func={"Avg": "Average days", "Late": "Delayed %", "Shipments": "Shipments"}.get)
    fig = px.choropleth(s.dropna(subset=["Code"]), locations="Code", locationmode="USA-states", scope="usa",
                        color=metric, color_continuous_scale="RdYlGn_r", hover_name="State/Province",
                        hover_data=["Shipments", "Avg", "Late"])
    for n, (lat, lon) in F.items():
        fig.add_scattergeo(lat=[lat], lon=[lon], text=n, name=n, mode="markers", marker=dict(size=11, symbol="diamond"))
    fig.update_layout(height=520, legend=dict(orientation="h"))
    st.plotly_chart(fig)
    st.caption("The map covers US states. Canadian provinces appear in the tables and bubble chart.")
    st.subheader("Bottlenecks: high volume and slow")
    fig = px.scatter(s, x="Shipments", y="Avg", size="Shipments", color="Late", hover_name="State/Province",
                     labels={"Avg": "Average days", "Late": "Delayed %"}, color_continuous_scale="RdYlGn_r")
    fig.add_hline(y=d["Lead Time"].mean(), line_dash="dash")
    st.plotly_chart(fig)
    st.dataframe(d.groupby("Region")["Lead Time"].agg(["size", "mean", "std"]).round(2))

with t3:
    m = d.groupby("Ship Mode").agg(Shipments=("Order ID", "size"), Avg_days=("Lead Time", "mean"),
        Delayed_pct=("Lead Time", lambda x: 100 * (x > thr).mean()), Avg_sales=("Sales", "mean"),
        Avg_product_cost=("Cost", "mean")).sort_values("Avg_days").round(2)
    st.dataframe(m)
    st.plotly_chart(px.box(d, x="Ship Mode", y="Lead Time", category_orders={"Ship Mode": list(m.index)}))
    st.caption("The dataset has no freight charge. Product cost is manufacturing cost, not shipping cost.")

with t4:
    st.subheader("State performance")
    state = st.selectbox("State / Province", sorted(d["State/Province"].unique()))
    x = d[d["State/Province"] == state]
    st.dataframe(routes(x, "State Route", thr, 1))
    st.subheader("Order shipment timelines (latest 30)")
    o = x.sort_values("Order Date", ascending=False).head(30).copy()
    o["Delivered"] = o["Order Date"] + pd.to_timedelta(o["Lead Time"].clip(lower=0.25), unit="D")
    fig = px.timeline(o, x_start="Order Date", x_end="Delivered", y="Order ID", color="Ship Mode",
                      hover_data=["Factory", "Lead Time"])
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig)
    st.caption("Bar end = order date + adjusted lead time. Same-day shipments are drawn as a short stub.")
    st.dataframe(x[["Order ID", "Order Date", "Ship Date", "Ship Mode", "Factory", "City", "Raw Lead Time", "Lead Time"]])
