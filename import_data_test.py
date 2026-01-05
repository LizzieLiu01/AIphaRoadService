import pandas as pd
from sqlalchemy import create_engine

# ----------- 配置 ---------------
txt_path = "D:/data/data_5.txt"

# 表中需要的字段（除主键 id、自动时间字段）
table_columns = [
    "device_id", "device_time", "vehicle_speed", "speed_limit", "slope_linear",
    "curvature", "lane_curvature", "ins_fuelcon", "eng_speed",
    "acc_pedal_press_level", "brk_pedal_press_level", "eng_torque",
    "steering_wheel_angle", "gear_box_gear_position", "lane_heading",
    "longi", "lati", "gps_speed", "altitude", "heading", "heading_diff",
    "pcc_msg", "truck_speed_limits", "number_of_lanes", "tunnel", "bridge",
    "target_distance", "address", "weather", "calc_slope", "driver_timer",
    "break_timer_single", "ds"
]

# ----------- Step 1 - 读取 TXT，每行按 || 切割 --------------------
records = []
with open(txt_path, "r", encoding="utf-8") as f:
    header = f.readline().strip("\n").split("||")  # 第一行是字段名

    for line in f:
        line = line.strip("\n")
        if not line:
            continue

        cols = line.split("||")
        # 对齐 header → value
        record = dict(zip(header, cols))
        records.append(record)

# ----------- Step 2 - 转成 DataFrame --------------------
df = pd.DataFrame(records)

# ----------- Step 3 - 只保留表字段，并补齐缺失字段 --------------------
for col in table_columns:
    if col not in df.columns:
        df[col] = None

df = df[table_columns]  # 按表字段顺序排列

print(df.head())
print(df.info())

# ----------- 数据预处理 ----------
# 1. 检查并调整 heading 的值范围
# Convert 'heading' to numeric, invalid parsing will be set as NaN
df['heading'] = pd.to_numeric(df['heading'], errors='coerce')

# Apply the condition for valid range (abs(x) <= 3.4028235e+38)
df['heading'] = df['heading'].apply(lambda x: x if pd.notna(x) and abs(x) <= 3.4028235e+38 else None)

# 2. 四舍五入操作
def round_columns(df, decimal_places=8):
    for col in df.select_dtypes(include=['float64', 'int64']).columns:
        df[col] = df[col].apply(lambda x: round(x, decimal_places) if isinstance(x, (int, float)) else x)
    return df

df = round_columns(df)
# 1. 检查并调整 heading 的值范围
df['heading'] = pd.to_numeric(df['heading'], errors='coerce')

# Apply the condition for valid range (heading should be between -180 and 180 degrees)
df['heading'] = df['heading'].apply(lambda x: x if pd.notna(x) and -360 <= x <= 360 else None)

# 2. 四舍五入操作
df['heading'] = df['heading'].apply(lambda x: round(x, 8) if pd.notna(x) else None)

# Ensure all other columns are processed and any empty strings are replaced with None
df = df.apply(lambda col: col.replace('', None) if col.dtype == "object" else col)


# 连接数据库并将数据插入
engine = create_engine(
    "mysql+pymysql://root:123456@localhost:3306/ai_database?charset=utf8mb4"
)

df.to_sql(
    "ads_veh_st_collect_data_protocol_21_list_copy2",
    engine,
    index=False,
    if_exists="append",  # 追加写入
    chunksize=5000
)
