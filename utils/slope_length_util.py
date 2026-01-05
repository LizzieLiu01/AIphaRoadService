import math


# Haversine公式计算地球表面两点之间的距离
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # 地球半径，单位为千米
    # 转换为弧度
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # 计算经纬度差值
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    # Haversine公式
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    # 距离
    distance = R * c  # 单位：千米
    return distance


# Haversine公式计算地球表面两点之间的距离
def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371  # 地球半径，单位为千米
    # 转换为弧度
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # 计算经纬度差值
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    # Haversine公式
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    # 距离
    distance = R * c  # 单位：千米
    return distance * 1000


# 计算坡长
def calculate_slope_length(lat1, lon1,  alt1  , lat2, lon2, alt2, slope):
    # 计算两点之间的平面距离
    d = haversine(lat1, lon1, lat2, lon2)  # 平面距离，单位：千米
    print(f"平面距离: {d} km")  # 打印平面距离进行调试
    # 取坡度的绝对值
    slope = abs(slope)

    # 计算坡度角
    theta = math.atan(slope)
    print(f"坡度角: {theta} 弧度")  # 打印坡度角进行调试
    # 计算坡长
    slope_length = d / math.cos(theta)  # 单位：千米
    print(f"计算的坡长: {slope_length} km")  # 打印坡长进行调试
    # 转换为米
    slope_length_meters = slope_length * 1000  # 单位：米
    return slope_length_meters


# 示例输入数据
lat1, lon1, alt1 = 37.2527127, 104.1343485, 1569.8
lat2, lon2, alt2 = 37.2525688, 104.1341722, 1570.0
slope = 0.2  # 坡度

slope_length = calculate_slope_length(lat1, lon1, alt1, lat2, lon2, alt2, slope)
print(f"坡长为: {slope_length:.2f} 米")


# --------------计算坡度-------------------------


def calculate_slope_percentage(lat1, lon1, alt1, lat2, lon2, alt2):
    horizontal_distance = haversine(lat1, lon1, lat2, lon2) * 1000  # m
    vertical_distance = alt2 - alt1
    if horizontal_distance == 0:
        return 0
    return round(vertical_distance / horizontal_distance * 100, 4)


if __name__ == '__main__':

    lat1, lon1 = (27.46384,120.3299537)
    lat2, lon2 = (27.4656757,120.3353057)
    print(
        calculate_slope_length( lat1, lon1,0,lat2, lon2,0,1.88))
    print( haversine_m(lat1, lon1, lat2, lon2))

# 示例：两个点的经纬度和海拔
#     lat1, lon1, alt1 = 37.2500763, 104.1313395, 1573.6
#     lat2, lon2, alt2 = 37.250247, 104.1315622, 1573.3

# 计算坡度百分比
#     slope = calculate_slope_percentage(lat1, lon1, alt1, lat2, lon2, alt2)
#     print(f"坡度百分比: {slope}%")


#
#
# # 示例数据
# lat1, lon1, alt1 = 37.250715, 104.13191, 1564.7
# lat2, lon2, alt2 = 37.2505613, 104.1317165, 1564.7
# slope = -0.2  # 下坡的坡度，负数
#
# # 计算坡长
# length = calculate_slope_length(lat1, lon1, alt1, lat2, lon2, alt2, slope)
# print(f"坡长：{length:.2f} 千米")
