from sqlalchemy import false

from data_entity.road_segment_info import RoadSegmentInfoModel, RoadSegmentInfoManager
from datetime import datetime
import numpy as np
import pandas as pd
from utils.slope_length_util import calculate_slope_percentage, haversine
from data_entity.road_segment_cluster_log import RoadSegmentClusterLogManager, RoadSegmentClusterLogModel
import requests
from data_entity.segment_tag import SegmentTagModel, SegmentTagManager
from data_entity.road_segments_tag_value import RoadSegmentTagValueModel, RoadSegmentTagValueManager
from data_entity.analysis_pcc_sum import AnalysisPCCSUMManager, AnalysisPCCSUMModel
import os
from conf.mysql_conf import get_url
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)
road_segment_log_manager = RoadSegmentClusterLogManager(db_url)
road_segment_info_manager = RoadSegmentInfoManager(db_url)
road_segment_tag_manager = RoadSegmentTagValueManager(db_url)
segment_tag_manager = SegmentTagManager(db_url)

analysis_data_db_manager = AnalysisPCCSUMManager(db_url)

def insert_tag_value(row):
    segment_tag = segment_tag_manager.segment_info_query(
        SegmentTagModel, filters={"id": row['tag_id']}
    )
    tag_name = segment_tag[0].bist_tag if segment_tag else ''
    tag_dic_parent = {
        "seg_tag_id": row['tag_id'],
        "seg_tag_name": tag_name,
        "seg_tag_value": row['tag_value'],
        "seg_tag_type": 0,
    }
    new_id = road_segment_tag_manager.insert_road_segment_tag_value(tag_dic_parent)
    segment_tag_max = segment_tag_manager.segment_info_query(
        SegmentTagModel, filters={"bist_tag": "最大坡度"}, is_equal=False
    )
    tag_max_name = segment_tag_max[0].bist_tag if segment_tag_max else ''
    tag_max_id = segment_tag_max[0].id if segment_tag_max else 0
    tag_dic_max = {
        "seg_tag_id": tag_max_id,
        "seg_tag_name": tag_max_name,
        "seg_tag_value": row['max_slope'],
        "seg_tag_type": 1,
        "seg_tag_parent": new_id
    }
    max_id = road_segment_tag_manager.insert_road_segment_tag_value(tag_dic_max)
    print(max_id)

    segment_tag_min = segment_tag_manager.segment_info_query(
        SegmentTagModel, filters={"bist_tag": "最小坡度"}, is_equal=False
    )
    tag_min_name = segment_tag_min[0].bist_tag if segment_tag_min else ''
    tag_min_id = segment_tag_min[0].id if segment_tag_min else 0
    tag_dic_min = {
        "seg_tag_id": tag_min_id,
        "seg_tag_name": tag_min_name,
        "seg_tag_value": row['min_slope'],
        "seg_tag_type": 1,
        "seg_tag_parent": new_id
    }
    min_id = road_segment_tag_manager.insert_road_segment_tag_value(tag_dic_min)
    print(min_id)

    segment_tag_avg = segment_tag_manager.segment_info_query(
        SegmentTagModel, filters={"bist_tag": "平均坡度"}, is_equal=False
    )
    tag_max_name = segment_tag_avg[0].bist_tag if segment_tag_avg else ''
    tag_max_id = segment_tag_avg[0].id if segment_tag_avg else 0
    tag_dic_avg = {
        "seg_tag_id": tag_max_id,
        "seg_tag_name": tag_max_name,
        "seg_tag_value": row['avg_slope'],
        "seg_tag_type": 1,
        "seg_tag_parent": new_id
    }
    avg_id = road_segment_tag_manager.insert_road_segment_tag_value(tag_dic_avg)
    print(avg_id)
    if (row['tag_value'] >=3000 and (row['avg_slope'] <=-3 or row['avg_slope'] >=3)):
        segment_tag_avg = segment_tag_manager.segment_info_query(
            SegmentTagModel, filters={"bist_tag": "长坡路段"}, is_equal=False
        )
        tag_max_name = segment_tag_avg[0].bist_tag if segment_tag_avg else ''
        tag_max_id = segment_tag_avg[0].id if segment_tag_avg else 0
        tag_dic_avg = {
            "seg_tag_id": tag_max_id,
            "seg_tag_name": tag_max_name,
            "seg_tag_value": row['avg_slope'],
            "seg_tag_type": 1,
            "seg_tag_parent": new_id
        }
    return new_id


def road_segment():
    list = road_segment_log_manager.query()
    list_dicts = [item.to_dict() for item in list]  # 使用 `to_dict` 转换每个对象
    df = pd.DataFrame(list_dicts)
    grouped = df.groupby('cluster_seq')
    result = []
    start_lon, start_lat = [], []
    for cluster_seq, group in grouped:
        item_group = group.groupby("cluster_type")
        if len(item_group) > 1:
            for cluster_type, item in item_group:
                avg_cluster_count = group['cluster_count'].mean()  # 计算平均值
                print(f"Group: {cluster_seq}, Type: {cluster_type}, Avg cluster_count: {avg_cluster_count}")
                # 3. 根据 cluster_count 排序
                group_sorted = group.sort_values(by='cluster_count', ascending=True)

                # 4. 筛选出 cluster_count > 平均值的行
                filtered_group = group_sorted[group_sorted['cluster_count'] >= avg_cluster_count]
                # 换成只取最高的聚类
                # row = group_sorted.iloc[0]

                row=item.iloc[0]
                if cluster_type == 0:  # 起点
                    start_lon, start_lat = row['langi'], row['lati']
                elif cluster_type == 1:  # 终点
                    end_lon, end_lat = row['langi'], row['lati']
                    data= analysis_data_db_manager.get_Analysis_data(AnalysisPCCSUMModel, filters={"id":row['near_analysis_id']})
                    points = data[0]["points"]
                    points_array = [[float(x) for x in point.split(',')] for point in points.split(';')]
                    df_nearest_point = pd.DataFrame(points_array, columns=["latitude", "longitude"])
                    df_nearest_point.iloc[:, [0, 1]] = df_nearest_point.iloc[:, [1, 0]].values
                    points_str = ';'.join(
                        df_nearest_point.apply(lambda row: f"{row['latitude']},{row['longitude']}", axis=1))
                    result.append({
                        'cluster_seq': cluster_seq,
                        'road_id': row['road_id'],
                        'start_lon': start_lon,
                        'start_lat': start_lat,
                        'tag_id': row['tag_id'],
                        'near_analysis_id': row['near_analysis_id'],
                        'tag_value': row['tag_value'],
                        'max_slope': row['max_slope'],
                        'min_slope': row['min_slope'],
                        'avg_slope': row['avg_slope'],
                        'points':points_str,
                        'end_lon': end_lon,
                        'end_lat': end_lat
                    })
    # 将结果转为 DataFrame
    result_df = pd.DataFrame(result)
    for _, row in result_df.iterrows():
        new_id = insert_tag_value(row)
        data_dict = {
            "bir_id": row['road_id'],  # 道路id
            "birs_tag_id": new_id,
            "birs_origin": f"{row['start_lon']},{row['start_lat']}",
            "birs_destination": f"{row['end_lon']},{row['end_lat']}",
            "near_analysis_id":row['near_analysis_id'],
            "birs_points":row['points'],
            "birs_update_time": datetime.now(),  # datetime 格式
            "birs_creator": "admin",
            "birs_updator": "admin"
        }
        inserted_id = road_segment_info_manager.insert_road_segment(data_dict)
        print(inserted_id)

    print(result_df)


if __name__ == '__main__':
    road_segment()
