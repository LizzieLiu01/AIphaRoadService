import pandas as pd
import pymysql
from utils.slope_length_util import haversine_m, calculate_slope_length
from shapely.geometry import LineString, MultiLineString, Polygon
from sklearn.cluster import DBSCAN
from shapely.ops import unary_union
import numpy as np
import random, string
from math import radians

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

def calculate_turn_rate(diff_val, lat1, lon1, lat2, lon2):
    diff=abs(diff_val)
    if diff > 180:
        diff = 360 - diff

    # 弧度制
    diff_rad = diff * np.pi / 180

    d_m = haversine_m(lat1, lon1, lat2, lon2)
    if d_m <= 0 or diff_rad == 0:
        return 0.0

    curvature = diff_rad / d_m  # κ = Δθ(rad) / Δs
    return curvature
