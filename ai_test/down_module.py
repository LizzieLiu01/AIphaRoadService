from transformers import AutoModelForCausalLM, AutoTokenizer

model_path = "D:/huggingface/cache/models--EleutherAI--gpt-neo-2.7B/snapshots/e24fa291132763e59f4a5422741b424fb5d59056"

# 加载本地模型
model = AutoModelForCausalLM.from_pretrained("qwen3:8b", cache_dir="D:/huggingface/cache")
tokenizer = AutoTokenizer.from_pretrained("qwen3:8b", cache_dir="D:/huggingface/cache")
print("成功")
