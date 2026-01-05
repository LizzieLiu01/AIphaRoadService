from agno.agent import Agent
from agno.models.deepseek import DeepSeek

from agno.agent import Agent
import os

# 设置 Groq API Key（完全免费）
# 注册地址：https://console.groq.com/
os.environ["GROQ_API_KEY"] = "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"

# 使用 Groq 模型
agent = Agent(
    model="groq:llama-3.1-8b-instant",
    instructions="请用中文回答用户的问题。"
)

# 运行agent
response = agent.run("如何看待中国的股市", stream=True)
print("回复:")
for resp in response:
    print(resp.content, end="", flush=True)