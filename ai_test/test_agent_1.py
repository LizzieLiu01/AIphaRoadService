
import asyncio
import uvicorn
from agno.agent import Agent
from agno.db.mysql import MySQLDb
from agno.os import AgentOS
from agno.models.huggingface import HuggingFace
from agno.models.deepseek import DeepSeek
import requests
import os
import json
from  agno.tools  import  tool
from agno.tools.mcp import MCPTools
import aiohttp
import asyncio
# os.environ["HTTP_PROXY"] = "http://127.0.0.1:7897"
# os.environ["HTTPS_PROXY"] = "http://127.0.0.1:7897" a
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
#
# mcp_tools = MCPTools(
#     url="http://localhost:5000/predict",  # 假设你有 MCP 规范服务
#     transport="streamable-http"
# )
#
# from agno.tools import Toolkit
# ========== 定义本地服务工具 ==========
@tool(name="local_service_tool", description="调用本地 /predict 接口")
def local_service_tool(x: float) -> dict:
    """调用本地 localhost:5000/predict 服务"""
    response = requests.post("http://localhost:5000/predict", json={"x": x})
    if response.status_code == 200:
        return response.json()
    else:
        return {"error": response.text}

agno_agent = Agent(
    name="Agno Agent",
    model="groq:llama-3.1-8b-instant",
    instructions="你是一个专业的数据分析师。",
    markdown=True,
    tools=[local_service_tool]  # 自动注册
)