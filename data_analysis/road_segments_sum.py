import pandas as pd
import pymysql
from utils.slope_length_util import haversine_m,calculate_slope_length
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
# # 创建连接
# connection = pymysql.connect(
#     host=mysql_host,
#     user=mysql_user,
#     password=mysql_password,
#     database=mysql_db,
#     cursorclass=pymysql.cursors.SSCursor  # 使用流式游标
# )
#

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
    # return pd.read_sql(query, connection)
    return records

# 数据处理逻辑
def merge_segments(df):
    """
    处理数据合并逻辑：合并相同标签id并且经纬度连续的路段
    """
    grouped_device = df.groupby("device_id")
    inter_segments = []
    for group_device, data_device in grouped_device:
        grouped_data = data_device.groupby("tag_id")
        for group_flag, group in grouped_data:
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
                                "device_id": current_segment["device_id"],
                                "road_id": current_segment["road_id"],
                                "origin": current_segment["origin"],
                                "destination": next_segment["destination"],
                                "tag_id": current_segment["tag_id"],
                                "tag_value":tag_value_mean,
                                "slope": slopes
                            })
                            print(f"Merged: {current_segment['device_id']} -> {next_segment['device_id']}")
                        else:
                            inter_segments.append({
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


def cluster_points(points,eps=0.0001, min_samples=5):
    """对点进行聚类"""
    if len(points) < 2:
        return []

    # 转换为numpy数组
    coords = np.array(points)
    coords_rad = [[radians(lat), radians(lon)] for lat, lon in coords]
    clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='haversine').fit(coords_rad)
    # 使用DBSCAN聚类
    # clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='euclidean').fit(coords)
    # clustering = DBSCAN(eps=eps, min_samples=min_samples, metric=haversine_m,n_jobs=-1).fit(coords)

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

#
# def generate_cluster_seq(prefix="CL", code_len=6):
#     """生成聚类序号，如：CL-2-AB39F1"""
#     random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=code_len))
#     return f"{prefix}-{random_part}"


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
if __name__ == '__main__':
    # 增量处理：每次读取批次，处理后更新 start_id
    start_id = 0
    batch_size = 1000

    while True:
        df_batch = read_data_in_batches(batch_size, start_id)
        if df_batch.empty:
            break  # 如果没有数据，结束
        # 合并数据
        merged_batch = merge_segments(df_batch)
        df = pd.DataFrame(merged_batch)
        grouped_road = df.groupby("road_id")
        for flag_road, data_road in grouped_road:  # 使用 iterrows() 迭代 DataFrame 行
            grouped_tag = data_road.groupby("tag_id")
            for flag, data in grouped_tag:
                start_point = []
                end_point = []
                for index, row in data.iterrows():
                    origin = row["origin"]
                    destination = row["destination"]
                    # 获取 'destination' 和 'origin' 字段的经纬度
                    lon1, lat1 = map(float, origin.split(","))
                    lon2, lat2 = map(float, destination.split(","))
                    start_point.append(( lat1,lon1))
                    end_point.append((lat2,lon2))
                # 对起点和终点分别聚类
                start_clusters = cluster_points(start_point)
                end_clusters = cluster_points(end_point)
                print("start_clusters",start_clusters)
                print("end_clusters", end_clusters)
                for i, cluster in enumerate(start_clusters):
                    cluster_seq_value = generate_code()
                    nearest_point, nearest_index, min_distance = find_nearest_point_to_center_numpy(cluster)
                    points_str_first = ";".join([",".join(map(str, point)) for point in cluster['points']])
                    # print(f"  路: {flag_road}")
                    print(f"  包含点数: {cluster['size']}")
                    # print(f"  点数集合: {cluster['points']}")
                    # print(f"  中心点: 经度 {cluster['center']['lon']:.7f}, 纬度 {cluster['center']['lat']:.7f}")
                    # print("最近的点索引：", nearest_index)
                    # # 初始化经纬度数据
                    print("最近的点：", nearest_point)  # 输出原始经纬度
                    df_nearest_point = pd.DataFrame([nearest_point], columns=["latitude", "longitude"])
                    df_nearest_point.iloc[:, [0, 1]] = df_nearest_point.iloc[:, [1, 0]].values
                    nearest_point_data = data[data['origin'] == ",".join(map(str, df_nearest_point.iloc[0]))]
                    for list_item in nearest_point_data["destination"]:
                        if isinstance(list_item, str):
                            lon, lat = map(float, list_item.split(','))
                            point_to_find = [lat,lon]
                            end_clusters_pd = pd.DataFrame(end_clusters)
                            matching_rows = end_clusters_pd[end_clusters_pd['points'].apply(lambda points: point_to_find in points)]
                            print("matching_rows",matching_rows)
                            if not matching_rows.empty:
                                cluster_info = matching_rows.iloc[0]
                                print(cluster_info)
                                nearest_point_end, nearest_index_end, min_distance_end = find_nearest_point_to_center_numpy(
                                    cluster_info)
                                # print("\n=== 终点聚类分析 ===")
                                points_str_item = ";".join([",".join(map(str, point)) for point in
                                                            cluster_info['points']])
                                slopes_values = list(map(float, nearest_point_data['slope'].str.split(',').explode()))
                                avg_slope = np.mean(slopes_values)
                                tag_value = calculate_slope_length(cluster['center']['lat'], cluster['center']['lon'],
                                                                   0,
                                                                   cluster_info['center']['lat'],
                                                                   cluster_info['center']['lon'], 0, avg_slope)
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
                                    langi=cluster['center']['lon'],
                                    lati=cluster['center']['lat'],
                                    avg_slope=avg_slope,
                                    cluster_type=0,
                                    points=points_str_first
                                )
                                res_end = manager.insert(
                                    cluster_seq=cluster_seq_value,
                                    road_id=flag_road,
                                    tag_id=flag,
                                    cluster_count=cluster_info['size'],
                                    avg_slope=avg_slope,
                                    tag_value=tag_value,
                                    max_slope=max_slope,
                                    min_slope=min_slope,
                                    langi=cluster_info['center']['lon'],
                                    lati=cluster_info['center']['lat'],
                                    cluster_type=1,
                                    points=points_str_item
                                )
                                # end_clusters = [cluster for cluster in end_clusters
                                #                 if cluster['label'] != matched_label]
                                print(f"  点数集合: {cluster_info['points']}")
                                print(f"  包含点数: {cluster_info['size']}")
                                print("最近的点：", nearest_point_end)
                                print("最近的点索引：", nearest_index_end)
                                print("最近的点距离：", min_distance_end)
                                print("------------end-------------")
                                # print(
                                #     f"  中心点: 经度 {matching_rows['center']['lon']:.7f}, 纬度 {matching_rows['center']['lat']:.7f}")
                            # for i_end, cluster_item in enumerate(end_clusters):
                            #     if point_to_find in cluster_item['points']:




            # 更新 start_id
        start_id = df_batch['id'].max()
