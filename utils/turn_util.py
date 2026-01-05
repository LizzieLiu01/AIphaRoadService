import math

# 计算两点之间的航向角
def calculate_heading(lon1, lat1,  lon2,lat2):
    delta_lon = lon2 - lon1
    delta_lat = lat2 - lat1
    heading = math.atan2(delta_lon, delta_lat)  # 经度差与纬度差的反正切值
    heading = math.degrees(heading)  # 转换为度数
    return (heading + 360) % 360  # 确保航向角在0到360度之间

# 判断是否发生转弯并标记
def mark_turning_points(points, threshold=5):
    marked_points = []

    # 遍历每一对相邻的点，计算航向角差异
    for i in range(1, len(points)):
        lon1,lat1 = points[i - 1]
        lon2,lat2 = points[i]

        # 计算相邻两点之间的航向角
        heading1 = calculate_heading(lat1, lon1, lat2, lon2)

        # 计算航向角差异，确保差异在0到180度之间
        if i > 1:
            prev_lon,  prev_lat= points[i - 2]
            prev_heading = calculate_heading(prev_lat, prev_lon, lat1, lon1)
            delta_heading = heading1 - prev_heading
            if delta_heading > 180:
                delta_heading -= 360  # 确保差异在-180到180度之间
            elif delta_heading < -180:
                delta_heading += 360

            # 判断转弯的方向
            if delta_heading > 0:
                turn_direction = "顺时针"
            else:
                turn_direction = "逆时针"

            # 如果角度变化超过阈值，则认为是转弯
            is_turning = abs(delta_heading) > threshold

            # 如果是转弯，记录该转弯点并输出从哪个点到哪个点发生转弯
            if is_turning:
                marked_points.append({
                    "start_point": (prev_lon, prev_lat),  # 起点
                    "end_point": (lon2, lat2),            # 终点
                    "delta_heading": delta_heading,
                    "turn_direction": turn_direction
                })

    return marked_points
#
# # 输入经纬度数据（注意经纬度顺序是 (latitude, longitude))
points = [
     (113.95248520, 34.41119680),
     (113.92788470, 34.38833470)
    ]
# # 标记转弯点
marked_points = mark_turning_points(points, threshold=5)
#
# # 输出标记结果：从哪个点到哪个点发生转弯及方向
for point in marked_points:

    print(f"转弯发生在点 {point['start_point']} 到 {point['end_point']}，航向角差异 = {point['delta_heading']:.2f}°，转弯方向：{point['turn_direction']}")
