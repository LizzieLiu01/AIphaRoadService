from agno.models.base import Model
from transformers import AutoModelForCausalLM, AutoTokenizer
from agno.models.message import Message
from agno.models.response import ModelResponse
import os
from typing import Dict, Any


class LocalHuggingFaceModel(Model):
    def __init__(self, model_path: str, tokenizer_path: str = None, id: str = "local-hf-model", *args, **kwargs):
        """
        自定义一个HuggingFace本地模型类，支持加载本地文件并进行推理
        """
        # 提供 id 参数
        kwargs["id"] = id
        super().__init__(*args, **kwargs)

        # 加载本地模型和tokenizer
        self.model = AutoModelForCausalLM.from_pretrained(model_path)
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_path or model_path)

        # 确保有 padding token 设置
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        print(f"Model loaded successfully from local path: {model_path}")

    def _generate_response(self, input_text: str):
        """
        生成响应，使用tokenizer和model生成输出
        """
        inputs = self.tokenizer(input_text, return_tensors="pt", padding=True, truncation=True)

        # 生成输出文本
        outputs = self.model.generate(inputs['input_ids'], max_length=50, num_return_sequences=1)

        # 解码并返回结果
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return generated_text

    # Implementing the abstract methods from Model

    def invoke(self, messages, assistant_message, *args, **kwargs) -> ModelResponse:
        """
        使用本地模型进行推理并返回响应
        """
        # 假设 messages 是 Message 类的列表
        input_text = " ".join([msg.content for msg in messages])
        response_text = self._generate_response(input_text)

        model_response = ModelResponse()
        model_response.content = response_text
        return model_response

    async def ainvoke(self, messages, assistant_message, *args, **kwargs) -> ModelResponse:
        """
        异步调用本地模型，支持异步推理
        """
        # 使用异步处理 (示例未真正实现异步推理)
        return self.invoke(messages, assistant_message, *args, **kwargs)

    def invoke_stream(self, messages, assistant_message, *args, **kwargs):
        """
        流式调用本地模型（如果需要）
        """
        # 示例中未实现流式推理，可以根据需求修改
        return iter([self.invoke(messages, assistant_message, *args, **kwargs)])

    async def ainvoke_stream(self, messages, assistant_message, *args, **kwargs):
        """
        异步流式调用本地模型（如果需要）
        """
        # 示例中未实现异步流式推理
        return iter([self.invoke(messages, assistant_message, *args, **kwargs)])

    # 解析 HuggingFace API 响应的实现
    def _parse_provider_response(self, response: Dict[str, Any]) -> ModelResponse:
        """
        将 HuggingFace API 的响应解析为 ModelResponse 对象
        """
        model_response = ModelResponse()
        model_response.content = response.get("choices", [{}])[0].get("text", "")

        # 如果有更多的响应数据，可以根据需求进一步解析
        return model_response

    def _parse_provider_response_delta(self, response_delta: Dict[str, Any]) -> ModelResponse:
        """
        流式响应解析（如果支持）
        """
        model_response = ModelResponse()
        model_response.content = response_delta.get("choices", [{}])[0].get("text", "")
        return model_response


# 用于在 Agno 中使用该本地模型的示例
model_path = "D:/huggingface/cache/models--EleutherAI--gpt-neo-2.7B/snapshots/e24fa291132763e59f4a5422741b424fb5d59056"
local_model = LocalHuggingFaceModel(model_path=model_path, name="Local HuggingFace Model")

# 创建 Agno Agent
from agno.agent import Agent
from agno.os import AgentOS

# Define AgentOS with custom local model
agno_agent = Agent(
    name=local_model.id,  # 使用 local_model.id 确保名称一致
    model=local_model,  # 使用本地加载的模型
    instructions="你是一个专业的数据分析师",
)

# 创建 AgentOS 并运行
agent_os = AgentOS(agents=[agno_agent])

# 调试：打印注册的所有 agent，确保 agno_agent 被正确注册
print("Registered Agents:", agent_os.agents)

app = agent_os.get_app()

# 运行 AgentOS
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=2222)
