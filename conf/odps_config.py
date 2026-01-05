import sys
import os
import configparser
from odps import ODPS

sys.path.append(os.path.join(os.path.dirname(__file__), 'conf'))

class ConfigManager:
    """
    配置管理类，负责加载和存储全局配置。
    """
    def __init__(self, config_file='config.ini'):
        self.config_file = config_file
        self.config = None
        self.access_id = None
        self.access_key = None
        self.project_name = None
        self.endpoint = None
        self.odps_client = None

    def load_config(self):
        """
        加载配置文件并保存为全局变量。
        如果配置文件不存在，则自动创建。
        """
        if not os.path.exists(self.config_file):
            self.generate_config()
            print("配置文件已生成，请填充配置后再次运行程序。")
            return False

        self.config = configparser.ConfigParser()
        self.config.read(self.config_file)

        print("Loaded config:", self.config.sections())  # Check loaded sections
        print("Loaded config data:", self.config.items('odps'))  # Debug loaded values

        try:
            self.access_id = self.config['odps']['access_id']
            self.access_key = self.config['odps']['access_key']
            self.project_name = self.config['odps']['project_name']
            self.endpoint = self.config['odps']['endpoint']
            return True
        except KeyError:
            print("配置文件缺少必要的配置信息，请检查并完善配置文件。")
            return False

    def generate_config(self):
        """
        自动生成配置文件，包含默认配置模板
        """
        print("配置文件不存在，正在创建...")
        config = configparser.ConfigParser()
        config['odps'] = {
            'access_id': '',
            'access_key': '',
            'project_name': '',
            'endpoint': 'http://service.cn-beijing.maxcompute.aliyun.com/api'
        }

        with open(self.config_file, 'w') as f:
            config.write(f)
        print(f"配置文件 {self.config_file} 已创建，请填入正确的配置信息。")

    def initialize_odps(self):
        """
        初始化 ODPS 客户端，返回客户端实例。
        """
        if self.load_config():
            print("Config Loaded:", self.access_id, self.access_key, self.project_name)
            self.odps_client = ODPS(self.access_id, self.access_key, self.project_name, self.endpoint)
            return self.odps_client
        else:
            return None

# 全局配置管理实例
config_manager = ConfigManager()

# 初始化 ODPS 客户端
odps = config_manager.initialize_odps()
def query_data_basic(device_id, start_date, end_date):
    """
    Check if a basic query works without window functions or complex clauses
    """
    sql = f"""
    SELECT device_id, device_time, longi, lati, heading
    FROM ods_veh_st_collect_data_protocol_21_p_1d
    WHERE device_id = {device_id} 
    AND ds >= '{start_date}' 
    AND ds <= '{end_date}'
    """

    try:
        result = odps.execute_sql(sql).open_reader()
        print("Result:", result)  # Check raw result
        return result
    except Exception as e:
        print(f"查询失败: {e}")
        return []
# 示例查询

data = query_data_basic("41753320390","20251106","20251107")

if data:
    for row in data:
        print(row)
else:
    print("没有找到相关数据")
if odps:
    print("ODPS 客户端初始化成功！")
else:
    print("ODPS 客户端初始化失败。")
