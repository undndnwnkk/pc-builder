from anthropic import Anthropic
from dotenv import load_dotenv
import json

from pc_builder.validator import Catalog, load_catalog, MODELS
from pc_builder.tools import search_parts

catalog: Catalog = load_catalog()

TOOLS = [
    {
        "name": "search_parts",
        "description": "Searches for components in a specific category with a given maximum price. Call this when a client has specified a maximum price for their component search. An empty list indicates that no results were found.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "enum": list(MODELS)},
                "max_price": {"type": "integer", "description": "Max price in USD"}
            },
            "required": ["category", "max_price"],
            "additionalProperties": False
        }
    }
]

load_dotenv()

client = Anthropic()

messages = [{"role": "user", "content": "Какие есть видеокарты до 1500 долларов?"}]

res = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=4000,
    tools=TOOLS,
    messages=messages
)
print(res.stop_reason)
messages.append({"role": "assistant", "content": res.content})

results = []
for block in res.content:
    if block.type == "tool_use":
        print(block.name, block.input)
        output = search_parts(catalog, **block.input)
        data = [p.model_dump(mode="json") for p in output]
        content = json.dumps(data, ensure_ascii=False)
        results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": content
        })
messages.append({"role": "user", "content": results})
if res.stop_reason == "tool_use":
    res = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=4000,
        tools=TOOLS,
        messages=messages
    )

for block in res.content:
    if block.type == "text":
        print(block.text)