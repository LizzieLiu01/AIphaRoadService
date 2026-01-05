import math

import math


class CoordinateConverter:
    """
    改进版的坐标系转换工具类
    """

    PI = math.pi
    A = 6378245.0
    EE = 0.00669342162296594323

    @classmethod
    def wgs84_to_gcj02(cls, lng, lat):
        """
        WGS-84 转 GCJ-02 (高德坐标系) - 精确版本
        """
        if cls._out_of_china(lng, lat):
            return lng, lat

        dlat = cls._transform_lat(lng - 105.0, lat - 35.0)
        dlng = cls._transform_lng(lng - 105.0, lat - 35.0)

        radlat = lat / 180.0 * cls.PI
        magic = math.sin(radlat)
        magic = 1 - cls.EE * magic * magic
        sqrtmagic = math.sqrt(magic)

        dlat = (dlat * 180.0) / ((cls.A * (1 - cls.EE)) / (magic * sqrtmagic) * cls.PI)
        dlng = (dlng * 180.0) / (cls.A / sqrtmagic * math.cos(radlat) * cls.PI)

        mglat = lat + dlat
        mglng = lng + dlng

        return round(mglng, 10), round(mglat, 10)  # 保留10位小数

    @classmethod
    def gcj02_to_wgs84(cls, lng, lat):
        """
        GCJ-02 转 WGS-84 - 迭代精确版本
        """
        # 使用迭代方法提高精度
        threshold = 1e-10  # 阈值
        max_iterations = 10  # 最大迭代次数

        # 初始估计
        wgs_lng, wgs_lat = lng, lat

        for i in range(max_iterations):
            gcj_lng, gcj_lat = cls.wgs84_to_gcj02(wgs_lng, wgs_lat)
            delta_lng = gcj_lng - lng
            delta_lat = gcj_lat - lat

            # 调整估计值
            wgs_lng -= delta_lng
            wgs_lat -= delta_lat

            # 检查是否达到精度要求
            if abs(delta_lng) < threshold and abs(delta_lat) < threshold:
                break

        return round(wgs_lng, 10), round(wgs_lat, 10)

    @classmethod
    def gcj02_to_wgs84_exact(cls, lng, lat):
        """
        GCJ-02 转 WGS-84 - 精确计算方法
        """
        if cls._out_of_china(lng, lat):
            return lng, lat

        # 第一次转换
        dlat = cls._transform_lat(lng - 105.0, lat - 35.0)
        dlng = cls._transform_lng(lng - 105.0, lat - 35.0)

        radlat = lat / 180.0 * cls.PI
        magic = math.sin(radlat)
        magic = 1 - cls.EE * magic * magic
        sqrtmagic = math.sqrt(magic)

        dlat = (dlat * 180.0) / ((cls.A * (1 - cls.EE)) / (magic * sqrtmagic) * cls.PI)
        dlng = (dlng * 180.0) / (cls.A / sqrtmagic * math.cos(radlat) * cls.PI)

        # 精确计算反向转换
        wgs_lng = lng * 2 - (lng + dlng)
        wgs_lat = lat * 2 - (lat + dlat)

        return round(wgs_lng, 10), round(wgs_lat, 10)

    @classmethod
    def _transform_lat(cls, lng, lat):
        ret = -100.0 + 2.0 * lng + 3.0 * lat + 0.2 * lat * lat + 0.1 * lng * lat + 0.2 * math.sqrt(abs(lng))
        ret += (20.0 * math.sin(6.0 * lng * cls.PI) + 20.0 * math.sin(2.0 * lng * cls.PI)) * 2.0 / 3.0
        ret += (20.0 * math.sin(lat * cls.PI) + 40.0 * math.sin(lat / 3.0 * cls.PI)) * 2.0 / 3.0
        ret += (160.0 * math.sin(lat / 12.0 * cls.PI) + 320 * math.sin(lat * cls.PI / 30.0)) * 2.0 / 3.0
        return ret

    @classmethod
    def _transform_lng(cls, lng, lat):
        ret = 300.0 + lng + 2.0 * lat + 0.1 * lng * lng + 0.1 * lng * lat + 0.1 * math.sqrt(abs(lng))
        ret += (20.0 * math.sin(6.0 * lng * cls.PI) + 20.0 * math.sin(2.0 * lng * cls.PI)) * 2.0 / 3.0
        ret += (20.0 * math.sin(lng * cls.PI) + 40.0 * math.sin(lng / 3.0 * cls.PI)) * 2.0 / 3.0
        ret += (150.0 * math.sin(lng / 12.0 * cls.PI) + 300.0 * math.sin(lng / 30.0 * cls.PI)) * 2.0 / 3.0
        return ret

    @classmethod
    def _out_of_china(cls, lng, lat):
        if lng < 72.004 or lng > 137.8347:
            return True
        if lat < 0.8293 or lat > 55.8271:
            return True
        return False
    @classmethod
    def batch_convert_wgs84_to_gcj02(cls, coordinates):
        """
        批量转换 WGS-84 到 GCJ-02
        :param coordinates: [(lng1, lat1), (lng2, lat2), ...]
        :return: [(gcj_lng1, gcj_lat1), (gcj_lng2, gcj_lat2), ...]
        """
        return [cls.wgs84_to_gcj02(lng, lat) for lng, lat in coordinates]

    @classmethod
    def batch_convert_gcj02_to_wgs84(cls, coordinates):
        """
        批量转换 GCJ-02 到 WGS-84
        :param coordinates: [(lng1, lat1), (lng2, lat2), ...]
        :return: [(wgs_lng1, wgs_lat1), (wgs_lng2, wgs_lat2), ...]
        """
        return [cls.gcj02_to_wgs84(lng, lat) for lng, lat in coordinates]


# 示例使用
if __name__ == "__main__":
    gd_lng, gd_lat=120.335267,29.50825
    gd_lng_vet,gd_lat_vet = CoordinateConverter.gcj02_to_wgs84(gd_lng, gd_lat)
    print(f"gd_lng_vet:{gd_lng_vet},gd_lat_vet:{gd_lat_vet}")
    # 单个点转换
    wgs_lng, wgs_lat = 120.365958,29.097788 # 北京天安门 WGS-84坐标
    gd_lng_vet1, gd_lat_vet1 = CoordinateConverter.gcj02_to_wgs84(wgs_lng, wgs_lat)
    print(f"gd_lng_vet1:{gd_lng_vet1},gd_lat_vet1:{gd_lat_vet1}")
    # WGS-84 转 GCJ-02 (高德)
    gcj_lng, gcj_lat = CoordinateConverter.wgs84_to_gcj02(wgs_lng, wgs_lat)
    print(f"WGS-84: ({wgs_lng}, {wgs_lat}) -> GCJ-02: ({gcj_lng}, {gcj_lat})")
    
    # GCJ-02 转 WGS-84
    wgs_lng_back, wgs_lat_back = CoordinateConverter.gcj02_to_wgs84(gcj_lng, gcj_lat)
    print(f"GCJ-02: ({gcj_lng}, {gcj_lat}) -> WGS-84: ({wgs_lng_back}, {wgs_lat_back})")

    # 批量转换
    wgs_points = [
        (116.397428, 39.90923),
        (121.4737, 31.2304),
        (113.2644, 23.1291)
    ]

    gcj_points = CoordinateConverter.batch_convert_wgs84_to_gcj02(wgs_points)
    print("批量转换结果:")
    for i, (wgs, gcj) in enumerate(zip(wgs_points, gcj_points)):
        print(f"点{i + 1}: WGS-84{wgs} -> GCJ-02{gcj}")