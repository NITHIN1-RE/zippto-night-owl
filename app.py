import pandas as pd, streamlit as st
st.title("Zippto Night Owl: 00:00-04:00 IST")
o = pd.read_csv("data/orders.zip", compression="zip")
utc = o.created_at.str.endswith("Z")
ts = pd.to_datetime(o.created_at, utc=True, format="mixed")
ist = pd.Series(index=o.index, dtype="datetime64[ns]")
ist[utc] = (ts[utc] + pd.Timedelta(hours=5, minutes=30)).dt.tz_localize(None)
ist[~utc] = pd.to_datetime(o.loc[~utc, "created_at"])
o["ist"] = ist
o = o.drop_duplicates("order_id")
o = o[~o.is_test]
mp = {"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru",
"mumbai":"Mumbai","bombay":"Mumbai","gurugram":"Gurugram",
"gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
o["city_clean"] = o.city.str.strip().str.lower().map(mp)
d = o[(o.status=="DELIVERED") & (o.ist>="2026-09-28")].copy()
d["hour"] = d.ist.dt.hour
d["band"] = pd.cut(d.hour, [-1,3,7,11,15,19,23],
    labels=["00-04","04-08","08-12","12-16","16-20","20-24"])
d["week"] = ((d.ist-pd.Timestamp("2026-09-28")).dt.days//7)+1
cost = pd.read_csv("data/cost_rider_by_hour.csv")
d = d.merge(cost, on="hour")
exp = pd.read_csv("data/experiment_assignment.csv")
d = d.merge(exp, on="customer_id", how="left")
d["margin_pre_store"] = 0.22*(d.gmv-d.discount)+d.delivery_fee-d.rider_cost_per_order-7
city = st.sidebar.multiselect("City", sorted(d.city_clean.unique()), default=sorted(d.city_clean.unique()))
band = st.sidebar.multiselect("Hour band", list(d.band.cat.categories), default=list(d.band.cat.categories))
week = st.sidebar.multiselect("Week", sorted(d.week.unique()), default=sorted(d.week.unique()))
grp = st.sidebar.multiselect("Experiment group", sorted(d.experiment_group.dropna().unique()), default=sorted(d.experiment_group.dropna().unique()))
f = d[d.city_clean.isin(city) & d.band.isin(band) & d.week.isin(week) & d.experiment_group.isin(grp)]
c1,c2,c3,c4 = st.columns(4)
c1.metric("Orders", f"{len(f):,}")
c2.metric("GMV", f"Rs {f.gmv.sum():,.0f}")
c3.metric("AOV", f"Rs {f.gmv.mean():.0f}")
c4.metric("Margin/order pre-store", f"Rs {f.margin_pre_store.mean():.2f}")
st.caption("Night margin after store cost: subtract Rs 70.23/night order (16 stores x 56 nights x Rs 2,300 / 29,343).")
st.subheader("Orders by week and hour band")
st.line_chart(f.groupby(["week","band"], observed=True).size().unstack(fill_value=0))
st.subheader("Drill-down by city")
st.dataframe(f.groupby("city_clean").agg(orders=("gmv","size"), gmv=("gmv","sum"), aov=("gmv","mean"), margin=("margin_pre_store","mean")).round(2))
st.dataframe(f.head(100))
