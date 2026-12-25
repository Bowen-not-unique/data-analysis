import pandas as pd

canteen_map = {"大食堂": 1, "小食堂": 2}

# 1.日客流 + 天气
d = pd.read_csv("sjtu_canteen_daily_weather.csv", encoding="utf-8-sig", dtype={"date": str})
d["canteen"] = d["canteen"].replace(canteen_map)
t = pd.to_datetime(d["date"], format="%Y%m%d")
d["weekday"] = t.dt.day_name()
d["is_weekend"] = t.dt.weekday.ge(5).where(t.notna()).map({True: 1, False: 0}).astype("Int64")
d.to_csv("clean_data/sjtu_canteen_daily_weather.csv", index=False, encoding="utf-8")

# 2.时段客流(按早中晚备餐)
s = pd.read_csv("sjtu_canteen_slot_traffic.csv", encoding="utf-8-sig", dtype={"slot_10min": str})
s["canteen"] = s["canteen"].replace(canteen_map)
mins = pd.to_numeric(s["slot_10min"], errors="coerce") * 10
s["time_hhmm"] = pd.to_datetime(mins, unit="m").dt.strftime("%H:%M")
s["meal_type"] = None
s.loc[mins.between(420, 540), "meal_type"] = "早餐"
s.loc[mins.between(660, 780), "meal_type"] = "午餐"
s.loc[mins.between(1020, 1140), "meal_type"] = "晚餐"
s.to_csv("clean_data/sjtu_canteen_slot_traffic.csv", index=False, encoding="utf-8")

# 3.菜品日表
f = pd.read_csv("sjtu_canteen_dish_daily.csv", encoding="utf-8-sig", dtype={"date": str})
f["canteen"] = f["canteen"].replace(canteen_map)
t = pd.to_datetime(f["date"], format="%Y%m%d")
f["weekday"] = t.dt.day_name()
f["is_weekend"] = t.dt.weekday.ge(5).where(t.notna()).map({True: 1, False: 0}).astype("Int64")
f.to_csv("clean_data/sjtu_canteen_dish_daily.csv", index=False, encoding="utf-8")

"""
1. 读取时使用utf-8-sig
2. 日期保持原始八位格式,如20140901
3. 食堂名称映射为1 2代号
4. 派生英文星期字段(日表、菜品表)
5. 派生周末标记(周六周日为1,其余为0,缺失日期留空)
6. 时段槽换算为时分格式(slot = 小时*6 + 分钟/10)
7. 派生三餐标签(早餐、午餐、晚餐,其余留空)
8. 缺失值NA改为留空
"""
