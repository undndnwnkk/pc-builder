from anthropic import Anthropic
from dotenv import load_dotenv
import json

from pc_builder.validator import Catalog, load_catalog, MODELS
from pc_builder.tools import search_parts
from pc_builder.models import Component, CPU, GPU, Motherboard, RAM, Case, PSU

catalog: Catalog = load_catalog()

TOOLS = [
    {
        "name": "search_parts",
        "description": "Searches for components in a specific category with a given maximum price. Call this when a client want some component search. An empty list indicates that no results were found.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "enum": list(MODELS)},
                "max_price": {"type": ["integer", "null"], "description": "Max price in USD, null means no constraints"}
            },
            "required": ["category", "max_price"],
            "additionalProperties": False
        }
    }
]

load_dotenv()

client = Anthropic()

def run_agent(text: str) -> str:
    messages = [{"role": "user", "content": text}]
    for _ in range(10):
        res = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=4000,
            tools=TOOLS,
            messages=messages
        )
        messages.append({"role": "assistant", "content": res.content})

        if res.stop_reason != "tool_use":
            return " ".join(block.text for block in res.content if block.type == "text")

        results = []
        for block in res.content:
            if block.type == "tool_use":
                print(block.name, block.input)
                try:
                    output = search_parts(catalog, **block.input)
                    data = [p.model_dump(mode="json") for p in output]
                    content = json.dumps(data, ensure_ascii=False)
                    is_error = False
                except ValueError as e:
                    is_error = True
                    content = str(e)
                
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": content,
                    "is_error": is_error
                })
        messages.append({"role": "user", "content": results})
    raise RuntimeError("agent hasn't done this for 10 loops")

if __name__ == "__main__":
    print(run_agent("Собери мне игровой ПК за 1500 долларов. Распиши прям каждую деталь по одной штуке, типо видеокарту, процессор, бп и все остальное прям полностью"))