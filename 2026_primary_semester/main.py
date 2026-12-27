import pandas as pd

path = "data/clean_data/sjtu_canteen_"
d = pd.read_csv(path + "dish_daily.csv", parse_dates=["date"]).dropna(subset=["date"])
w = pd.read_csv(path + "daily_weather.csv", parse_dates=["date"]).drop_duplicates("date")

w["rain"] = "缺测"
w.loc[w.rainfall == 0, "rain"] = "无雨"
w.loc[w.rainfall > 0, "rain"] = "有雨"
w["type"] = w.is_weekend.map({0:"工作日", 1:"周末"}) + w.rain
d = d.merge(w[["date", "type"]])
d["supply"] = d.prep_qty + d.refill_qty
d["gap"] = abs(d.supply - d.demand_qty)

a = d[d.supply > 0].copy()
a["rank_score"] = a.groupby(["date", "canteen", "meal_type"]).demand_qty.rank(pct=True) * 100
means = a.pivot_table("rank_score", "dish_id", "type")
weights = w.type.value_counts(normalize=True)
s = d.groupby("dish_id").agg({"dish_name":"first", "supply":"sum", "demand_qty":"sum", "gap":"sum"})
s["score"] = (means * weights).sum(axis=1, skipna=False)
s["match"] = 100 * (1 - s.gap / (s.supply + s.demand_qty))
s.round(2).to_csv("results/score.csv", encoding="utf-8-sig")

plans = []
for (hall, meal), rows in d.groupby(["canteen", "meal_type"]):
    q = rows.pivot(index="date", columns="dish_id", values="demand_qty").ffill()
    total = q.sum(axis=1)
    error = pd.DataFrame()

    for i in range(11):
        pred = (i * total.shift(1) + (10 - i) * total.shift(7)) / 10
        error[i] = abs(pred - total)

    for day in pd.date_range("2014-12-01", "2015-02-01"):
        past = q[q.index < day]
        i = error[error.index < day].tail(14).mean().idxmin()
        n = (i * past.iloc[-1].sum() + (10 - i) * past.iloc[-7].sum()) / 10
        amount = past.tail(56).sum()
        plan = pd.DataFrame({"yesterday":past.iloc[-1]})
        plan["prediction"] = (n * (amount / amount.sum())).round()
        plan["date"] = day
        plan["meal_type"] = meal
        plan["w"] = i / 10
        plans.append(plan)

f = pd.concat(plans).reset_index()
f = f.merge(d[["date", "dish_id", "meal_type", "demand_qty"]], how="left")
f = f[f.demand_qty.notna() | (f.date == "2015-02-01")].copy()
f["dish_name"] = f.dish_id.map(s.dish_name)
f["old_error"] = abs(f.yesterday - f.demand_qty)
f["error"] = abs(f.prediction - f.demand_qty)
f.to_csv("results/forecast.csv", index=False, encoding="utf-8-sig")