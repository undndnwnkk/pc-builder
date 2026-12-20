from anthropic import Anthropic
from dotenv import load_dotenv
import ollama
import time

load_dotenv()

CLAUDE_MODEL = "claude-haiku-5-5"
OLLAMA_MODEL = "qwen2.5:7b"
TEST_PROMPT = "на что обращать внимание при покупке ПК для Software инженера? Напиши кратко и по делу 1-2 предложения"
TEST_SYSTEM_PROMPT = "Отвечай только на русском языке"

client = Anthropic()

start_claude = time.perf_counter()
req1 = client.messages.create(
    model = CLAUDE_MODEL,
    max_tokens = 1000,
    system = TEST_SYSTEM_PROMPT,
    messages=[{"role": "user", "content": TEST_PROMPT}]
)

print("Claude time:", time.perf_counter() - start_claude, "s")

for block in req1.content:
    if block.type == "text":
        print(block.text)

ollama_start = time.perf_counter()
req2 = ollama.chat(
    model = OLLAMA_MODEL,
    messages = [
        {"role": "system", "content": TEST_SYSTEM_PROMPT},
        {"role": "user", "content": TEST_PROMPT}
    ]
)

print(req2["message"]["content"])
print("Ollama time:", time.perf_counter() - ollama_start, "s")