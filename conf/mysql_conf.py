import configparser
from sqlalchemy import create_engine

class MysqlConfigManager:
    def __init__(self, config_file='config.ini'):
        self.config_file = config_file
        self.config = None

    def load_config(self):
        """Load configuration from the config file."""
        self.config = configparser.ConfigParser()
        self.config.read(self.config_file)
        return self.config

    def get_db_url(self):
        """Get the database connection URL from the config."""
        try:
            db_url = self.config['database']['db_url']
            return db_url
        except KeyError:
            print("Database URL not found in config file.")
            return None

def get_url(config_file='config.ini'):

    config_manager =   MysqlConfigManager(config_file)
    config_manager.load_config()
    # Get the db_url from the config
    db_url = config_manager.get_db_url()

    # Initialize CurveAnalysisResultManager with the db_url

    return db_url