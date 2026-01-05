import math
import numpy as np
from typing import List, Tuple, Dict
from utils.gps_util import CoordinateConverter

R_EARTH = 6371000.0  # 地球半径（米）

def deg2rad(d: float) -> float:
    return d * math.pi / 180.0

def rad2deg(r: float) -> float:
    return r * 180.0 / math.pi

def haversine_distance_m(lon1, lat1, lon2, lat2) -> Tuple[float, float]:
    """
    返回 (distance_meters, angular_distance_radians)
    """
    φ1, λ1, φ2, λ2 = map(deg2rad, (lat1, lon1, lat2, lon2))
    dφ = φ2 - φ1
    dλ = λ2 - λ1
    a = math.sin(dφ/2.0)**2 + math.cos(φ1)*math.cos(φ2)*math.sin(dλ/2.0)**2
    a = min(1.0, max(0.0, a))
    δ = 2 * math.asin(math.sqrt(a))
    return R_EARTH * δ, δ

def bearing_rad(lon1, lat1, lon2, lat2) -> float:
    """
    计算从点1到点2的初始航向（弧度，范围 -pi..pi）
    """
    φ1, φ2 = deg2rad(lat1), deg2rad(lat2)
    Δλ = deg2rad(lon2 - lon1)
    x = math.sin(Δλ) * math.cos(φ2)
    y = math.cos(φ1) * math.sin(φ2) - math.sin(φ1) * math.cos(φ2) * math.cos(Δλ)
    return math.atan2(x, y)

def destination_point(lon1, lat1, bearing, distance_m) -> Tuple[float, float]:
    """
    从 (lon1, lat1) 出发，按初始方位 bearing（弧度），前进 distance_m，计算目的地经纬（经度在前）
    """
    δ = distance_m / R_EARTH
    φ1 = deg2rad(lat1)
    λ1 = deg2rad(lon1)
    θ = bearing
    sinφ2 = math.sin(φ1) * math.cos(δ) + math.cos(φ1) * math.sin(δ) * math.cos(θ)
    φ2 = math.asin(min(1.0, max(-1.0, sinφ2)))
    y = math.sin(θ) * math.sin(δ) * math.cos(φ1)
    x = math.cos(δ) - math.sin(φ1) * math.sin(φ2)
    λ2 = λ1 + math.atan2(y, x)
    λ2 = (λ2 + 3*math.pi) % (2*math.pi) - math.pi
    return rad2deg(λ2), rad2deg(φ2)  # 返回 (lon, lat)
def point_to_segment_distances(
    point: Tuple[float, float],
    segments: List[Tuple[float, float, float, float]],
    distance_threshold: float = 15.0  # 米
) -> List[Dict]:
    lon_p, lat_p = point
    results = []

    for i, (lon1, lat1, lon2, lat2) in enumerate(segments):
        if lon1 == lon2 and lat1 == lat2:
            d, _ = haversine_distance_m(lon_p, lat_p, lon1, lat1)
            results.append({
                "segment_index": i,
                "distance_m": d,
                "on_segment": False,
                "on_road": d <= distance_threshold,
                "closest_point": (lon1, lat1)
            })
            continue

        _, δ13 = haversine_distance_m(lon1, lat1, lon_p, lat_p)
        _, δ12 = haversine_distance_m(lon1, lat1, lon2, lat2)

        θ13 = bearing_rad(lon1, lat1, lon_p, lat_p)
        θ12 = bearing_rad(lon1, lat1, lon2, lat2)

        sin_δxt = math.sin(δ13) * math.sin(θ13 - θ12)
        sin_δxt = max(-1.0, min(1.0, sin_δxt))
        δxt = math.asin(sin_δxt)
        dxt = abs(δxt) * R_EARTH

        denom = math.cos(δ13)
        numer = math.sin(δ13) * math.cos(θ13 - θ12)
        δat = math.atan2(numer, denom)

        if δat < 0 or δat > δ12:
            # 投影在线段外，取到端点的最近距离
            d_start, _ = haversine_distance_m(lon_p, lat_p, lon1, lat1)
            d_end, _ = haversine_distance_m(lon_p, lat_p, lon2, lat2)
            if d_start <= d_end:
                closest_point = (lon1, lat1)
                d_min = d_start
            else:
                closest_point = (lon2, lat2)
                d_min = d_end
            on_segment = False
        else:
            # 投影在线段上
            along_m = δat * R_EARTH
            closest_point = destination_point(lon1, lat1, θ12, along_m)
            d_min = dxt
            on_segment = True

        results.append({
            "segment_index": i,
            "distance_m": d_min,
            "on_segment": on_segment,
            "on_road": on_segment and d_min <= distance_threshold,
            "closest_point": closest_point
        })

    return results

def point_to_road_distance(point, segments, distance_threshold=30.0):
    lon_p, lat_p = point
    results = []
    for i, (lon1, lat1, lon2, lat2) in enumerate(segments):
        dx = lon2 - lon1
        dy = lat2 - lat1
        if dx == 0 and dy == 0:
            # 段是点
            proj_lon, proj_lat = lon1, lat1
            d, _ = haversine_distance_m(lon_p, lat_p, proj_lon, proj_lat)
            on_segment = False
        else:
            t = ((lon_p - lon1) * dx + (lat_p - lat1) * dy) / (dx * dx + dy * dy)
            t_clamped = max(0.0, min(1.0, t))
            proj_lon = lon1 + t_clamped * dx
            proj_lat = lat1 + t_clamped * dy
            d, _ = haversine_distance_m(lon_p, lat_p, proj_lon, proj_lat)
            on_segment = 0.0 <= t <= 1.0

        results.append({
            "segment_index": i,
            "distance_m": d,
            "closest_point": (proj_lon, proj_lat),
            "on_road":   d <= distance_threshold
        })

    return results
def point_to_segment_distance(lon_p, lat_p, lon1, lat1, lon2, lat2):
    dx = lon2 - lon1
    dy = lat2 - lat1

    if dx == 0 and dy == 0:
        proj_lon, proj_lat = lon1, lat1
    else:
        t = ((lon_p - lon1) * dx + (lat_p - lat1) * dy) / (dx * dx + dy * dy)
        t = max(0.0, min(1.0, t))
        proj_lon = lon1 + t * dx
        proj_lat = lat1 + t * dy

    d, _ = haversine_distance_m(lon_p, lat_p, proj_lon, proj_lat)
    return d, (proj_lon, proj_lat)

def point_to_road_distance_direction(
    start_point,
    end_point,
    segments,
    distance_threshold=30.0,
    direction_threshold_deg=45.0,
    bidirectional=True
):
    lon_s, lat_s = start_point
    lon_e, lat_e = end_point

    # 轨迹方向
    track_heading = bearing_deg(lon_s, lat_s, lon_e, lat_e)

    results = []

    for i, (lon1, lat1, lon2, lat2) in enumerate(segments):

        # 起点 → 路段
        d_s, proj_s = point_to_segment_distance(
            lon_s, lat_s, lon1, lat1, lon2, lat2
        )

        # 终点 → 路段
        d_e, proj_e = point_to_segment_distance(
            lon_e, lat_e, lon1, lat1, lon2, lat2
        )

        # 距离条件：起点 & 终点 都要近
        on_road = (d_s <= distance_threshold) and (d_e <= distance_threshold)

        # ===== 方向一致性 =====
        road_heading = bearing_deg(lon1, lat1, lon2, lat2)
        diff = angle_diff_deg(track_heading, road_heading)
        diff_rev = None
        if bidirectional:
            diff_rev = angle_diff_deg(track_heading, (road_heading + 180) % 360)
            same_direction = min(diff, diff_rev) <= direction_threshold_deg
        else:
            same_direction = diff <= direction_threshold_deg

        results.append({
            "segment_index": i,
            "start_distance_m": d_s,
            "end_distance_m": d_e,
            "start_closest_point": proj_s,
            "end_closest_point": proj_e,
            "on_road": on_road,
            "same_direction": same_direction,
            "heading_diff_deg": min(diff, diff_rev) if diff_rev is not None else diff
            # "heading_diff_deg": min(diff, diff_rev) if bidirectional else diff
        })
    return results


def bearing_deg(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - \
        math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    brng = math.degrees(math.atan2(x, y))
    return (brng + 360) % 360


def angle_diff_deg(a, b):
    diff = abs(a - b) % 360
    return min(diff, 360 - diff)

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

    # 构造线段 (lon1,lat1, lon2,lat2)
    segments = []
    for i in range(len(coords) - 1):
        lon1, lat1 = coords[i]
        lon2, lat2 = coords[i + 1]
        segments.append((lon1, lat1, lon2, lat2))

    return segments

# 计算两个向量夹角的函数
def angle_between_vectors(vec1, vec2):
    dot_product = np.dot(vec1, vec2)
    norm_vec1 = np.linalg.norm(vec1)
    norm_vec2 = np.linalg.norm(vec2)
    cos_angle = np.clip(dot_product / (norm_vec1 * norm_vec2), -1.0, 1.0)
    return np.degrees(np.arccos(cos_angle))

# 判断折线中是否有段方向一致
def has_same_direction_segment(point_orgin, point_dest, polyline, threshold=10):
    vec_origin_to_dest = np.array([point_dest[0] - point_orgin[0], point_dest[1] - point_orgin[1]])
    # 遍历每一段
    for i in range(len(polyline) - 1):
        vec_segment = np.array([polyline[i + 1][0] - polyline[i][0], polyline[i + 1][1] - polyline[i][1]])
        angle = angle_between_vectors(vec_origin_to_dest, vec_segment)
        if angle < threshold:  # 如果夹角小于阈值，认为方向一致
            return True
    return False



def has_same_direction_segment_bak(point_origin, point_dest, polyline,
                               min_cosine=0.98, min_segment_length=0.0002):
    """
    判断折线中是否有与给定方向基本一致的线段

    参数:
        min_cosine: 方向一致性阈值，0.98对应约11.5度，0.99对应约8度
        min_segment_length: 最小线段长度，忽略太短的线段
    """
    # 计算参考向量
    vec_ref = np.array([point_dest[0] - point_origin[0],
                        point_dest[1] - point_origin[1]])

    ref_length = np.linalg.norm(vec_ref)
    if ref_length < min_segment_length:
        return False

    # 归一化参考向量
    vec_ref_norm = vec_ref / ref_length

    for i in range(len(polyline) - 1):
        # 计算线段向量
        vec_seg = np.array([polyline[i + 1][0] - polyline[i][0],
                            polyline[i + 1][1] - polyline[i][1]])

        seg_length = np.linalg.norm(vec_seg)
        if seg_length < min_segment_length:
            continue

        # 归一化线段向量
        vec_seg_norm = vec_seg / seg_length

        # 计算余弦值，判断两个向量是否大致相同方向
        cosine = np.dot(vec_ref_norm, vec_seg_norm)

        # 如果方向一致，余弦值接近 1
        if cosine > min_cosine:
            return True

        # 如果方向不一致，检查反向线段的情况
        # 计算反向余弦值，判断参考向量与线段向量的方向是否完全相反
        cosine_reverse = np.dot(vec_ref_norm, -vec_seg_norm)
        if cosine_reverse > min_cosine:
            return True

    return False

def has_same_direction_segment_new(point_origin, point_dest, polyline, threshold=10):
    """
    通过轨迹起点和终点所在的道路段来判断方向一致性
    参照 has_same_direction_segment，但是传入的 polyline 是最近的道路路段列表

    Args:
        point_origin: 轨迹起点的最近投影点，格式为 (lon, lat)
        point_dest: 轨迹终点的最近投影点，格式为 (lon, lat)
        polyline: 最近的道路路段列表，每个元素格式为 ((lon1, lat1), (lon2, lat2))
        threshold: 方向角度阈值（度），默认10度
    Returns:
        bool: 如果轨迹方向与道路方向一致或相反（双向道路），返回True
    """
    if len(polyline) == 0:
        return False
    min_angle = 360
    # 计算轨迹方向向量
    vec_origin_to_dest = np.array([point_dest[0] - point_origin[0], point_dest[1] - point_origin[1]])
    # 遍历每个路段，检查是否有方向一致的
    for segment in polyline:
        # segment 格式为 ((lon1, lat1), (lon2, lat2))
        (lon1, lat1), (lon2, lat2) = segment
        # 计算路段方向向量
        vec_segment = np.array([lon2 - lon1, lat2 - lat1])
        # 计算两个向量的夹角
        angle = angle_between_vectors(vec_origin_to_dest, vec_segment)
        min_angle = min(angle, min_angle)
        # 如果夹角小于阈值（同向）
        if angle < threshold:  # 如果夹角小于阈值，认为方向一致
            return True, angle
    return False, min_angle


def get_road_id(road_list, origin, destination ):
    # road_list = road_data_db_manager.get_road_data()
    road_id = 0
    for road in road_list:
        if road.bir_lon_lat is not None:
            # 经纬度起始点与终点是否都在一条路上
            segmentssegments = bir_to_segments(road.bir_lon_lat)
            orgin_lng, orgin_lat =origin.split(',')
            dest_lng, dest_lat = destination.split(',')
            gcj_orgin_lng, gcj_orgin_lat = CoordinateConverter.wgs84_to_gcj02(float(orgin_lng), float(orgin_lat))
            gcj_dest_lng, gcj_dest_lat = CoordinateConverter.wgs84_to_gcj02(float(dest_lng), float(dest_lat))
            point_orgin = (float(gcj_orgin_lng), float(gcj_orgin_lat))
            point_dest = (float(gcj_dest_lng), float(gcj_dest_lat))
            # 调用你的函数计算点到所有道路线段的最短距离
            distances_orgin = point_to_road_distance(point_orgin, segments)
            distances_dest = point_to_road_distance(point_dest, segments)
            best_orgin = min(distances_orgin, key=lambda x: x["distance_m"])
            best_dest = min(distances_dest, key=lambda x: x["distance_m"])
            if best_orgin["on_road"] and best_dest["on_road"]:
                point_orgin = best_orgin["closest_point"]
                point_dest = best_dest["closest_point"]
                start_segment_idx = best_orgin["segment_index"]
                end_segment_idx = best_dest["segment_index"]

                # 确保是顺着道路方向：取从起点索引到终点索引之间的路段
                if start_segment_idx <= end_segment_idx:
                    # 正向：从起点到终点
                    selected_segments = segments[start_segment_idx:end_segment_idx + 1]
                else:
                    # 反向：从终点到起点
                    selected_segments = segments[end_segment_idx:start_segment_idx + 1]

                # 构建 polyline，格式为 ((lon1, lat1), (lon2, lat2))
                polyline = []
                for (lon1, lat1, lon2, lat2) in selected_segments:
                    polyline.append(((lon1, lat1), (lon2, lat2)))

                # 直接使用计算的角度来判断方向一致性（10度阈值）
                direction_consistent, angle = has_same_direction_segment_new(point_orgin, point_dest, polyline)
                if direction_consistent:
                    road_id = road.id
    return road_id

if __name__ == '__main__':
    point = ( 126.59967050  ,  43.79925370)  # 上海市中心举例
    segments = [
        # (31.2300, 121.4720, 31.2310, 121.4740),
        # (31.2290, 121.4800, 31.2295, 121.4810),
        ( 126.59967050  ,  43.79925370, 126.59965530  ,  43.79933030),

        ( 126.59963180   , 43.79940230,126.59960870  ,  43.79887130),

        ( 126.59955950   , 43.79879980,126.59955950  ,  43.79879980),

        (  126.59954150  ,  43.79952020,126.59950050  ,  43.79873270),
        # ... 更多段
    ]

    res = point_to_segment_distances(point, segments)
    res1 =point_to_road_distance(point, segments)
    for r in res:
        print(r)
    for r in res1:
        print(r)
