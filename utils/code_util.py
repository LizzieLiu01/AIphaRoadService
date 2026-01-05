import random, string
import numpy as np
import math
def generate_code(prefix="CL", code_len=6):
    """生成聚类序号，如：CL-2-AB39F1"""
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=code_len))
    return f"{prefix}-{random_part}"

def convert_int64_to_int(obj):
    if isinstance(obj, dict):
        return {key: convert_int64_to_int(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_int64_to_int(item) for item in obj]
    elif isinstance(obj, np.int64):
        return int(obj)
    return obj

def replace_nan_with_none(obj):
    if isinstance(obj, dict):
        return {k: replace_nan_with_none(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [replace_nan_with_none(item) for item in obj]
    elif isinstance(obj, float) and math.isnan(obj):
        return None
    else:
        return obj

def bir_to_segments(bir_str):
    # 先按 ; 拆分为点
    pts = bir_str.strip().split(";")

    # 转换为 (lon,lat) 浮点坐标
    coords = []
    for p in pts:
        if not p.strip():
            continue
        lon, lat = map(float, p.split(","))
        coords.append((lon, lat))