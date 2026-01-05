from agno.agent import Agent
from agno.tools.sql import SQLTools
import os

from agno.db.mysql import MySQLDb

db_url = "mysql+pymysql://root:123456@localhost:3306/ai_database"

os.environ["AGNO_API_KEY"] = "my-test-key"
os.environ["HF_TOKEN"] = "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"
os.environ["GROQ_API_KEY"] = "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"
db = MySQLDb(db_url=db_url)
agent = Agent(
    tools=[SQLTools(db_url=db_url)],
    name="Agno Agent",
    model="groq:llama-3.1-8b-instant",
    # db=db
)
# 尝试不同的查询方式
agent.print_response("执行SQL: SELECT COUNT(*) as total_count FROM ads_veh_alarm_list", markdown=True)
# agent.print_response("查一下ads_veh_alarm_list表有多少条数据，按照mysql的语法查询 ", markdown=True)
