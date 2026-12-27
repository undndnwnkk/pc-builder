from anthropic import Anthropic
from dotenv import load_dotenv
import os
import time
import ollama
from pydantic import ValidationError

from pc_builder.dto import BuildRequest
from pc_builder.ollama_prompt import OLLAMA_SYSTEM_PROMPT

load_dotenv()

CLAUDE_MODEL = "claude-haiku-5-5"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
# Qwen3 crashes in ROCm Flash Attention on the local AMD iGPU. Use -1 for automatic offload.
OLLAMA_NUM_GPU = int(os.getenv("OLLAMA_NUM_GPU", "0"))
INPUT_PRICE_PER_MTOK = 0.10
OUTPUT_PRICE_PER_MTOK = 0.50
PARSER_SYSTEM_PROMPT = "You process requests for PC builds. Your task is solely to extract data; do not offer advice or make selections. If anything in a user's request is unclear, note it in the missing_info field—do not invent any details"

client = Anthropic()


class LLMError(Exception):
    """LLM did not finish its answer normally"""


class ParseError(LLMError):
    """LLM returned data that does not match BuildRequest"""


def request_cost(input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens * INPUT_PRICE_PER_MTOK + output_tokens * OUTPUT_PRICE_PER_MTOK
    ) / 1_000_000


def parse_request(text: str) -> BuildRequest:
    start_claude = time.perf_counter()
    try:
        req = client.messages.parse(
            model=CLAUDE_MODEL,
            max_tokens=4000,
            system=PARSER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": text}],
            output_format=BuildRequest
        )
    except ValidationError as e:
        raise ParseError(f"model returned invalid BuildRequest: {e}") from e

    if req.stop_reason != "end_turn":
        raise LLMError(f"unexpected stop_reason: {req.stop_reason}")

    usage = req.usage
    print("Claude time:", time.perf_counter() - start_claude, "s")
    print(
        f"Tokens: {usage.input_tokens} in, {usage.output_tokens} out, "
        f"cost: ${request_cost(usage.input_tokens, usage.output_tokens):.6f}"
    )
    return req.parsed_output


def parse_request_local(text: str) -> BuildRequest:
    start_ollama = time.perf_counter()
    try:
        req = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": OLLAMA_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            format=BuildRequest.model_json_schema(),
            think=False,
            options={"temperature": 0, "num_gpu": OLLAMA_NUM_GPU, "repeat_penalty": 1.0},
        )
        result = BuildRequest.model_validate_json(req.message.content)
    except ValidationError as e:
        raise ParseError(f"local model returned invalid BuildRequest: {e}") from e

    print("ollama time:", time.perf_counter() - start_ollama)
    return result
