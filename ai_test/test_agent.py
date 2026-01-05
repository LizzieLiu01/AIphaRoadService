import asyncio
import json

import uvicorn
from agno.agent import Agent
from agno.db.mysql import MySQLDb
from agno.os import AgentOS
from agno.models.huggingface import HuggingFace
from agno.models.deepseek import DeepSeek
import requests
import os
from local_tools import  local_tools
import aiohttp
import asyncio
# os.environ["HTTP_PROXY"] = "http://127.0.0.1:7897"
# os.environ["HTTPS_PROXY"] = "http://127.0.0.1:7897"
# os.environ["ALL_PROXY"] = "http://127.0.0.1:7897"
#
# print(requests.get("https://huggingface.co").status_code)
# aiohttp_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False))
# Set API keys
os.environ["AGNO_API_KEY"] = "my-test-key"
os.environ["HF_TOKEN"] = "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"
os.environ["GROQ_API_KEY"] = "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"
db = MySQLDb(
    db_url="mysql+pymysql://root:123456@localhost:3306/ai_database"
)

# agent_db = Agent(
#     id="agent_db",
#     name="Basic Agent",
#     model= HuggingFace(id="openai/gpt-oss-20b"),
#     instructions="你是一个专业的专业IOT数据分析师",
#     db=db,
# )

# Define Agent
agno_agent = Agent(
    name="Agno Agent",
    model="groq:llama-3.1-8b-instant",
    # add_history_to_context=True,
    # reasoning=True,
    instructions="你是一个专业的数据分析师",
    markdown=True,
    tools=local_tools
)

#agno_agent.print_response("查询alarms这个接口？", markdown=True)
# agno_agent.print_response(
#     "请直接展示 predict_service 返回的原始 JSON 数据，不要总结。",
#     markdown=True
# )

# agno_agent.print_response(
#      "直接调用 predict_service 工具并输出完整 JSON，不要总结，不要解释，不要省略字段，必须原样输出。",
#      markdown=False
# )
agno_agent.print_response(
    "直接返回 /api/alarms 的原始 JSON 数据,有多少条数据，不要总结，不要过滤",
    markdown=True
)



# # Create AgentOS
# agent_os = AgentOS(agents=[agno_agent])
# app = agent_os.get_app()
#
# # Run AgentOS
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=1111)
