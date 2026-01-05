import random

import numpy as np
import pandas as pd
from utils.slope_length_util import haversine_m, calculate_slope_length
from data_entity.ads_veh_alarm_list import AdsVehAlarmModel, DatabaseManager
from data_entity.device_data import DeviceDataModel, DeviceDatabaseManager
from data_entity.base_info_road import RoadDataModel, RoadDatabaseManager
from data_entity.device_info import DeviceInfoModelManager
from data_entity.vehicle_type import VehicleTypeModel, VehicleTypeModelManager
from data_entity.vehicle import VehicleDataModel, VehicleModelManager
from flask import Flask, request, jsonify
import datetime
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from utils.gps_util import CoordinateConverter
from utils.code_util import convert_int64_to_int, bir_to_segments,replace_nan_with_none
from utils.turn_util import mark_turning_points
from utils.geo_distance_util import bir_to_segments, point_to_road_distance
from data_entity.device_info import DeviceInfoModel
from data_entity.analysis_data import AnalysisDataModel, AnalysisDatabaseManager
from data_entity.road_segment_info import RoadSegmentInfoManager, RoadSegmentInfoModel
from data_entity.road_segments_tag_value import RoadSegmentTagValueModel, RoadSegmentTagValueManager
from data_entity.pcc_data_copy1 import PCCDataCopyModel, PCCDataCopyManager
from utils.code_util import generate_code
from data_entity.dwd_analysis_curve_data import  AnalysisCurveDataModel,AnalysisCurveDataManager

import os
from conf.mysql_conf import get_url
app = Flask(__name__)


# 简单的 Schema 定义
class AlarmSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = AdsVehAlarmModel


alarms_schema = AlarmSchema(many=True)
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_file_path = os.path.join(project_dir, 'conf', 'config.ini')
db_url = get_url(config_file_path)
print("db_url",db_url)
db_manager = DatabaseManager(db_url)
device_db_manager = DeviceDatabaseManager(db_url)
road_db_manager = RoadDatabaseManager(db_url)

vehicle_info_db_manager = VehicleModelManager(db_url)
vehicle_type_db_manager = VehicleTypeModelManager(db_url)
device_info_db_manager = DeviceInfoModelManager(db_url)
analysis_data_db_manager = AnalysisDatabaseManager(db_url)

road_seg_info_manager = RoadSegmentInfoManager(db_url)

road_seg_tag_manager = RoadSegmentTagValueManager(db_url)

pcc_data_copy_manager = PCCDataCopyManager(db_url)

analysis_curve_data_manager = AnalysisCurveDataManager(db_url)


# GET 接口 - 根据ID获取单个报警详情
@app.route('/api/alarms', methods=['GET'])
def get_alarm_by_id():
    # 查询列表
    alarm_list = db_manager.get_alarms()
    alarms_data = [alarm.to_dict() for alarm in alarm_list]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": {
            "alarms": alarms_data,
            "total": len(alarms_data),
            "limit": 10,
            "offset": 0
        },
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 获取设备信息数据
@app.route('/api/device_data', methods=['POST'])
def device_data():
    params = request.get_json()
    print("收到的参数params：", params)

    # 统一类型转换处理
    parsed = {
        "device_id": int(params.get("device_id")),
        "start_longi": float(params.get("start_longi")),
        "end_longi": float(params.get("end_longi")),
        "start_lat": float(params.get("start_lat")),
        "end_lat": float(params.get("end_lat")),
        "device_date": params.get("date"),
    }
    # limit = int(params.get("limit", 10))
    # offset = int(params.get("offset", 0))
    # 自动过滤掉 None
    filters = {k: v for k, v in parsed.items() if v is not None}
    limit = 5000
    print("收到的参数filters：", filters)
    device_list = device_db_manager.device_datas_query(DeviceDataModel, filters, limit, 0)
    device_data = [alarm.to_dict() for alarm in device_list]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": device_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 获取道路信息数据
@app.route('/api/device_info', methods=['POST'])
def device_info():
    params = request.get_json()
    print("收到的参数params：", params)
    vehicle_id = params.get("vehicle_id")
    filters = {}
    if vehicle_id:
        try:
            filters["vehicle_id"] = int(vehicle_id)  # 转换为整数类型
        except ValueError:
            filters["vehicle_id"] = vehicle_id  # 保持为字符串类型（如果是字符串类型）
    print("收到的参数filters：", filters)
    device_list = device_info_db_manager.device_info_query(DeviceInfoModel, filters, 200, 0)
    device_data = [{
        "device_id": road.device_id,
        "product_name": road.product_name
    } for road in device_list]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": device_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 获取道路信息数据
@app.route('/api/road_data', methods=['POST'])
def road_data():
    params = request.get_json()
    print("收到的参数params：", params)
    bir_name = params.get("name")
    limit = 5000
    filters = {}
    if bir_name:
        try:
            filters["bir_name"] = int(bir_name)  # 转换为整数类型
        except ValueError:
            filters["bir_name"] = bir_name  # 保持为字符串类型（如果是字符串类型）
    print("收到的参数filters：", filters)
    road_list = road_db_manager.road_data_query(RoadDataModel, filters, limit, 0)
    road_data = [road.to_dict() for road in road_list]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": road_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 插入道路信息数据
@app.route('/api/road_insert', methods=['POST'])
def road_insert():
    params = request.get_json()
    print("收到的参数params：", params)

    # 构造要插入的数据
    road_data_dict = {
        "bir_gd_code": generate_code(prefix="RC"),
        "bir_name": params.get("name"),
        "bir_province": params.get("province"),
        "bir_city": params.get("city"),
        "bir_district": params.get("district"),
        "bir_county": params.get("county"),
        "bir_origin": params.get("origin"),
        "bir_destination": params.get("destination"),
        "bir_lon_lat": params.get("lon_lat"),
        "bir_creator": "admin",
        "bir_updator": "admin",
        "bir_create_time": datetime.datetime.now().isoformat(),
        "bir_update_time": datetime.datetime.now().isoformat()
    }

    # 调用插入接口
    new_id = road_db_manager.insert_road_data(road_data_dict)

    # 打印插入结果
    print("新插入道路数据 ID:", new_id)
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": new_id,
        "timestamp": datetime.datetime.now().isoformat()
    })


@app.route('/api/road_update', methods=['POST'])
def road_update():
    params = request.get_json()
    result = road_db_manager.update_road_data(
        filters={"id": 14},
        update_fields={
            "bir_name": params.get("name"),
            "bir_update_time": datetime.datetime.now().isoformat()
        }
    )
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": result,
        "timestamp": datetime.datetime.now().isoformat()
    })


# POST 接口 - 获取车型信息
@app.route('/api/vehicle_type', methods=['POST'])
def vehicle_type():
    params = request.get_json()
    print("收到的参数params：", params)
    vehicle_type_list = vehicle_type_db_manager.vehicle_type_group()
    vehicle_type_data = [
        {
            "vehicle_brand": row.vehicle_brand,
            "vehicle_type": row.vehicle_type
        }
        for row in vehicle_type_list
    ]

    return jsonify({
        "code": 200,
        "message": "成功",
        "data": vehicle_type_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 根据车型获取车的基本信息
@app.route('/api/vehicle_info_list', methods=['POST'])
def vehicle_info_list():
    params = request.get_json()
    print("收到的参数params：", params)
    filters = {k: v for k, v in {
        "vehicle_brand": params.get("vehicle_brand"),
        "vehicle_type": params.get("vehicle_type"),
    }.items() if v}
    fields = ["id", "vehicle_id", "vehicle_name", "vehicle_identi_code", "vehicle_brand", "vehicle_type"]
    result = vehicle_info_db_manager.query_vehicle_with_type(
        VehicleDataModel,
        VehicleTypeModel,
        filters=filters,
        fields=fields,
        limit=None
    )
    vehicle_type_data = [
        {
            "vehicle_id": row.id,
            "vehicle_identi_code": row.vehicle_identi_code,
            "vehicle_name": row.vehicle_name
        }
        for row in result
    ]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": vehicle_type_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 根据车device_ids和road获取不同轨迹路线的基本信息
@app.route('/api/device_list', methods=['POST'])
def device_list():
    params = request.get_json()
    print("收到的参数params：", params)

    device_ids = params.get("device_ids")
    road_id = params.get("road_id")
    limit = 2000
    filters = {}
    road_filters = {}
    fields = ["device_id", "device_time", "vehicle_id", "road_flag", "altitude", "longi", "lati", "weather",
              "gps_speed", "group_flag", "heading", "positionoffset", "ins_fuelcon", "brk_pedal_press_level",
              "eng_torque", "slopeoffset", "slope", "curva_r", "flag"]
    segments = []
    if device_ids:  # 非空才加
        filters["device_id"] = device_ids
    if road_id:  # 非空才加
        road_filters["id"] = road_id
        road_info = road_db_manager.road_data_query(RoadDataModel, road_filters, 1, 0)
        # 从 road_info 获取起点和终点的经纬度
        start_longi = float(road_info[0].bir_origin.split(",")[0])  # 起点经度
        end_longi = float(road_info[0].bir_destination.split(",")[0])  # 终点经度

        start_lat = float(road_info[0].bir_origin.split(",")[1])  # 起点纬度
        end_lat = float(road_info[0].bir_destination.split(",")[1])  # 终点纬度
        segments = bir_to_segments(road_info[0].bir_lon_lat)

        # 根据大小关系自动赋值经度范围
        if start_longi < end_longi:
            filters["longi"] = [start_longi, end_longi]  # 经度范围
        else:
            filters["longi"] = [end_longi, start_longi]

        # 根据大小关系自动赋值纬度范围
        if start_lat < end_lat:
            filters["lati"] = [start_lat, end_lat]  # 纬度范围
        else:
            filters["lati"] = [end_lat, start_lat]

    device_list = device_db_manager.device_data_and_info_query(DeviceDataModel,
                                                               DeviceInfoModel,
                                                               filters=filters,
                                                               fields=fields,
                                                               limit=limit,
                                                               )

    device_data = []
    for row in device_list:
        # WGS-84 转 GCJ-02 (高德)
        gcj_lng, gcj_lat = CoordinateConverter.wgs84_to_gcj02(float(row.longi), float(row.lati))
        point = (float(gcj_lng), float(gcj_lat))
        # 调用你的函数计算点到所有道路线段的最短距离
        distances = point_to_road_distance(point, segments)
        best = min(distances, key=lambda x: x["distance_m"])
        device_data.append({
            "device_id": row.device_id,
            "device_time": row.device_time,
            "altitude": row.altitude,
            "longi": row.longi,
            "gcj_lng": gcj_lng,
            "ins_fuelcon": row.ins_fuelcon,
            "lati": row.lati,
            "gcj_lat": gcj_lat,
            "weather": row.weather,
            "gps_speed": row.gps_speed,
            "group_flag": row.group_flag,
            "road_flag": row.road_flag,
            "heading": row.heading,
            "eng_torque": row.eng_torque,
            "brk_pedal_press_level": row.brk_pedal_press_level,
            "positionoffset": row.positionoffset,
            "slopeoffset": row.slopeoffset,
            "slope": row.slope,
            "curva_r": row.curva_r,
            "flag": row.flag,
            "min_distance_to_road": best["distance_m"],
            "on_road": best["on_road"],
            "closest_point": best["closest_point"],
        })

    return jsonify({
        "code": 200,
        "message": "成功",
        "data": device_data,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 根据车vehicle_id获取不同设备的轨迹路线的基本信息
@app.route('/api/get_road_turn', methods=['POST'])
def get_road_turn():
    params = request.get_json()
    print("收到的参数params：", params)
    road_id = params.get("road_id")
    filters = {k: v for k, v in {
        "id": params.get("road_id"),
    }.items() if v}
    road_data = road_db_manager.road_data_query(RoadDataModel, filters)
    logi_lati = []
    for row in road_data:
        # bir_lon_lat 是单条道路的全部坐标点，用 ; 分割
        point_strings = row.bir_lon_lat.split(";")
        for p in point_strings:
            lon_str, lat_str = p.split(",")
            logi_lati.append((float(lon_str), float(lat_str)))
    marked_points = mark_turning_points(logi_lati, threshold=5)
    for point in marked_points:
        print(
            f"转弯发生在点 {point['start_point']} 到 {point['end_point']}，航向角差异 = {point['delta_heading']:.2f}°，转弯方向：{point['turn_direction']}")
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": marked_points,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 分析好的数据
@app.route('/api/get_analysis_data', methods=['POST'])
def get_analysis_data():
    params = request.get_json()
    print("收到的参数params：", params)
    road_id = params.get("road_id")
    device_id = params.get("device_ids")
    filters = {"road_id": road_id, "device_id": device_id}
    print("filters", filters)
    analysis_list = analysis_data_db_manager.get_Analysis_data(AnalysisDataModel, filters)
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": analysis_list,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 根据分析好的数据
@app.route('/api/get_road_segment', methods=['get'])
def get_road_segment():
    segment_list = [{
        "road_id": 3,
        "origin": "104.1317003,37.2503645",
        "destination": "104.1495522,37.2648835",
        "tags": [{
            "id": 1,
            "name": "上坡坡长",
            "value": 1648,
        },
            {
                "id": 8,
                "name": "平均坡度",
                "value": 1.4,
            },
            {
                "id": 8,
                "name": "最大坡度",
                "value": 1.9,
            },
            {
                "id": 8,
                "name": "最小坡度",
                "value": 1.0,
            }
        ]
    }, {
        "road_id": 3,
        "origin": "104.03487570,37.41104330",
        "destination": "104.10141700,37.26912350",
        "tags": [{
            "id": 1,
            "name": "上坡坡长",
            "value": 1648,
        },
            {
                "id": 8,
                "name": "平均坡度",
                "value": 1.4,
            },
            {
                "id": 8,
                "name": "最大坡度",
                "value": 1.9,
            },
            {
                "id": 8,
                "name": "最小坡度",
                "value": 1.0,
            }
        ]
    }, {
        "road_id": 3,
        "origin": "104.131351,37.2500932",
        "destination": "104.1318065,37.2504595",
        "tags": [{
            "id": 2,
            "name": "下坡坡长",
            "value": 648,
        },
            {
                "id": 8,
                "name": "平均坡度",
                "value": -1.2,
            },
            {
                "id": 8,
                "name": "最大坡度",
                "value": -1.5,
            }
            ,
            {
                "id": 8,
                "name": "最小坡度",
                "value": -1.0,
            }
        ]
    }
    ]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": segment_list,
        "timestamp": datetime.datetime.now().isoformat()
    })


# Post 接口 - 根据分析好的数据
@app.route('/api/road_segment', methods=['POST'])
def road_segment():
    params = request.get_json()
    print("收到的参数params：", params)
    road_id = params.get("road_id")
    list = road_seg_info_manager.road_segment_query({"bir_id": road_id})
    segment_list = []

    for item in list:
        curent_seg = item.to_dict()
        print("type", type(curent_seg))
        print(curent_seg)
        road_info = road_db_manager.road_data_query(RoadDataModel, filters={"id": road_id})
        segments = bir_to_segments(road_info[0].bir_lon_lat)
        lon1, lat1 = map(float, item.birs_origin.split(","))
        lon2, lat2 = map(float, item.birs_destination.split(","))
        # 转为高德
        gcj_lng_ori, gcj_lat_ori = CoordinateConverter.wgs84_to_gcj02(float(lon1), float(lat1))
        point_ori = (float(gcj_lng_ori), float(gcj_lat_ori))
        origin_distances = point_to_road_distance(point_ori, segments)
        best_ori = min(origin_distances, key=lambda x: x["distance_m"])
        # 转为高德
        gcj_lng_dest, gcj_lat_dest = CoordinateConverter.wgs84_to_gcj02(float(lon2), float(lat2))
        point_dest = (float(gcj_lng_dest), float(gcj_lat_dest))
        # 调用你的函数计算点到所有道路线段的最短距离
        destination_distances = point_to_road_distance(point_dest, segments)
        best_dest = min(destination_distances, key=lambda x: x["distance_m"])
        filters = {"id": item.birs_tag_id}

        tag_list= road_seg_tag_manager.road_segment_tag_value_query(
            RoadSegmentTagValueModel,  # ORM 模型类
            filters=filters
        )
        print("tag_list",tag_list)
        tag = tag_list[0]
        curent_seg["ta_arr"] = tag.to_dict()
        # 使用 tag 的 id 作为过滤条件来查询 por_list
        por_list = road_seg_tag_manager.road_segment_tag_value_query(
            RoadSegmentTagValueModel,
            filters={"seg_tag_parent": tag.id}
        )
        tag_proper_list = [item.to_dict() for item in por_list]
        curent_seg["ta_arr"]["tag_proper"] = tag_proper_list
        curent_seg["best_ori"] = best_ori
        curent_seg["best_dest"] = best_dest
        segment_list.append(curent_seg)
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": segment_list,
        "timestamp": datetime.datetime.now().isoformat()
    })

# Post 接口 - 获取设备在当前道路的转弯信息
@app.route('/api/get_device_curve', methods=['POST'])
def get_device_curve():
    params = request.get_json()
    parsed = {
        "device_id": params.get("device_ids"),
        "road_id": params.get("road_id"),
    }
    # 自动过滤掉 None
    filters = {k: v for k, v in parsed.items() if v is not None}
    list = analysis_curve_data_manager.list_segments(filters)
    result = [ i.to_dict() for i in list]
    return jsonify({
        "code": 200,
        "message": "成功",
        "data": result,
        "timestamp": datetime.datetime.now().isoformat()
    })
# Post 接口 - 根据分析好的数据
@app.route('/api/road_segment_detail', methods=['POST'])
def road_segment_detail():
    params = request.get_json()
    print("收到的参数params：", params)
    road_id = params.get("road_id")
    device_id = params.get("device_ids")
    device_date = params.get("device_date")
    filters = {"road_id": road_id, "device_id": device_id, "device_date": device_date}
    print("filters", filters)
    list = pcc_data_copy_manager.device_data_query(PCCDataCopyModel, filters=filters)
    data_list = [obj.to_dict() for obj in list]
    df = pd.DataFrame(data_list)
    segment_list = []
    road_list = road_db_manager.road_data_query(RoadDataModel, filters={"id": road_id})
    if not df.empty and len(road_list) > 0:
        group_list = df.groupby("group_flag")
        for group, item in group_list:
            item_list = []
            for data in item.to_dict(orient='records'):
                orgin_lng, orgin_lat = data['longi'], data['lati']
                gcj_orgin_lng, gcj_orgin_lat = CoordinateConverter.wgs84_to_gcj02(float(orgin_lng), float(orgin_lat))
                point_orgin = (float(gcj_orgin_lng), float(gcj_orgin_lat))
                segments = bir_to_segments(road_list[0].bir_lon_lat)
                # 调用你的函数计算点到所有道路线段的最短距离
                distances_orgin = point_to_road_distance(point_orgin, segments)
                best_orgin = min(distances_orgin, key=lambda x: x["distance_m"])
                if best_orgin["on_road"]:
                    item_list.append(data)
            # df_item = item_list
            if len(item_list) > 0:
                curent_seg = {}
                curent_seg["best_dest"] = {}
                curent_seg["best_ori"] = {}
                curent_seg["best_dest"]["closest_point"] = [120.219483, 27.295639]
                curent_seg["best_dest"]["distance_m"] = 39265.62615092634
                curent_seg["best_dest"]["on_road"] = False
                curent_seg["best_dest"]["segment_index"] = 32
                curent_seg["best_ori"]["closest_point"] = [120.219483, 27.295639]
                curent_seg["best_ori"]["distance_m"] = 39265.62615092634
                curent_seg["best_ori"]["on_road"] = False
                curent_seg["best_ori"]["segment_index"] = 32
                birs_origin = f"{item_list[0]['longi']},{item_list[0]['lati']}"
                birs_destination = f"{item_list[-1]['longi']},{item_list[-1]['lati']}"
                curent_seg["birs_origin"] = birs_origin
                curent_seg["id"] = random.getrandbits(32)
                curent_seg["birs_update_time"] = "2025-12-12T11:40:15"
                curent_seg["birs_updator"] = "admin"
                curent_seg["birs_create_time"] = "admin"
                curent_seg["birs_creator"] = "admin"
                curent_seg["birs_tag_id"] = random.getrandbits(32)
                curent_seg["birs_destination"] = birs_destination
                items = replace_nan_with_none(item_list)
                curent_seg["birs_points"] = items
                slopes_values = [slope['slope'] for slope in item_list]
                avg_slope = np.mean(slopes_values)

                tag_proper = []
                tag_value = calculate_slope_length(item_list[0]["lati"], item_list[0]["longi"], 0,
                                                   item_list[-1]["lati"],
                                                   item_list[-1]["longi"], 0, avg_slope)
                max_slope = np.max(slopes_values)
                min_slope = np.min(slopes_values)
                tag_proper.append({"seg_tag_name": "最大坡度", "seg_tag_value": max_slope, "seg_tag_type": "1","seg_tag_parent":curent_seg["birs_tag_id"]})
                tag_proper.append({"seg_tag_name": "最小坡度", "seg_tag_value": min_slope, "seg_tag_type": "1","seg_tag_parent":curent_seg["birs_tag_id"]})
                tag_proper.append({"seg_tag_name": "平均坡度", "seg_tag_value": avg_slope, "seg_tag_type": "1","seg_tag_parent":curent_seg["birs_tag_id"]})
                curent_seg["ta_arr"] = {}
                curent_seg["ta_arr"]["seg_tag_value"] = tag_value
                curent_seg["ta_arr"]["seg_tag_type"] = 0
                curent_seg["ta_arr"]["seg_tag_name"] = item_list[0]["road_flag"]
                curent_seg["ta_arr"]["tag_proper"] = tag_proper
                segment_list.append(curent_seg)

    segment_list_serializable = [convert_int64_to_int(segment) for segment in segment_list]

    return jsonify({
        "code": 200,
        "message": "成功",
        "data": segment_list_serializable,
        "timestamp": datetime.datetime.now().isoformat()
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
