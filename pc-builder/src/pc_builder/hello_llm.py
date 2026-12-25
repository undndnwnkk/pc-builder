from anthropic import Anthropic
from dotenv import load_dotenv
import ollama
import time
from pydantic import ValidationError

from pc_builder.dto import BuildRequest

load_dotenv()

CLAUDE_MODEL = "claude-haiku-5-5"
OLLAMA_MODEL = "qwen2.5:7b"
TEST_PROMPT = ""
TEST_SYSTEM_PROMPT = "You process requests for PC builds. Your task is solely to extract data; do not offer advice or make selections. If anything in a user's request is unclear, note it in the missing_info field—do not invent any details. Keep your responses concise and to the point."

client = Anthropic()
#req1 = client.messages.create(
#    model = CLAUDE_MODEL,
#    max_tokens = 1000,
#    system = TEST_SYSTEM_PROMPT,
#    messages=[{"role": "user", "content": TEST_PROMPT}]
#)

class LLMError(Exception):
    """Error if we have not end_turn llm stop reason"""

def parse_request(text: str) -> BuildRequest:
    start_claude = time.perf_counter()
    try:
        req = client.messages.parse(
            model=CLAUDE_MODEL,
            max_tokens=1000,
            system=TEST_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": text}],
            output_format=BuildRequest
        )
        if req.stop_reason != "end_turn":
            raise LLMError(req.stop_reason)
    except ValidationError as e:
        raise ValueError("validation error: ", e)


    print("Claude time:", time.perf_counter() - start_claude, "s")
    return req.parsed_output

#for block in req1.content:
#    if block.type == "text":
#        print(block.text)

#ollama_start = time.perf_counter()
#req2 = ollama.chat(
#    model = OLLAMA_MODEL,
#    messages = [
#        {"role": "system", "content": TEST_SYSTEM_PROMPT},
#        {"role": "user", "content": TEST_PROMPT}
#    ]
#)

#print(req2["message"]["content"])
#print("Ollama time:", time.perf_counter() - ollama_start, "s")