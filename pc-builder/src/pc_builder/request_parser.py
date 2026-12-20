from anthropic import Anthropic
from dotenv import load_dotenv
import time
from pydantic import ValidationError

from pc_builder.dto import BuildRequest

load_dotenv()

CLAUDE_MODEL = "claude-haiku-5-5"
INPUT_PRICE_PER_MTOK = 0.10
OUTPUT_PRICE_PER_MTOK = 0.50
SYSTEM_PROMPT = "You process requests for PC builds. Your task is solely to extract data; do not offer advice or make selections. If anything in a user's request is unclear, note it in the missing_info field—do not invent any details"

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
            system=SYSTEM_PROMPT,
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
