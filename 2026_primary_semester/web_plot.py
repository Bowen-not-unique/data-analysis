import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK JP"]
plt.rcParams["font.size"] = 12
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
green, gold, gray = "#187554", "#E4A139", "#91A89C"
meals = ["早餐", "午餐", "晚餐"]

def save(name):
    plt.tight_layout()
    plt.savefig("charts/" + name + ".png", dpi=135)
    plt.close()

def bar(ax, data, title, color=green, fmt="%.0f"):
    bars = ax.bar(data.index, data, color=color, width=0.65)
    ax.bar_label(bars, fmt=fmt, padding=3)
    ax.margins(y=0.22)
    ax.set_title(title)

path = "data/clean_data/sjtu_canteen_"
d = pd.read_csv(path + "dish_daily.csv", parse_dates=["date"]).dropna(subset=["date"])
w = pd.read_csv(path + "daily_weather.csv", parse_dates=["date"])
t = pd.read_csv(path + "slot_traffic.csv")
s = pd.read_csv("results/score.csv", index_col="dish_id").sort_index()
f = pd.read_csv("results/forecast.csv", parse_dates=["date"])

d["supply"] = d.prep_qty + d.refill_qty
d["short"] = d.demand_qty - d.consumed_qty
d["gap"] = abs(d.supply - d.demand_qty)
daily = w.drop_duplicates("date").set_index("date")
daily["rain"] = "缺测"
daily.loc[daily.rainfall == 0, "rain"] = "无雨"
daily.loc[daily.rainfall > 0, "rain"] = "有雨"
daily["week"] = daily.is_weekend.map({0:"工作日", 1:"周末"})
daily["type"] = daily.week + daily.rain
m = d.groupby("meal_type").sum(numeric_only=True).loc[meals]

plan = f[f.date == "2015-02-01"].pivot(index="dish_id", columns="meal_type", values="prediction")
plan = plan.loc[s.index, meals]
keys = ["date", "dish_id", "meal_type"]
test = f.dropna(subset=["demand_qty"]).merge(d[keys + ["supply", "canteen"]], on=keys)
errors = test.groupby("date")[["old_error", "error"]].mean()

scores = pd.cut(s.score, [0,20,40,60,80,100], include_lowest=True)
counts = scores.value_counts(sort=False)
counts.index = ["0–20", "20–40", "40–60", "60–80", "80–100"]
counts["未评分"] = s.score.isna().sum()
fig, ax = plt.subplots(figsize=(7,3))
bar(ax, counts, "%d 个编号 · %d 个有评分" % (len(s), s.score.count()), [green]*5+[gray])
save("scores")

fig, ax = plt.subplots(figsize=(7,3))
bar(ax, plan.sum(), "2 月 1 日建议备餐 · 共 %d 份" % plan.sum().sum(), gold)
save("plan")

plt.figure(figsize=(13,3))
plt.plot(errors.index, errors.old_error, color=gold, label="照昨天备餐")
plt.plot(errors.index, errors.error, color=green, label="模型预测")
plt.xlim(errors.index[0], errors.index[-1])
plt.ylabel("平均绝对误差（份）")
plt.title("全部回测记录 · 平均误差从 %.2f 份降至 %.2f 份" % (test.old_error.mean(), test.error.mean()))
plt.legend(ncol=2)
save("errors")

total = plan.sum(axis=1)
colors = ["#e3e7e4","#cfebde","#93d4b6","#55b48c","#228463","#084a39"]
yellow = ["#e3e7e4","#fbe7bd","#fbc56d","#eda037","#c66b1c","#874213"]
levels = pd.cut(total, [-1,0,1,2,5,10,total.max()], labels=False)

with open("charts/all.svg", "w", encoding="utf-8") as file:
    file.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 536" fill="#163f32" font-family="sans-serif">')
    file.write('<style>g text{display:none}g:hover text{display:block}g:hover rect{stroke:#123;stroke-width:2}</style>')
    for y, title, palette, names in [(0,"偏好分",colors,["未评分","0–20","20–40","40–60","60–80","80–100"]),(282,"备餐量（份）",yellow,["0","1","2","3–5","6–10","11 以上"])]:
        file.write('<text x="10" y="%d" font-weight="bold">%s</text>' % (y+23,title))
        for j in range(6):
            x = 185 + 130*j
            file.write('<rect x="%d" y="%d" width="16" height="16" fill="%s"/>' % (x,y+9,palette[j]))
            file.write('<text x="%d" y="%d">%s</text>' % (x+22,y+23,names[j]))
    for i, code in enumerate(s.index):
        row = s.loc[code]
        name = row.dish_name.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        info = code + "  " + name + "　偏好 "
        if pd.isna(row.score):
            info += "未评分"
        else:
            info += "%.2f 分" % row.score
        for meal in meals:
            n = plan.loc[code,meal]
            info += "　" + meal
            if pd.isna(n):
                info += " —"
            else:
                info += " %d 份" % n
        info += "　全天 %d 份" % total[code]
        x = 10 + i % 47 * 20
        y = 40 + i // 47 * 20
        file.write('<g>')
        for top, c in [(y,colors[scores.cat.codes.iloc[i]+1]),(y+282,yellow[levels.iloc[i]])]:
            file.write('<rect x="%d" y="%d" width="18" height="18" rx="3" fill="%s"/>' % (x,top,c))
        file.write('<text x="480" y="268" text-anchor="middle" font-size="17">%s</text></g>' % info)
    file.write('</svg>')

fig, ax = plt.subplots(2,2,figsize=(13,6))
bar(ax[0,0], d.drop_duplicates("dish_id").category.value_counts(), "各品类菜品编号数")
ax[0,1].hist(d.unit_price_yuan, bins=range(9), color=gold, rwidth=0.9)
ax[0,1].set_title("单价分布（元） · 纵轴为记录数")
rain = pd.crosstab(daily.week, daily.rain)[["无雨","有雨","缺测"]]
rain.columns.name = None
rain.plot.bar(ax=ax[1,0], rot=0, color=[green,gold,gray], xlabel="", title="降雨记录（天）")
traffic = t.groupby(t.meal_type.fillna("餐外")).txn_count.sum()
bar(ax[1,1], traffic.loc[meals+["餐外"]]/10000, "累计交易量（万笔）", green, "%.1f")
save("clean")

fig, ax = plt.subplots(1,2,figsize=(12,4.6))
sales = m[["consumed_qty","short"]]/10000
sales.columns = ["已售","缺货"]
sales.plot.bar(stacked=True, ax=ax[0], rot=0, color=[green,gold], xlabel="", title="三餐需求构成（万份）")
bar(ax[1], m.short/m.demand_qty*100, "缺货量占需求的比例", gold, "%.2f%%")
save("sales")

a = d[d.supply>0].join(daily[["week","rain","type"]], on="date")
group = a.groupby(["date","canteen","meal_type"])
a["rank_score"] = group.demand_qty.rank(pct=True)*100
a["sales_score"] = group.consumed_qty.rank(pct=True)*100

fig, ax = plt.subplots(1,2,figsize=(11,5.3))
for p, field, x, y, color in [(ax[0],"week","工作日","周末",green),(ax[1],"rain","无雨","有雨",gold)]:
    pairs = a.pivot_table("rank_score","dish_id",field)[[x,y]].dropna()
    diff = abs(pairs[x] - pairs[y])
    p.plot([0,100], [0,100], "--", color="#526b64")
    p.scatter(pairs[x], pairs[y], s=14, color=color, alpha=0.7, zorder=3)
    p.set_aspect("equal")
    p.set_xlabel(x + "平均排名分")
    p.set_ylabel(y + "平均排名分")
    p.set_title("%s与%s · %d 个编号\n平均绝对分差 %.2f 分" % (x,y,len(pairs),diff.mean()))
save("preference")

early = a[a.date < "2014-12-01"]
late = a[a.date >= "2014-12-01"]
sales = early.groupby(["canteen","meal_type","dish_id"]).consumed_qty.mean()
old = sales.groupby(["canteen","meal_type"]).rank(pct=True).groupby("dish_id").mean()*100
weights = early.drop_duplicates("date").type.value_counts(normalize=True)
means = early.pivot_table("rank_score","dish_id","type")
new = (means*weights).sum(axis=1, skipna=False)
later = late.groupby("dish_id").sales_score.mean()
gap = pd.DataFrame({"销量分":abs(old-later),"偏好分":abs(new-later)}).dropna().round(6)
delta = gap["销量分"] - gap["偏好分"]
wins = pd.Series({"偏好分更近":(delta>0).sum(),"相同":(delta==0).sum(),"销量分更近":(delta<0).sum()})

fig, ax = plt.subplots(1,2,figsize=(12,4.5))
bar(ax[0], gap.mean(), "与后两月购买排名的平均分差", [gold,green], "%.2f")
bar(ax[1], wins, "%d 个可比编号" % len(gap), [green,gray,gold])
save("validation")

fig, ax = plt.subplots(1,2,figsize=(12,4.5))
waste = m[["leftover_qty","short"]]/10000
waste.columns = ["剩余","缺货"]
waste.plot.bar(ax=ax[0], rot=0, color=[gold,green], xlabel="", title="累计剩余和缺货（万份）")
match = (1-m.gap/(m.supply+m.demand_qty))*100
bar(ax[1], match, "三餐备餐匹配度", green, "%.2f%%")
save("match")

fig, ax = plt.subplots(1,2,figsize=(12,4.6))
for p, low in [(ax[0],0),(ax[1],75)]:
    part = s[s.match>=low].dropna(subset=["score"])
    p.scatter(part.match, part.score, color=green, s=15, alpha=0.65)
    p.axhline(s.score.median(), color=gold, linestyle="--")
    p.set_xlim(low,90)
    p.set_xlabel("备餐匹配度（%）")
    p.set_title("匹配度不低于 %d%% · %d 个已评分编号" % (low,len(part)))
ax[0].set_ylabel("菜品偏好分 · 虚线为中位数")
save("scatter")

methods = test[["supply","yesterday","prediction"]].copy()
methods.columns = ["食堂原供给","照昨天备","模型预测"]
err = methods.sub(test.demand_qty, axis=0).abs()
bymeal = err.groupby(test.meal_type).mean().loc[meals]
bymeal.plot.bar(figsize=(10,4.5), rot=0, color=[gray,gold,green], xlabel="", ylabel="平均绝对误差（份）")
save("models")

weights = test.drop_duplicates(["date","canteen","meal_type"]).w
fig, ax = plt.subplots(figsize=(11,4.5))
bar(ax, weights.astype(str).value_counts().sort_index(), "两个食堂 × 三餐 × %d 天 · 各权重采用次数" % test.date.nunique())
ax.set_xlabel("昨天需求的权重")
save("weight")

trend = test.groupby("date")[["demand_qty","prediction"]].sum()
plt.figure(figsize=(12,4.8))
plt.plot(trend.index, trend.demand_qty, color="#203735", label="实际需求")
plt.plot(trend.index, trend.prediction, color=gold, linestyle="--", label="模型预测")
plt.xlim(trend.index[0], trend.index[-1])
plt.ylabel("全部菜品每日合计（份）")
plt.legend()
save("forecast")