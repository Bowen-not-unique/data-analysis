import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK JP"]
plt.rcParams["font.size"] = 12

green = "#187554"
gold = "#E4A139"
red = "#B34F26"
gray = "#92AD9E"

def save(name):
    plt.tight_layout()
    plt.savefig("figures/" + name + ".png", dpi=160, transparent=True)
    plt.close()

def bar(ax, data, colors, title, fmt="%.2f"):
    bars = ax.bar(data.index, data, color=colors, width=0.58)
    ax.bar_label(bars, fmt=fmt, padding=3)
    ax.set_title(title)
    ax.margins(y=0.22)

path = "data/clean_data/sjtu_canteen_"
d = pd.read_csv(path + "dish_daily.csv", parse_dates=["date"]).dropna(subset=["date"])
w = pd.read_csv(path + "daily_weather.csv", parse_dates=["date"])
t = pd.read_csv(path + "slot_traffic.csv")
s = pd.read_csv("results/score.csv", index_col="dish_id").dropna(subset=["score"])
f = pd.read_csv("results/forecast.csv", parse_dates=["date"]).dropna(subset=["demand_qty"])

d["supply"] = d.prep_qty + d.refill_qty
daily = w.groupby("date").first()
daily["txn_count"] = w.groupby("date").txn_count.sum()


pair = d[d.date == "2014-09-14"].set_index("dish_id")
pair = pair.loc[["S376", "S438"]].set_index("dish_name")

fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
bar(ax[0], pair.consumed_qty, [green, gold], "两样都卖完了 · 销量（份）", "%d")
bar(ax[1], pair.demand_qty, [green, gold], "销量加缺货 · 需求（份）", "%d")
save("03")


days = daily.dropna(subset=["temp_c", "rainfall", "wind"])
work = days[days.is_weekend == 0].txn_count / 10000
rest = days[days.is_weekend == 1].txn_count / 10000

box = plt.boxplot([work, rest], patch_artist=True,
                  medianprops={"color":"black"})
box["boxes"][0].set_facecolor("#88C7A6")
box["boxes"][1].set_facecolor("#FAC66B")
plt.xticks([1, 2], ["周一至周五", "周末"])
plt.ylabel("日交易量（万笔）")
plt.text(1.12, work.median(), round(work.median(), 2))
plt.text(2.12, rest.median(), round(rest.median(), 2))
save("04a")


days = days.join(d.groupby("date")[["consumed_qty", "demand_qty"]].sum())
rows = ["txn_count", "consumed_qty", "demand_qty"]
cols = ["is_weekend", "temp_c", "rainfall", "wind"]
r = days[rows + cols].corr().loc[rows, cols]

plt.imshow(r, cmap="RdYlGn", vmin=-0.5, vmax=0.5, aspect="auto")
plt.xticks(range(4), ["周末", "气温", "降雨量", "风速"])
plt.yticks(range(3), ["交易笔数", "菜品销量", "需求份数"])

for i in range(3):
    for j in range(4):
        v = round(r.iloc[i, j], 2) + 0.0
        color = "black"
        if v < -0.35:
            color = "white"
        plt.text(j, i, "%.2f" % v, ha="center", va="center", color=color)

plt.colorbar(orientation="horizontal", pad=0.17)
save("04b")


daily["week"] = daily.is_weekend.map({0:"工作日", 1:"周末"})
daily["rain"] = "缺测"
daily.loc[daily.rainfall == 0, "rain"] = "无雨"
daily.loc[daily.rainfall > 0, "rain"] = "有雨"
daily["type"] = daily.week + daily.rain

a = d[d.supply > 0].join(daily[["week", "rain", "type"]], on="date")
group = a.groupby(["date", "canteen", "meal_type"])
a["score"] = group.demand_qty.rank(pct=True) * 100
a["sales"] = group.consumed_qty.rank(pct=True) * 100

bun = a[a.dish_id == "S376"].set_index("date")
fields = ["demand_qty", "score"]
g = pd.concat([bun.groupby("rain")[fields].mean(),
               bun.groupby("week")[fields].mean()])
g = g.loc[["无雨", "有雨", "工作日", "周末"]]

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
bar(ax[0], g.demand_qty, [gold, red, gold, red], "水煎包日均需求（份）")
bar(ax[1], g.score, green, "水煎包同餐平均得分")
save("05")


early = a[a.date < "2014-12-01"]
late = a[a.date >= "2014-12-01"]

sales = early.groupby(["canteen", "meal_type", "dish_id"]).consumed_qty.mean()
old = sales.groupby(["canteen", "meal_type"]).rank(pct=True)
old = old.groupby("dish_id").mean() * 100

weights = early.drop_duplicates("date").type.value_counts(normalize=True)
means = early.pivot_table("score", "dish_id", "type")
new = (means * weights).sum(axis=1, skipna=False)

later = late.groupby("dish_id").sales.mean()

gap = pd.DataFrame({"按日均销量":abs(old-later),
                    "按同餐需求":abs(new-later)})
gap = gap.dropna().round(6)
wins = sum(gap["按同餐需求"] < gap["按日均销量"])

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
sample = gap.loc["S376"].copy()
sample.index = ["销量分 %.1f" % old["S376"],
                "偏好分 %.1f" % new["S376"]]

bar(ax[0], sample, [gold, green],
    "水煎包 · 与后两月 %.1f 分的差距" % later["S376"], "%.1f")
bar(ax[1], gap.mean(), [gold, green],
    "全部平均分差 · %d / %d 道菜更接近" % (wins, len(gap)))
save("06")


two = bun.loc[["2014-11-19", "2014-11-26"]]
two.index = ["11 月 19 日", "11 月 26 日"]

left = two[["consumed_qty", "leftover_qty"]]
left.columns = ["售出", "剩余"]

match = 100 * (1 - abs(two.supply - two.demand_qty) /
               (two.supply + two.demand_qty))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
left.plot.bar(ax=ax[0], rot=0, color=[green, gold],
              title="水煎包销量与剩余（份）")
ax[0].set_ylim(0, 58)
ax[0].legend(ncol=2)

for bars in ax[0].containers:
    ax[0].bar_label(bars)

bar(ax[1], match, [gold, green], "水煎包备餐匹配度", "%.2f%%")
save("07")


fig, ax = plt.subplots(1, 2, figsize=(12, 5), width_ratios=[1, 2])

for p, start in [(ax[0], 30), (ax[1], 75)]:
    part = s[s.match >= start]
    p.scatter(part.match, part.score, s=15, color=green, alpha=0.6)
    p.axhline(s.score.median(), color=gold, linestyle="--")
    p.axvline(s.match.median(), color=gold, linestyle="--")

    for code, color in [("S376", red), ("Y196", "navy")]:
        p.scatter(s.loc[code, "match"], s.loc[code, "score"],
                  color=color, s=70, label=s.loc[code, "dish_name"])

    p.set_xlim(start, 90)
    p.set_xlabel("备餐匹配度（%）")
    p.set_title("%d%% 至 90%% · %d 道菜" % (start, len(part)))

ax[0].set_ylabel("偏好分")
ax[0].legend()
save("08")


slots = t.groupby("time_hhmm").txn_count.sum()
meals = d.groupby("meal_type")[["supply", "demand_qty"]].sum() / 10000
meals.columns = ["供给", "需求"]

fig, ax = plt.subplots(1, 3, figsize=(15, 4))

ax[0].plot(daily.txn_count.values, color=green)
ax[0].set_xticks([0, 30, 61, 91, 122],
                 ["9月", "10月", "11月", "12月", "1月"])
ax[0].set_title("每日交易量（笔）")

ax[1].plot(slots.index, slots, color=red)
ax[1].set_xticks(["07:00", "11:30", "17:30"])
ax[1].set_title("每十分钟累计交易量（笔）")

meals.loc[["早餐", "午餐", "晚餐"]].plot.bar(
    ax=ax[2], rot=0, color=[gold, green],
    xlabel="", title="三餐供需（万份）")
save("09")


day = daily[["weekday", "is_weekend"]].copy()
past = daily.sort_index().shift(1)

day["气温"] = pd.cut(past.temp_c, [0, 10, 20, 50], right=False)
day["雨量"] = pd.cut(past.rainfall, [-1, 0.01, 10, 150], right=False)
day["风速"] = pd.cut(past.wind, [0, 4, 6, 12], right=False)

loss = []

for key, rows in d.groupby(["canteen", "meal_type"]):
    real = rows.pivot(index="date", columns="dish_id", values="demand_qty")
    q = real.ffill()
    total = q.sum(axis=1)
    error = pd.DataFrame()

    for i in range(11):
        pred = (i * total.shift(1) + (10 - i) * total.shift(7)) / 10
        error[i] = abs(pred - total)

    if key == (2, "早餐"):
        weight = error.loc[:"2015-01-30"].tail(14).mean()

    for date in real.loc["2014-11"].index:
        history = q[q.index < date]
        amount = history.tail(56).sum()
        e = error[error.index < date].tail(14)
        plans = pd.DataFrame({"照昨天备餐":history.iloc[-1]})
        same = day.loc[e.index] == day.loc[date]

        for model, n in [("基本模型", 0), ("再加日历", 2), ("日历加天气", 5)]:
            i = e.mul(1 + same.iloc[:, :n].sum(axis=1), axis=0).sum().idxmin()
            y = (i * history.iloc[-1].sum() +
                 (10 - i) * history.iloc[-7].sum()) / 10
            plans[model] = (amount / amount.sum() * y).round()

        loss.append(plans.sub(real.loc[date], axis=0).abs())

validation = pd.concat(loss).mean()

fig, ax = plt.subplots(figsize=(9, 4))
bar(ax, validation, [gold, green, gray, gray],
    "11 月模型验证 · 平均绝对误差（份）")
save("10")


weight.index = weight.index / 10

plt.figure(figsize=(9, 4))
plt.plot(weight.index, weight, "o-", color=green)
plt.scatter(weight.idxmin(), weight.min(), color=red, s=90, zorder=3)
plt.xticks(weight.index)
plt.xlabel("昨天的权重 w")
plt.ylabel("整餐平均绝对误差（份）")
save("11")


keys = ["date", "dish_id", "meal_type"]
f = f.merge(d[keys + ["supply"]], on=keys)
last = f[f.dish_id == "S376"].sort_values("date").tail(14)

fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
ax[0].plot(last.supply.values, "o-", color=gold, label="原总供给")
ax[1].plot(last.prediction.values, "o-", color=green, label="建议备餐量")

for p in ax:
    p.plot(last.demand_qty.values, "o-", color="black", label="实际需求")
    p.set_xticks([0, 4, 8, 13], ["1月18日", "22日", "26日", "31日"])
    p.legend()

ax[0].set_ylabel("水煎包（份）")
save("12")


methods = f[["supply", "yesterday", "prediction"]].copy()
methods.columns = ["原总供给", "照昨天备", "模型建议"]

gap = methods.sub(f.demand_qty, axis=0).abs()
match = 100 * (1 - gap.sum() / methods.add(f.demand_qty, axis=0).sum())

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
bar(ax[0], gap.mean(), [gold, gray, green], "平均绝对误差（份）")
bar(ax[1], match, [gold, gray, green], "备餐匹配度（%）")
save("13")