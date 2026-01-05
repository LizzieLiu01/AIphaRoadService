import numpy as np

from sklearn.cluster import DBSCAN
from utils.slope_length_util import haversine, calculate_slope_length
from utils.gps_util import CoordinateConverter
from data_entity.analysis_pcc_sum import AnalysisPCCSUMManager, AnalysisPCCSUMModel
from data_entity.base_info_road import RoadDatabaseManager,RoadDataModel
from utils.geo_distance_util import bir_to_segments, point_to_road_distance,point_to_road_distance_direction
from data_entity.segment_tag import SegmentTagModel, SegmentTagManager
from utils.slope_length_util import (haversine_m)
# 数据库连接字符串（请修改为你的配置）
db_url = "mysql+pymysql://root:123456@localhost:3306/ai_database"
pcc_sum_db_manager = AnalysisPCCSUMManager(db_url)
road_data_db_manager = RoadDatabaseManager(db_url)
segment_tag_manager = SegmentTagManager(db_url)
road = road_data_db_manager.road_data_query(RoadDataModel,filters={"id":3})
# 假设从数据库获取到的 polyline 是一个字符串 "102.886935,37.612045;102.894258,37.612729"
polyline_str = road[0].bir_lon_lat
road_list = road_data_db_manager.get_road_data()
polyline = [tuple(map(float, point.split(','))) for point in polyline_str.split(';')]

# 目标点的坐标
point_orgin = (104.1323917,37.2509008)
point_dest = (104.1494867,37.2648197)
segments = bir_to_segments(road[0].bir_lon_lat)
orgin_lng, orgin_lat =  (104.1323917,37.2509008)
dest_lng, dest_lat = (104.1494867,37.2648197)
gcj_orgin_lng, gcj_orgin_lat = CoordinateConverter.wgs84_to_gcj02(float(orgin_lng), float(orgin_lat))
gcj_dest_lng, gcj_dest_lat = CoordinateConverter.wgs84_to_gcj02(float(dest_lng), float(dest_lat))
distances_orgin = point_to_road_distance(point_orgin, segments)
distances_desti = point_to_road_distance(point_dest, segments)
min_org=min(distances_orgin, key=lambda x: x["distance_m"])
min_desti=min(distances_desti, key=lambda x: x["distance_m"])
print(min_org["closest_point"])
print(min_desti["closest_point"])
point_orgin_1 = min_org["closest_point"]
point_dest_1 = min_desti["closest_point"]

# 计算 origin -> dest 向量
# vec_origin_to_dest = np.array([point_dest_1[0] - point_orgin_1[0], point_dest_1[1] - point_orgin_1[1]])

# 计算两个向量夹角的函数
def angle_between_vectors(vec1, vec2):
    dot_product = np.dot(vec1, vec2)
    norm_vec1 = np.linalg.norm(vec1)
    norm_vec2 = np.linalg.norm(vec2)
    cos_angle = np.clip(dot_product / (norm_vec1 * norm_vec2), -1.0, 1.0)
    return np.degrees(np.arccos(cos_angle))

# 判断折线中是否有段方向一致
def has_same_direction_segment(point_orgin_1,point_dest_1, polyline, threshold=10):
    vec_origin_to_dest = np.array([point_dest_1[0] - point_orgin_1[0], point_dest_1[1] - point_orgin_1[1]])
    # 遍历每一段
    for i in range(len(polyline) - 1):
        vec_segment = np.array([polyline[i + 1][0] - polyline[i][0], polyline[i + 1][1] - polyline[i][1]])
        angle = angle_between_vectors(vec_origin_to_dest, vec_segment)
        if angle < threshold:  # 如果夹角小于阈值，认为方向一致
            return True
    return False

# 判断是否有方向一致的路段
if has_same_direction_segment(point_orgin_1,point_dest_1, polyline):
    print("折线中存在方向一致的路段")
else:
    print("折线中没有方向一致的路段")
