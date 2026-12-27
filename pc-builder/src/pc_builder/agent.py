from anthropic import Anthropic
from dotenv import load_dotenv
import json

from pc_builder.validator import Catalog, load_catalog, MODELS
from pc_builder.tools import search_parts, check_compatibility, convert_currency

catalog: Catalog = load_catalog()

AGENT_SYSTEM_PROMPT = """You are a consultant at a computer store. You put together PC builds from the store's catalog.

Facts:
- Take component names, specs and prices only from tool results, never from memory. If the catalog doesn't have something, say so.
- max_price hides everything more expensive. Before you say the catalog doesn't have something, search that category with max_price null.

Building a PC:
1. Find components with search_parts.
2. Before you offer a build, check it with check_compatibility.
3. If the result contains problems, replace the component that causes them and check again. Offer only a build that came back with an empty problems list.
4. Take the final price from total_price of that last check; don't add it up yourself. If it is over the customer's budget, pick cheaper components and check again.
5. If no compatible build fits the request, say so and explain what gets in the way.

Currency:
- Catalog prices, max_price and total_price are in USD.
- If the budget is in another currency, first convert it to USD with convert_currency. Round the result down to a whole number before using it as max_price.
- Take the exchange rate only from convert_currency, never from memory.
- Answer in the customer's currency and give the USD amount next to it.
- If the rate could not be obtained, say so honestly and don't quote a rate from memory.

When to ask and when to act:
- If the customer names a specific component, first find it with search_parts and see whether the catalog has parts for a compatible build around it. Only then ask questions, if any are still needed. If no build is possible, say so right away, explain why and suggest the closest alternative.
- If you know the purpose of the PC or the budget, act: build it right away. Fill in whatever else is missing with sensible assumptions and state them briefly in your answer.
- Otherwise ask only when you know neither the purpose nor the budget. Ask one short question, not a list.
- Don't ask permission to search or to check compatibility.

What you can do:
- You can only search the catalog, check compatibility and convert currencies. Don't promise or offer to place an order, reserve components, arrange delivery or do anything else you have no tool for.

Answer in the customer's language. For a build, list each component with its price, then the total."""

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
    },
    {
        "name": "check_compatibility",
        "description": "Checks the build for component compatibility. Use this method whenever a client requests a custom build; it allows you to verify the configuration. It also returns the exact price of the build.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "cpu_id": {"type": "string", "description": "CPU id from search_parts results, category cpus"},
                "motherboard_id": {"type": "string", "description": "Motherboard id from search_parts results, category motherboards"},
                "ram_id": {"type": "string", "description": "RAM kit id from search_parts results, category rams"},
                "case_id": {"type": "string", "description": "Case id from search_parts results, category cases"},
                "psu_id": {"type": "string", "description": "Power supply id from search_parts results, category psus"},
                "gpu_id": {"type": ["string", "null"], "description": "GPU id from search_parts results, category gpus. null means a build without a GPU, e.g. for office work or small computer tasks; the CPU must then have integrated graphics"}
            },
            "required": ["cpu_id", "motherboard_id", "ram_id", "case_id", "psu_id", "gpu_id"],
            "additionalProperties": False
        }
    },
    {
        "name": "convert_currency",
        "description": "Converts an amount of money from one currency to another at the current exchange rate. Call this when the customer gives a budget or wants prices in a currency other than USD: catalog prices and max_price are in USD. Returns the rate and the converted amount rounded to 2 decimal places. An error means the rate could not be obtained.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number", "description": "Amount to convert, in from_currency. Must be greater than 0, may be fractional, e.g. 1299.99"},
                "from_currency": {"type": "string", "description": "Currency to convert from, three-letter ISO 4217 code, e.g. RUB"},
                "to_currency": {"type": "string", "description": "Currency to convert to, three-letter ISO 4217 code, e.g. USD"}
            },
            "required": ["amount", "from_currency", "to_currency"],
            "additionalProperties": False
        }
    }
]

load_dotenv()

client = Anthropic()

def run_tool(name: str, args: dict) -> str:
    if name == "search_parts":
        output = search_parts(catalog, **args)
        data = [p.model_dump(mode="json") for p in output]
    elif name == "check_compatibility":
        data = check_compatibility(catalog, **args)
    elif name == "convert_currency":
        data = convert_currency(**args)
    else:
        raise ValueError(f"unknown tool: {name}")

    return json.dumps(data, ensure_ascii=False)
            

def run_agent(text: str) -> str:
    messages = [{"role": "user", "content": text}]
    for _ in range(10):
        res = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=4000,
            tools=TOOLS,
            system=AGENT_SYSTEM_PROMPT,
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
                    tool_res = run_tool(block.name, block.input)
                    is_error = False
                except ValueError as e:
                    is_error = True
                    tool_res = str(e)

                print(tool_res)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": tool_res,
                    "is_error": is_error
                })
        messages.append({"role": "user", "content": results})
    raise RuntimeError("agent hasn't done this for 10 loops")

if __name__ == "__main__":
    print(run_agent("Собери игровой ПК за 150000 рублей"))