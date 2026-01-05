import math
import pandas as pd
from utils.slope_length_util import haversine_m
import numpy as np
import pymysql
from utils.gps_util import CoordinateConverter
from data_entity.base_info_road import RoadDatabaseManager
from utils.geo_distance_util import bir_to_segments, point_to_road_distance, has_same_direction_segment
from data_entity.curve_analysis_result import CurveAnalysisResultModel, CurveAnalysisResultManager
from data_entity.dwd_analysis_curve_data import AnalysisCurveDataModel, AnalysisCurveDataManager
from utils.turn_util import points
from utils.geo_distance_util import get_road_id
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), 'conf'))
from conf.odps_config import ConfigManager
from conf.database_conf import MySQLQuery
from conf.mysql_conf import MysqlConfigManager,get_url

# 数据库连接字符串（请修改为你的配置）
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)

curve_manager = CurveAnalysisResultManager(db_url)
road_data_db_manager = RoadDatabaseManager(db_url)
device_curve_db_manager = AnalysisCurveDataManager(db_url)

mysql_manager = MySQLQuery(config_file=config_file_path)
config_manager = ConfigManager(config_file=config_file_path)

# 初始化 ODPS 客户端
odps = config_manager.initialize_odps()


def query_data(device_id, start_date, end_date):
    """
    查询表 ods_veh_st_collect_data_protocol_21_p_1d，使用 Unix 时间戳范围查询
    """
    sql = f"""
    WITH FlaggedData AS (
        SELECT      
            device_id,
            device_time,
            longi,
            lati,
            heading      
        FROM ods_veh_st_collect_data_protocol_21_p_1d 
        WHERE device_id = {device_id}      and longi >=119.680116 and longi <=120.545851 and lati>=26.812858  and lati<=27.627077
        AND ds >= '{start_date}' 
        AND ds <= '{end_date}'          
        ORDER BY device_id, device_time      
    ),
    ContinuousData AS (
        SELECT 
            device_id,
            device_time,
            longi,
            lati,         
            heading,
            LEAD(device_time) OVER (PARTITION BY device_id ORDER BY device_time) AS next_device_time,
            LEAD(lati) OVER (PARTITION BY device_id ORDER BY device_time) AS next_lati,
            LEAD(longi) OVER (PARTITION BY device_id ORDER BY device_time) AS next_longi
        FROM FlaggedData
    )
    SELECT 
        device_id,
        device_time,
        longi,
        lati,
        heading  
    FROM ContinuousData
    WHERE 
        UNIX_TIMESTAMP(FROM_UNIXTIME(CAST(COALESCE(device_time, 0) / 1000 AS BIGINT))) 
        - UNIX_TIMESTAMP(FROM_UNIXTIME(CAST(COALESCE(next_device_time, device_time) / 1000 AS BIGINT))) <= 300
        AND ABS(COALESCE(lati, 0) - COALESCE(next_lati, lati)) <= 0.01
        AND ABS(COALESCE(longi, 0) - COALESCE(next_longi, longi)) <= 0.01
    ORDER BY device_id, device_time;
    """

    try:
        result = odps.execute_sql(sql).open_reader()
        result_data = []
        for record in result:
            result_data.append(dict(record))  # Convert each record to a dictionary

        return result_data
    except Exception as e:
        print(f"查询失败: {e}")
        return []


def fetch_data():
    # 创建数据库连接
    conn = pymysql.connect(host='127.0.0.1', user='root', password='123456', db='ai_database')
    query = """
    WITH FlaggedData AS (
    SELECT      
        device_id,
         device_time,
         longi,
         lati,
         heading      
    FROM ads_veh_st_collect_data_protocol_21_list      
    order by device_id,device_time      
),
ContinuousData AS (
    SELECT 
        device_id,
         device_time,
         longi,
         lati,         
         heading  ,
        LEAD(device_time) OVER (PARTITION BY device_id ORDER BY device_time) AS next_device_time,
        LEAD(lati) OVER (PARTITION BY device_id ORDER BY device_time) AS next_lati,
        LEAD(longi) OVER (PARTITION BY device_id ORDER BY device_time) AS next_longi
    FROM FlaggedData
)
SELECT 
    device_id,
         device_time,        
         longi,
         lati,
         heading  
FROM ContinuousData
WHERE 
    TIMESTAMPDIFF(SECOND, FROM_UNIXTIME(device_time / 1000), FROM_UNIXTIME(COALESCE(next_device_time, device_time) / 1000)) <= 300
    AND ABS(lati - COALESCE(next_lati, lati)) <= 0.01
    AND ABS(longi - COALESCE(next_longi, longi)) <= 0.01
ORDER BY device_id, device_time;
    """
    # 执行查询
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def get_device_ids(start_date, end_date):
    sql = f"""SELECT device_id    FROM   ods_veh_st_collect_data_protocol_21_p_1d  WHERE   ds>='{start_date}' and  ds<='{end_date}'
    AND device_id 
in ( SELECT   device_id  FROM  dim_st_device_p_1d WHERE  ds>='{start_date}' and  ds<='{end_date}'  
AND  vehicle_id>0 
    and vehicle_id 
    in(
         SELECT  svp.id FROM dim_st_vehicle_p_1d as svp
         ,dim_st_vehicle_type AS  svt
          WHERE    
             svp.ds >='{start_date}' and   svp.ds<='{end_date}'
           AND  LENGTH(svp.vehicle_identi_code)>10  
           AND  svp.vehicle_type_id = svt.vehicle_type_id
        )
)
  GROUP BY device_id   
           """
    try:
        result = odps.execute_sql(sql).open_reader()
        result_data = []
        for record in result:
            result_data.append(dict(record))  # Convert each record to a dictionary

        return result_data
    except Exception as e:
        print(f"查询失败: {e}")
        return []


def get_list(df):
    result = []
    if not df.empty:
        group = df.explode('heading')
        group['heading'] = group['heading'].astype(float)
        # 1. 计算 heading 差值
        group['heading_diff'] = group['heading'] - group['heading'].shift(1)

        # 2. 映射为符号：-1 / 0 / 1
        group['diff_sign'] = np.sign(group['heading_diff'])

        # 3. 首行补一下（否则是 NaN）
        group['diff_sign'] = group['diff_sign'].fillna(0)

        # 4. 当符号发生变化时，开启新 segment
        group['segment_id'] = (group['diff_sign'] != group['diff_sign'].shift(1)).cumsum()

        seg_list = []
        # 5. 连续分组
        for seg_id, segment in group.groupby('segment_id'):
            if len(segment) > 1:
                seg_list.append({
                    "device_id": segment.iloc[0]["device_id"],
                    "start_time": segment.iloc[0]["device_time"],
                    "end_time": segment.iloc[-1]["device_time"],
                    "origin": f"{segment.iloc[0]['longi']},{segment.iloc[0]['lati']}",
                    "destination": f"{segment.iloc[-1]["longi"]},{segment.iloc[-1]["lati"]}",
                    "points": ';'.join(
                        segment.apply(lambda row: f"{row['longi']},{row['lati']}", axis=1)),
                    "headings": ",".join(segment["heading"].astype(str)),
                    "heading_diffs": ",".join(segment["heading_diff"].astype(str)),
                    "signed_turn": np.sum(segment["heading_diff"]),
                    "diff_sign": segment.iloc[0]["diff_sign"]
                })
        result = unit_device_curve_seg(seg_list)
    return result


def unit_device_curve_seg(segments):
    df = pd.DataFrame(segments)
    result_list = []
    try:
        if len(df) > 0:
            df['device_date'] = pd.to_datetime(df['start_time'], unit='ms').dt.date
            group_list = df.groupby(['device_id', 'device_date'])
            for keys, group in group_list:
                # 识别road_type变化点
                # 注意：shift(1)会比较当前行和前一行，当不同时则为True
                group['segment_id'] = (group['diff_sign'] != group['diff_sign'].shift(1)).cumsum()
                result = []
                # 按连续相同diff_sign的进一步分组
                for seg_id, segment in group.groupby('segment_id'):
                    if not segment.empty:
                        if len(segment) == 1:
                            headings = segment.iloc[0]["headings"]
                            heading_count = len(
                                [h for h in headings.split(",") if h.strip() != ""]
                            )
                            if heading_count > 2:
                                result.append(segment.iloc[0].to_dict())
                        else:
                            result.append({
                                "id": seg_id,
                                "device_id": segment.iloc[0]["device_id"],
                                "start_time": segment.iloc[0]["start_time"],
                                "end_time": segment.iloc[-1]["end_time"],
                                "origin": segment.iloc[0]["origin"],
                                "destination": segment.iloc[-1]["destination"],
                                "points": ';'.join(segment["points"].astype(str)),
                                "headings": ",".join(segment["headings"].astype(str)),
                                "heading_diffs": ",".join(segment["heading_diffs"].astype(str)),
                                "signed_turn": np.sum(segment["signed_turn"]),
                                "diff_sign": segment.iloc[0]["diff_sign"]
                            })
                result_list = get_unit_segment(result)
    except KeyError as e:
        print("df", df)
        print(e)
    return result_list


def get_unit_segment(result):
    np_result = pd.DataFrame(result)
    merged_segments = []
    if len(np_result) > 1:
        np_result['group_id'] = (np_result['diff_sign'] != np_result['diff_sign'].shift(1)).cumsum()
        for group_id, segment in np_result.groupby('group_id'):
            current = segment.iloc[0].to_dict()
            if group_id != 0:
                for i in range(1, len(segment)):
                    row = segment.iloc[i]
                    lon1, lat1 = map(float, current["destination"].split(','))
                    lon2, lat2 = map(float, row["origin"].split(','))
                    # 计算 current.destination → row.origin 距离
                    dist = haversine_m(lat1, lon1, lat2, lon2)
                    if dist <= 200:
                        current["end_time"] = row["end_time"]
                        current["destination"] = row["destination"]
                        current["points"] += ";" + row["points"]
                        current["headings"] += "," + row["headings"]
                        current["heading_diffs"] += "," + row["heading_diffs"]
                        current["signed_turn"] += row["signed_turn"]
                    else:
                        merged_segments.append(row.to_dict())
                merged_segments.append(current)
    return merged_segments


road_list = road_data_db_manager.get_road_data()
# road_id = get_road_id(road_list, "120.3150338,27.4482125", "120.253778,27.4296618")
device_ids = get_device_ids("20251106", "20251107")
if len(device_ids) > 0:
    for item in device_ids:
        df_data = query_data(item["device_id"], "20251106", "20251107")
        if len(df_data) > 0:
            df = pd.DataFrame(df_data)
            try:
                group_device = df.groupby("device_id")
                df['device_date'] = pd.to_datetime(df['device_time'], unit='ms').dt.date
                group = df.groupby(['device_id', 'device_date'])
                for (device_id, device_date), group_item in group:
                    group_item = group_item.reset_index(drop=True)
                    merged = get_list(group_item)
                    # 再进行合并
                    merged_segments = get_unit_segment(merged)
                    for segment in merged_segments:
                        road_id = get_road_id(road_list, segment["origin"], segment["destination"])
                        if road_id != 0:
                            new_id = device_curve_db_manager.insert_segment(
                                device_id=segment["device_id"],
                                start_time=segment["start_time"],
                                end_time=segment["end_time"],
                                origin=segment["origin"],
                                road_id=road_id,
                                destination=segment["destination"],
                                points=segment["points"],
                                headings=segment["headings"],
                                heading_diffs=segment["heading_diffs"],
                                signed_turn=segment["signed_turn"],
                                diff_sign=segment["diff_sign"]
                            )
                            print("new_id", new_id)
            except Exception as e:
                print(f"未知错误: {type(e).__name__}: {e}")
                print(f"Warning: Column {e} is missing. Skipping this operation.")
