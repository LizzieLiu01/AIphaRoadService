import pandas as pd
import pymysql
from utils.slope_length_util import haversine_m, calculate_slope_length
from shapely.geometry import LineString, MultiLineString, Polygon
from sklearn.cluster import DBSCAN
from shapely.ops import unary_union
import numpy as np
from data_entity.road_segment_cluster_log import RoadSegmentClusterLogManager
import random, string
from utils.code_util import generate_code
from math import radians
import os
from conf.mysql_conf import get_url
from conf.database_conf import MySQLQuery

# 数据库连接字符串（请修改为你的配置）
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)

manager = RoadSegmentClusterLogManager(db_url)

# 分批读取函数
def read_data_in_batches(batch_size=1000, start_id=0):

    with MySQLQuery(config_file_path) as db:
        # 查询表的记录数
        records = db.execute_query(f"""
    SELECT id,
        device_id, road_id, time_start, time_end, origin, destination, 
        tag_id, tag_value,slopes, max_longi, min_longi, max_lati, min_lati, 
        on_road, distance
    FROM dwd_analysis_data_pcc
    WHERE id > {start_id} and tag_id !=7 and road_id!=0
    LIMIT {batch_size}
    """)
    # query = f"""
    # SELECT id,
    #     device_id, road_id, time_start, time_end, origin, destination,
    #     tag_id, tag_value,slopes, max_longi, min_longi, max_lati, min_lati,
    #     on_road, distance
    # FROM dwd_analysis_data_pcc
    # WHERE id > {start_id} and tag_id !=7 and road_id!=0
    # LIMIT {batch_size}
    # """
    # return pd.read_sql(query, connection)
    return records


# 数据处理逻辑
def merge_segments(df):
    """
    处理数据合并逻辑：合并相同标签id并且经纬度连续的路段
    """
    # grouped_device = df.groupby("device_id")
    inter_segments = []
    # for group_device, data_device in grouped_device:
    grouped_data = df.groupby(["device_id", "tag_id"])
    for (group_device, group_flag), group in grouped_data:
        slopes = ','.join(map(str, group['slopes']))
        tag_value_mean = group['tag_value'].astype(float).mean()
        for i in range(len(group)):
            current_segment = group.iloc[i].to_dict()
            if i + 1 < len(group):  # 确保 i + 1 不越界
                next_segment = group.iloc[i + 1]
                if next_segment is not None:
                    lon1, lat1 = map(float, current_segment["destination"].split(","))
                    lon2, lat2 = map(float, next_segment["origin"].split(","))
                    distance = haversine_m(lon1, lat1, lon2, lat2)
                    # 如果两段路相差距离小于200，则合并成一段路
                    if distance <= 200:
                        inter_segments.append({
                            "id": current_segment["id"],
                            "device_id": current_segment["device_id"],
                            "road_id": current_segment["road_id"],
                            "origin": current_segment["origin"],
                            "destination": next_segment["destination"],
                            "tag_id": current_segment["tag_id"],
                            "tag_value": tag_value_mean,
                            "slope": slopes
                        })
                    else:
                        inter_segments.append({
                            "id": current_segment["id"],
                            "device_id": current_segment["device_id"],
                            "road_id": current_segment["road_id"],
                            "origin": current_segment["origin"],
                            "destination": current_segment["destination"],
                            "tag_id": current_segment["tag_id"],
                            "tag_value": tag_value_mean,
                            "slope": slopes
                        })
            else:
                # 如果最后一个 segment 没有下一段，可以直接添加
                inter_segments.append({
                    "device_id": current_segment["device_id"],
                    "road_id": current_segment["road_id"],
                    "origin": current_segment["origin"],
                    "destination": current_segment["destination"],
                    "tag_id": current_segment["tag_id"],
                    "tag_value": tag_value_mean,
                    "slope": slopes
                })

    return pd.DataFrame(inter_segments)



def cluster_points_start_end(start_coords, end_coords, eps=0.001, min_samples=5):
    # 将起点和终点经纬度列表转为 NumPy 数组
    start_coords = np.array(start_coords)  # 例如 [(lat1, lon1), (lat2, lon2), ...]
    end_coords = np.array(end_coords)  # 例如 [(lat3, lon3), (lat4, lon4), ...]

    # 合并起点和终点经纬度
    coords = np.vstack([start_coords, end_coords])

    # 使用 DBSCAN 聚类算法（你可以选择适合的聚类算法）
    # clustering = DBSCAN(eps=eps, min_samples=min_samples).fit(coords)
    clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='haversine').fit(np.radians(coords))

    # 获取聚类标签
    start_cluster_labels = clustering.labels_[:len(start_coords)]  # 起点聚类标签
    end_cluster_labels = clustering.labels_[len(start_coords):]  # 终点聚类标签

    # 检查是否属于同一簇
    for i in range(len(start_coords)):
        if start_cluster_labels[i] == end_cluster_labels[i]:
            print(f"起点 {i} 和 终点 {i} 属于同一簇")
        else:
            print(f"起点 {i} 和 终点 {i} 不属于同一簇")
    clusters = []

    # 遍历不同的聚类标签
    for label in set(start_cluster_labels):
        # 找到属于该簇的起点和终点
        start_cluster_points = [start_coords[i] for i in range(len(start_coords)) if start_cluster_labels[i] == label]
        end_cluster_points = [end_coords[i] for i in range(len(end_coords)) if end_cluster_labels[i] == label]

        # 计算簇的中心点
        cluster_points = start_cluster_points + end_cluster_points
        center = np.mean(cluster_points, axis=0)  # 计算簇中心

        # 生成该簇的信息
        clusters.append({
            'label': int(label),
            'size': len(cluster_points),
            'center': {'lat': center[0], 'lon': center[1]},  # 确保 lat 和 lon 顺序正确
            'start_points': start_cluster_points,  # 起点
            'end_points': end_cluster_points,  # 终点
            'points': cluster_points  # 包含的所有点（起点 + 终点）
        })
    return clusters


def cluster_points(points, eps=0.0001, min_samples=5):
    """对点进行聚类"""
    if len(points) < 2:
        return []

    # 转换为numpy数组
    coords = np.array(points)
    coords_rad = [[radians(lat), radians(lon)] for lat, lon in coords]
    clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='haversine').fit(coords_rad)
    # 统计聚类结果
    unique_labels = set(clustering.labels_)
    clusters = []

    for label in unique_labels:
        if label == -1:
            continue  # 噪声点
        cluster_indices = np.where(clustering.labels_ == label)[0]
        cluster_points = coords[cluster_indices]
        # 计算聚类中心
        center = np.mean(cluster_points, axis=0)
        clusters.append({
            'label': int(label),
            'size': len(cluster_points),
            'center': {'lon': center[0], 'lat': center[1]},
            'points': cluster_points.tolist()
        })
    sorted_clusters = sorted(clusters, key=lambda x: x['size'], reverse=True)
    return sorted_clusters


def find_nearest_point_to_center_numpy(cluster):
    """使用NumPy向量化计算找到最近点"""
    center_lon = cluster['center']['lon']
    center_lat = cluster['center']['lat']
    points = np.array(cluster['points'])

    # 计算所有点到中心的距离
    distances = np.sqrt(
        (points[:, 0] - center_lon) ** 2 +
        (points[:, 1] - center_lat) ** 2
    )

    # 找到最小距离的索引
    nearest_index = np.argmin(distances)
    nearest_point = cluster['points'][nearest_index]
    min_distance = distances[nearest_index]

    return nearest_point, nearest_index, min_distance


def get_slopes(cluster, data):
    nearest_point, nearest_index, min_distance = find_nearest_point_to_center_numpy(cluster)

    # # 初始化经纬度数据
    df_nearest_point = pd.DataFrame([nearest_point], columns=["latitude", "longitude"])
    df_nearest_point.iloc[:, [0, 1]] = df_nearest_point.iloc[:, [1, 0]].values
    print("df_nearest_point", df_nearest_point)
    # 确保 'origin' 列的格式也去掉多余的空格
    data['origin'] = data['origin'].str.strip()

    nearest_point_data = data[data['origin'] == ",".join(map(str, df_nearest_point.iloc[0]))]
    print("nearest_point_data", nearest_point_data)
    slopes = nearest_point_data['slope'].astype(str).tolist()
    return ','.join(slopes)


if __name__ == '__main__':
    # 增量处理：每次读取批次，处理后更新 start_id
    start_id = 0
    batch_size = 1000

    while True:
        df_list=read_data_in_batches(batch_size, start_id)
        df_batch = pd.DataFrame(df_list)
        if df_batch.empty:
            break  # 如果没有数据，结束
        # 合并数据
        merged_batch = merge_segments(df_batch)
        df = pd.DataFrame(merged_batch)
        grouped_road = df.groupby(["road_id","tag_id"])
        for (flag_road,flag), data in grouped_road:  # 使用 iterrows() 迭代 DataFrame 行
            # grouped_tag = data_road.groupby("tag_id")
            # for flag, data in grouped_tag:
            start_point = []
            end_point = []
            for index, row in data.iterrows():
                origin = row["origin"]
                destination = row["destination"]
                lon1, lat1 = map(float, origin.split(","))
                lon2, lat2 = map(float, destination.split(","))
                start_point.append((lat1, lon1))
                end_point.append((lat2, lon2))
            # 对起点和终点分别聚类
            start_clusters = cluster_points(start_point)
            end_clusters = cluster_points(end_point)
            for i, cluster in enumerate(start_clusters):
                cluster_seq_value = generate_code()
                points_str_first = ";".join([f"{point[1]},{point[0]}" for point in cluster['points']])
                contain_count = 0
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
                        slopes_start = get_slopes(cluster, data)
                        # # 初始化经纬度数据
                        # 找出中心
                        slopes_end = get_slopes(cluster_end, data)
                        points_str_end = ";".join([f"{point[1]},{point[0]}" for point in cluster_end['points']])
                        slopes = slopes_start + ',' + slopes_end
                        slopes_parts = [s.strip() for s in slopes.split(',') if s.strip()]
                        slopes_values = list(map(float, slopes_parts))
                        avg_slope = np.mean(slopes_values)
                        # 坡长只按照经纬度的距离算,不按照斜坡坡长算,误差比较大
                        tag_value = haversine_m(cluster['center']['lat'], cluster['center']['lon'],
                                                cluster_end['center']['lat'], cluster_end['center']['lon'])
                        max_slope = np.max(slopes_values)
                        min_slope = np.min(slopes_values)
                        res = manager.insert(
                            cluster_seq=cluster_seq_value,
                            road_id=flag_road,
                            tag_id=flag,
                            tag_value=tag_value,
                            max_slope=max_slope,
                            min_slope=min_slope,
                            cluster_count=cluster['size'],
                            # 经纬度是反的调整一下
                            langi=cluster['center']['lat'],
                            lati=cluster['center']['lon'],
                            avg_slope=avg_slope,
                            cluster_type=0,
                            points=points_str_first,
                            near_analysis_id=contain_data.iloc[0]['id']
                        )
                        res_end = manager.insert(
                            cluster_seq=cluster_seq_value,
                            road_id=flag_road,
                            tag_id=flag,
                            cluster_count=cluster_end['size'],
                            avg_slope=avg_slope,
                            tag_value=tag_value,
                            max_slope=max_slope,
                            min_slope=min_slope,
                            # 经纬度是反的调整一下
                            langi=cluster_end['center']['lat'],
                            lati=cluster_end['center']['lon'],
                            cluster_type=1,
                            points=points_str_end,
                            near_analysis_id=contain_data.iloc[0]['id']
                        )
            # 更新 start_id
        start_id = df_batch['id'].max()
