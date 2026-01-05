from data_entity.device_data import DeviceDataModel, DeviceDatabaseManager
from data_entity.road_segment import RoadSegmentManager
from data_entity.segment_tag import SegmentTagModel, SegmentTagManager
from data_entity.pcc_data import PCCDataModelManager
from data_entity.base_info_road import RoadDataModel, RoadDatabaseManager
from datetime import datetime

from utils.slope_length_util import calculate_slope_percentage, haversine
from data_entity.analysis_data import AnalysisDataModel, AnalysisDatabaseManager
import requests

import os
from conf.mysql_conf import get_url
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)

road_segment = RoadSegmentManager(db_url)

segment_tag_manager = SegmentTagManager(db_url)

pcc_data_manager = PCCDataModelManager(db_url)

road_db_manager = RoadDatabaseManager(db_url)

analysis_data_db_manager = AnalysisDatabaseManager(db_url)

device_data_db_manager = DeviceDatabaseManager(db_url)



def road_segment():
    device_data_list = device_data_db_manager.device_data_group_by_day_detail(DeviceDataModel)
    print("device_data", device_data_list[0].to_json())

    for data in device_data_list:
        road = get_road_name(data.lati, data.longi)
        road_info = road_db_manager.road_data_query(RoadDataModel, filters={"bir_gd_code": road['road_id']})
        if road_info:
            road_id = road_info[0].id  # Safely access the first element
        else:
            # If no matching road data is found, create a new entry
            road_data_dict = {
                'bir_gd_code': road['road_id'],
                'bir_name': road['road_name'],
                'bir_province': road['province'],
                'bir_city': road['city'],
                'bir_district': road['district']
            }
            road_id = road_db_manager.insert_road_data(road_data_dict)

        count = device_data_db_manager.device_data_count(DeviceDataModel, filters={"device_id": data.device_id})
        if count:
            # 每次批量处理的记录数
            batch_size = 10
            # 计算循环次数
            total_batches = (count // batch_size) + (1 if count % batch_size > 0 else 0)
            for batch_index in range(total_batches):
                offset = batch_index * batch_size
                values = device_data_db_manager.device_datas_query(
                    DeviceDataModel,
                    filters={"device_id": data.device_id},
                    limit=batch_size,
                    offset=offset
                )
                if not values or len(values) < 2:
                    continue
                value_dicts = [v.to_dict() for v in values]
                point1 = value_dicts[0]
                point2 = value_dicts[-1]
                lat1, lon1, alt1 = point1["lati"], point1["longi"], point1["altitude"]
                lat2, lon2, alt2 = point2["lati"], point2["longi"], point2["altitude"]
                time1,time2=point1['device_time'] ,point2['device_time']
                # 如果时间戳是毫秒单位，转换为秒
                if time1 > 1e10:  # 大于十亿的时间戳很可能是毫秒级时间戳
                    time1 = time1 / 1000
                if time2 > 1e10:  # 同理
                    time2 = time2 / 1000
                # 将 Unix 时间戳转换为 datetime 对象
                time1_dt = datetime.utcfromtimestamp(time1)
                time2_dt = datetime.utcfromtimestamp(time2)

                # 计算时间差（返回一个 timedelta 对象）
                time_diff = time2_dt - time1_dt

                # 获取时间差的秒数
                time_diff_seconds = time_diff.total_seconds()
                distance = haversine(lat1, lon1, lat2, lon2) * 1000
                if 20 < distance < 500 and time_diff_seconds < 30:
                    # 坡度
                    slope_value = calculate_slope_percentage(
                        lat1, lon1, alt1,
                        lat2, lon2, alt2
                    )
                    if slope_value > 3:
                        trend = "上坡"
                    elif slope_value < -3:
                        trend = "下坡"
                    else:
                        trend = "平路"
                    segment_tag = segment_tag_manager.segment_info_query(
                        SegmentTagModel, filters={"bist_tag": trend}
                    )
                    tag_value = slope_value
                    if trend == "平路":
                        tag_value=distance
                    tag_id = segment_tag[0].id if segment_tag else 0
                    analysis = AnalysisDataModel(
                        device_id=data.device_id,
                        road_id=road_id,
                        time_start=point1["device_time"],
                        time_end=point2["device_time"],
                        origin=f"{point1['longi']},{point1['lati']}",
                        destination=f"{point2['longi']},{point2['lati']}",
                        tag_id=tag_id,
                        tag_value=tag_value,
                        max_longi=max(p["longi"] for p in value_dicts),
                        min_longi=min(p["longi"] for p in value_dicts),
                        max_lati=max(p["lati"] for p in value_dicts),
                        min_lati=min(p["lati"] for p in value_dicts),
                    )
                    new_id = analysis_data_db_manager.insert_analysis_data(analysis)
                    print("入库成功，ID:", new_id)



def get_road_name(latitude, longitude):
    # 高德地图逆地理编码 API URL
    url = "https://restapi.amap.com/v3/geocode/regeo"
    api_key = '9abeb46060fa8602dec06f6ff27a0fa4'
    # 参数设置
    params = {
        'key': api_key,  # 高德 API Key
        'location': f"{longitude},{latitude}",  # 经度,纬度
        'radius': 1000,  # 查询半径，单位米
        'extensions': 'all',  # 返回详细信息
        'batch': 'false',  # 是否批量请求
        'roadlevel': 1  # 路名级别
    }

    # 发送请求
    response = requests.get(url, params=params)

    # 解析返回结果
    if response.status_code == 200:
        result = response.json()
        print(result)
        if result['status'] == '1':
            # 提取路名信息
            road_info = {
                'road_name': result['regeocode']['roads'][0]['name'],
                'province': result['regeocode']['addressComponent']['province'],
                'city': result['regeocode']['addressComponent']['city'],
                'district': result['regeocode']['addressComponent']['district'],
                'road_id': result['regeocode']['roads'][0]['id']
            }
            return road_info
        else:
            return "未能找到路名"
    else:
        return f"请求失败，状态码：{response.status_code}"



latitude = 37.265902  # 示例经度
longitude = 104.150816  # 示例纬度

if __name__ == '__main__':
    road_segment()
# road_name = get_road_name(latitude, longitude, api_key)
# print(f"路名：{road_name}")
