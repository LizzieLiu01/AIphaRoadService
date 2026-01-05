# mysql_query.py
import mysql.connector
from mysql.connector import Error
import configparser

class MySQLQuery:
    def __init__(self, config_file='config.ini'):
        # 读取配置文件
        self.config = self.load_config(config_file)
        self.host = self.config['mysql']['host']
        self.database = self.config['mysql']['database']
        self.user = self.config['mysql']['user']
        self.password = self.config['mysql']['password']
        self.connection = None

    def load_config(self, config_file):
        """读取配置文件"""
        config = configparser.ConfigParser()
        config.read(config_file)
        print(f"mysql Config loaded: {config.sections()}")
        print(f"mysql  Database config: {config['mysql']}")  # Check if it's correctly loaded
        return config

    def connect(self):
        """建立数据库连接"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password
            )
            return True
        except Error as e:
            print(f"连接错误: {e}")
            return False

    def execute_query(self, query, params=None):
        """执行查询并返回结果"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())

            # 获取列名
            column_names = [desc[0] for desc in cursor.description]

            # 获取所有数据
            results = cursor.fetchall()

            # 将结果转换为字典列表
            data = []
            for row in results:
                data.append(dict(zip(column_names, row)))

            cursor.close()
            return data

        except Error as e:
            print(f"查询错误: {e}")
            return []

    def close(self):
        """关闭连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

# Example of using MySQLQuery from another file
def main():
    # 使用上下文管理器，自动加载配置文件
    with MySQLQuery('config.ini') as db:
        # 查询表的记录数
        records_count = db.execute_query("SELECT count(1) FROM dim_st_vehicle_p_1d")
        for count in records_count:
            print(f"Total records: {count['count(1)']}")

if __name__ == "__main__":
    main()