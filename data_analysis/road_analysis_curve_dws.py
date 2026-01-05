import pandas as pd
import pymysql
from utils.slope_length_util import haversine_m, calculate_slope_length
from shapely.ops import unary_union
import numpy as np
from data_entity.road_segment_curve_cluster_log import RoadSegmentCurveClusterLogModel, \
    RoadSegmentCurveClusterLogManager
import random, string
from utils.code_util import generate_code
from math import radians
from data_entity.dwd_analysis_curve_data import AnalysisCurveDataModel, AnalysisCurveDataManager
from utils.algorithm_util import calculate_turn_rate,cluster_points,find_nearest_point_to_center_numpy

import os
from conf.mysql_conf import get_url
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)
manager = RoadSegmentCurveClusterLogManager(db_url)
device_curve_db_manager = AnalysisCurveDataManager(db_url)

#
# def cluster_points(points, eps=0.0001, min_samples=5):
#     """对点进行聚类"""
#     if len(points) < 2:
#         return []
#
#     # 转换为numpy数组
#     coords = np.array(points)
#     coords_rad = [[radians(lat), radians(lon)] for lat, lon in coords]
#     clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='haversine').fit(coords_rad)
#     # 统计聚类结果
#     unique_labels = set(clustering.labels_)
#     clusters = []
#
#     for label in unique_labels:
#         if label == -1:
#             continue  # 噪声点
#         cluster_indices = np.where(clustering.labels_ == label)[0]
#         cluster_points = coords[cluster_indices]
#         # 计算聚类中心
#         center = np.mean(cluster_points, axis=0)
#         clusters.append({
#             'label': int(label),
#             'size': len(cluster_points),
#             'center': {'lon': center[0], 'lat': center[1]},
#             'points': cluster_points.tolist()
#         })
#     sorted_clusters = sorted(clusters, key=lambda x: x['size'], reverse=True)
#     return sorted_clusters

#
# def find_nearest_point_to_center_numpy(cluster):
#     """使用NumPy向量化计算找到最近点"""
#     center_lon = cluster['center']['lon']
#     center_lat = cluster['center']['lat']
#     points = np.array(cluster['points'])
#
#     # 计算所有点到中心的距离
#     distances = np.sqrt(
#         (points[:, 0] - center_lon) ** 2 +
#         (points[:, 1] - center_lat) ** 2
#     )
#
#     # 找到最小距离的索引
#     nearest_index = np.argmin(distances)
#     nearest_point = cluster['points'][nearest_index]
#     min_distance = distances[nearest_index]
#
#     return nearest_point, nearest_index, min_distance


def get_turn(cluster, data):
    nearest_point, nearest_index, min_distance = find_nearest_point_to_center_numpy(cluster)
    # # 初始化经纬度数据
    df_nearest_point = pd.DataFrame([nearest_point], columns=["latitude", "longitude"])
    df_nearest_point.iloc[:, [0, 1]] = df_nearest_point.iloc[:, [1, 0]].values
    print("df_nearest_point", df_nearest_point)
    # 确保 'origin' 列的格式也去掉多余的空格
    data['origin'] = data['origin'].str.strip()

    nearest_point_data = data[data['origin'] == ",".join(map(str, df_nearest_point.iloc[0]))]
    print("nearest_point_data", nearest_point_data)
    heading_diffs = nearest_point_data['heading_diffs'].astype(str).tolist()
    print("heading_diffs", heading_diffs)
    return ','.join(heading_diffs)


def curve_cluster_log(data, start_point, end_point, road_id, tag_id=4):
    start_clusters = cluster_points(start_point)
    end_clusters = cluster_points(end_point)
    for i, cluster in enumerate(start_clusters):
        cluster_seq_value = generate_code()
        points_str_first = ";".join([f"{point[1]},{point[0]}" for point in cluster['points']])
        desti_arr = []
        contain_data = []
        for point in cluster['points']:
            contain_data = data[data['origin'].str.contains(str(point[0]))]
            if not contain_data.empty:
                desti_arr.append(contain_data['destination'].iloc[0])
        for j, cluster_end in enumerate(end_clusters):
            # 获取当前 end_cluster 的 points 字段
            cluster_points_end = list(cluster_end['points'])  # 假设 cluster 中有 points 字段
            desti_arr = pd.Series(desti_arr, dtype=str)
            desti_arr_split = desti_arr.str.split(',', expand=True)
            desti_arr_split.columns = ['longitude', 'latitude']
            # 将经纬度列转换为浮动类型
            desti_arr_split['longitude'] = desti_arr_split['longitude'].astype(float)
            desti_arr_split['latitude'] = desti_arr_split['latitude'].astype(float)
            desti_points = desti_arr_split[['latitude', 'longitude']].values.tolist()
            # 筛选出落在 cluster_points_end 中的点
            contain_points = [point for point in desti_points if point in cluster_points_end]
            # 起点聚类集合的终点经纬度坐标,有一半以上包含在终点聚类的经纬度集合,则认为是匹配好一段路
            if (len(contain_points) > (len(desti_points) / 2)):
                turn_start = get_turn(cluster, data)
                # # 初始化经纬度数据
                # 找出中心
                turn_end = get_turn(cluster_end, data)
                points_str_end = ";".join([f"{point[1]},{point[0]}" for point in cluster_end['points']])
                turns = turn_start + ',' + turn_end
                turns_parts = [s.strip() for s in turns.split(',') if s.strip()]
                turns_values = list(map(float, turns_parts))
                # 坡长只按照经纬度的距离算,不按照斜坡坡长算,误差比较大
                tag_value = haversine_m(cluster['center']['lat'], cluster['center']['lon'],
                                        cluster_end['center']['lat'],
                                        cluster_end['center']['lon'])
                turns_value = np.sum(turns_values)
                max_turn = np.max(turns_values)
                min_turn = np.min(turns_values)
                radii = []
                rates = []
                rate = calculate_turn_rate(turns_value, lat1, lon1, lat2, lon2)
                if rate > 0:
                    rates.append(rate)
                    radii.append(1.0 / rate)
                if len(radii) == 0:
                    continue
                avg_radius = np.mean(radii) #平均半径
                # max_rate = np.max(rates) #最大航向角变化率
                # avg_rate = np.mean(rates) #平均航线角变化率
                if turns_value >= 30 or turns_value<= -30:
                    res = manager.insert(
                        cluster_seq=cluster_seq_value,
                        road_id=road_id,
                        tag_id=tag_id,
                        cluster_count=cluster['size'],
                        avg_radius=avg_radius,
                        tag_value=tag_value,
                        max_turns=max_turn,
                        min_turns=min_turn,
                        turns_value=turns_value,
                        # 经纬度是反的调整一下
                        langi=cluster['center']['lat'],
                        lati=cluster['center']['lon'],
                        cluster_type=0,
                        points=points_str_first,
                        near_analysis_id=contain_data.iloc[0]['id']
                    )
                    res_end = manager.insert(
                        cluster_seq=cluster_seq_value,
                        road_id=road_id,
                        tag_id=tag_id,
                        cluster_count=cluster_end['size'],
                        avg_radius=avg_radius,
                        tag_value=tag_value,
                        max_turns=max_turn,
                        min_turns=min_turn,
                        turns_value=turns_value,
                        # 经纬度是反的调整一下
                        langi=cluster_end['center']['lat'],
                        lati=cluster_end['center']['lon'],
                        cluster_type=1,
                        points=points_str_end,
                        near_analysis_id=contain_data.iloc[0]['id']
                    )
# def calculate_turn_rate(diff_val, lat1, lon1, lat2, lon2):
#     diff=abs(diff_val)
#     if diff > 180:
#         diff = 360 - diff
#
#     # 弧度制
#     diff_rad = diff * np.pi / 180
#
#     d_m = haversine_m(lat1, lon1, lat2, lon2)
#     if d_m <= 0 or diff_rad == 0:
#         return 0.0
#
#     curvature = diff_rad / d_m  # κ = Δθ(rad) / Δs
#     return curvature
if __name__ == '__main__':
    list_seg = device_curve_db_manager.all_segments(signed_turn=10)
    df = pd.DataFrame([row.to_dict() for row in list_seg])
    grouped_road = df.groupby(["road_id", "diff_sign"])
    for (road_id, diff_sign), data_road in grouped_road:
        start_points = []
        end_points = []
        for index, row in data_road.iterrows():
            origin = row["origin"]
            destination = row["destination"]
            lon1, lat1 = map(float, origin.split(","))
            lon2, lat2 = map(float, destination.split(","))
            start_points.append((lat1, lon1))
            end_points.append((lat2, lon2))
        curve_cluster_log(data_road, start_points, end_points, road_id)
