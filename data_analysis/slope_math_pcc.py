import pymysql
import pandas as pd
from utils.slope_length_util import haversine, calculate_slope_length
from utils.gps_util import CoordinateConverter
from data_entity.analysis_pcc_sum import AnalysisPCCSUMManager, AnalysisPCCSUMModel
from data_entity.base_info_road import RoadDatabaseManager
from utils.geo_distance_util import bir_to_segments, point_to_road_distance,get_road_id
from data_entity.segment_tag import SegmentTagModel, SegmentTagManager
from utils.geo_distance_util import haversine_distance_m
# 数据库连接字符串（请修改为你的配置）
import os
from conf.mysql_conf import get_url
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)
pcc_sum_db_manager = AnalysisPCCSUMManager(db_url)

road_data_db_manager = RoadDatabaseManager(db_url)

segment_tag_manager = SegmentTagManager(db_url)

#分析pcc数据将分析只分析连续数据
# 从数据库中读取数据
def fetch_data():
    # 创建数据库连接
    conn = pymysql.connect(host='127.0.0.1', user='root', password='123456', db='ai_database')

    query = """
    WITH FlaggedData AS (
    SELECT 
        id,
        group_flag,
        device_id,
        device_time,
        device_date,
        lati,
        longi,
        heading,
        slope,
        CASE
            WHEN slope <= -1 THEN '下坡'
            WHEN slope >= 1 THEN '上坡'
            ELSE '平路'
        END AS road_type,
        flag
    FROM protocol_21_pcc_data
    WHERE flag = '正常' 
),
ContinuousData AS (
    SELECT 
        id,
        group_flag,
        device_id,
        device_time,
        device_date,
        lati,
        longi,
        heading,
        slope,
        road_type,
        flag,
        LEAD(device_time) OVER (PARTITION BY group_flag ORDER BY device_time) AS next_device_time,
        LEAD(lati) OVER (PARTITION BY group_flag ORDER BY device_time) AS next_lati,
        LEAD(longi) OVER (PARTITION BY group_flag ORDER BY device_time) AS next_longi
    FROM FlaggedData
)
SELECT 
    id,
    group_flag,
    device_id,
    device_time,
    device_date,
    lati,
    longi,
    heading,
    slope,
    road_type,
    flag
FROM ContinuousData
WHERE 
    TIMESTAMPDIFF(SECOND, FROM_UNIXTIME(device_time / 1000), FROM_UNIXTIME(COALESCE(next_device_time, device_time) / 1000)) <= 300
    AND ABS(lati - COALESCE(next_lati, lati)) <= 0.01
    AND ABS(longi - COALESCE(next_longi, longi)) <= 0.01
ORDER BY group_flag, device_time;
    """
    # 执行查询
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def analyze_road_segments(data):
    road_segments = []
    grouped_data = data.groupby('group_flag')
    for group_flag, group in grouped_data:
        flag_data = group.groupby('road_type')
        for flag, data in flag_data:
            if len(data) > 1:
                road_segments.append(get_segment(flag, data))
    return road_segments


def get_segment(flag, data):
    min_slope = float(data['slope'].min())
    max_slope = float(data['slope'].max())
    avg_slope = float(data['slope'].mean())
    # 生成points字符串（更高效的方式）
    points_str = ';'.join(data['lati'].astype(str) + ',' + data['longi'].astype(str))
    road_segments = {
        'start_time': data.iloc[0]['device_time'],
        'end_time': data.iloc[-1]['device_time'],
        'device_id': data.iloc[0]['device_id'],
        'origin': f"{data.iloc[0]['longi']},{data.iloc[0]['lati']}",  # 起点：纬度,经度,
        'destination': f"{data.iloc[-1]['longi']},{data.iloc[-1]['lati']}",  # 终点：纬度,经度,
        'min_slope': min_slope,
        'max_slope': max_slope,
        'avg_slope': avg_slope,
        'max_longi': float(data['longi'].min()),
        'min_longi': float(data['longi'].max()),
        'max_lati': float(data['lati'].min()),
        'min_lati': float(data['lati'].max()),
        'flat_distance': haversine_distance_m(data.iloc[0]['lati'], data.iloc[0]['longi'], data.iloc[-1]['lati'],
                                   data.iloc[-1]['longi']),
        'slope_length': calculate_slope_length(data.iloc[0]['lati'], data.iloc[0]['longi'], 0,
                                               data.iloc[-1]['lati'], data.iloc[-1]['longi'], 0, avg_slope),
        'points': points_str,  # 存储该段的所有点
        'flag': flag
    }
    print(road_segments)
    return road_segments


# 主函数
def main():
    # 从数据库中读取数据

    # 示例使用
    data = fetch_data()  # 假设你已经从数据库中获取了数据
    road_segments = analyze_road_segments(data)

    # 打印结果
    for segment in road_segments:
        road_list = road_data_db_manager.get_road_data()
        road_id = get_road_id(road_list, segment["origin"], segment["destination"])
        segment_tag = segment_tag_manager.segment_info_query(
            SegmentTagModel, filters={"bist_tag": segment['flag']}
        )
        tag_value = segment['slope_length']
        if segment['flag'] == "平路":
            tag_value = segment['flat_distance']
        tag_id = segment_tag[0].id if segment_tag else 0
        analysis = AnalysisPCCSUMModel(
            device_id=segment["device_id"],
            road_id=road_id,
            time_start=segment["start_time"],
            time_end=segment["end_time"],
            origin=segment["origin"],
            destination=segment["destination"],
            tag_id=tag_id,
            tag_value=tag_value,
            max_longi=segment["max_longi"],
            min_longi=segment["min_longi"],
            max_lati=segment["max_lati"],
            min_lati=segment["min_lati"],
        )
        new_id = pcc_sum_db_manager.insert_data(analysis)
        print("入库成功，ID:", new_id)


if __name__ == "__main__":
    main()
