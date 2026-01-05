import os

# 设置缓存路径
cache_dir = 'D:/huggingface/cache'
os.environ['HF_HOME'] = cache_dir
from transformers import AutoTokenizer, AutoModelForCausalLM

# 在导入模型之前设置环境变量
#os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'


# 检查模型是否存在
model_name = "EleutherAI/gpt-neo-2.7B"

print("环境变量设置:")
print(f"HF_ENDPOINT: {os.getenv('HF_ENDPOINT')}")
print(f"HF_HOME: {os.getenv('HF_HOME')}")

try:
    tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir)
    model = AutoModelForCausalLM.from_pretrained(model_name, cache_dir=cache_dir)
    print("✅ 模型已成功加载到本地")

    # 查看模型文件大小
    model_size = sum(p.numel() for p in model.parameters())
    print(f"模型参数数量: {model_size:,}")
    print(f"模型大小: {model_size * 4 / (1024 ** 3):.2f} GB (float32)")

except Exception as e:
    print(f"❌ 模型加载失败: {e}")