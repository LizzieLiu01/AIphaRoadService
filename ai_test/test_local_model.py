from transformers import AutoModelForCausalLM, AutoTokenizer

model_path = "D:/huggingface/cache/models--EleutherAI--gpt-neo-2.7B/snapshots/e24fa291132763e59f4a5422741b424fb5d59056"

# 加载本地模型
model = AutoModelForCausalLM.from_pretrained(model_path)
tokenizer = AutoTokenizer.from_pretrained(model_path)

print("Model loaded successfully!")
# 使用加载的模型和分词器进行文本生成
input_text = "Once upon a time"
inputs = tokenizer(input_text, return_tensors="pt", padding=True, truncation=True)

# 显式设置 pad_token_id 和 attention_mask
inputs["attention_mask"] = inputs.get("attention_mask", None)  # 如果没有则为 None
inputs["pad_token_id"] = tokenizer.eos_token_id  # 设置填充token为eos_token_id
# 生成文本
outputs = model.generate(inputs['input_ids'], max_length=50, num_return_sequences=1)

# 解码生成的文本
generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)

print("Generated Text:", generated_text)
