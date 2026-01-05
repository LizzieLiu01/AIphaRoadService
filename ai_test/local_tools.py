# file: local_tools_loader.py
import json
import requests
from agno.tools import tool

def load_tools_from_config(config_file: str):
    """从 JSON 文件加载本地 HTTP 服务并注册为 Agno 工具"""
    tools = []
    with open(config_file, "r", encoding="utf-8") as f:
        services = json.load(f)

    for svc in services:
        name = svc["name"]
        description = svc.get("description", "")
        url = svc["url"]
        method = svc.get("method", "POST").upper()
        input_params = svc.get("input", [])

        # ⚠️ 注意：这里必须将参数捕获到闭包变量中
        # 否则多个循环函数会共享最后一轮的 name/description/url 等值
        def make_func(name, description, url, method, input_params):
            @tool(name=name, description=description)
            def dynamic_tool(**kwargs):
                """动态生成的 HTTP 调用工具"""
                payload = {k: kwargs[k] for k in input_params if k in kwargs}
                try:
                    if method == "POST":
                        r = requests.post(url, json=payload, timeout=10)
                    else:
                        r = requests.get(url, params=payload, timeout=10)
                    r.raise_for_status()
                    return r.json()
                except Exception as e:
                    return {"error": str(e)}
            return dynamic_tool

        # ✅ 每次循环生成独立的 tool 对象
        tools.append(make_func(name, description, url, method, input_params))

    return tools

# 主动加载配置文件
local_tools = load_tools_from_config("local_mcp.json")
