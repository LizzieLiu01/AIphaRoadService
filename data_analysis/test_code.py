import sys
import os
import pandas as pd
from conf.database_conf import MySQLQuery
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

config_file_path = os.path.join(project_dir, 'conf', 'config.ini')



def get_device_id():
    with MySQLQuery(config_file_path) as db:
        # 查询表的记录数
        records_count = db.execute_query("SELECT count(1) FROM dim_st_vehicle_p_1d")
        for count in records_count:
            print(f"Total records: {count['count(1)']}")


if __name__ == '__main__':
    get_device_id()