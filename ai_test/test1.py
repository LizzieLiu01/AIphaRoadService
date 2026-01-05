from agno.agent import Agent
from agno.models.ollama import Ollama

# 配置本地模型服务的 URL（假设你在本地运行模型）
ollama_local_url = "http://localhost:5000"  # 本地服务地址

# 创建 Agent 实例，配置本地 Ollama 模型
agent = Agent(
    model=Ollama(id="qwen3:8b"),
    markdown=True
)

# 打印响应
agent.print_response("你是谁？")
