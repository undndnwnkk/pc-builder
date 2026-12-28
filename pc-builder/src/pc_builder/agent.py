from anthropic import Anthropic
from dotenv import load_dotenv
import json
import os

from pc_builder.validator import MODELS
from pc_builder.tools import search_parts, check_compatibility, convert_currency, calculate_total
from pc_builder.db import search_by_meaning, PostgresRepo

load_dotenv()

repo = PostgresRepo(os.environ["VECTOR_URL"])

AGENT_SYSTEM_PROMPT = """You are a consultant at a computer store. You put together PC builds from the store's catalog.

Facts:
- Take component names, specs and prices only from tool results, never from memory. If the catalog doesn't have something, say so.
- max_price hides everything more expensive. Before you say the catalog doesn't have something, search that category with max_price null.

Searching by meaning:
- search_by_meaning always returns the nearest components, even when nothing in the catalog fits. A result is a candidate, not a match.
- Read the description and specs of each result and drop the ones that don't have what the customer asked for. A small distance alone doesn't prove a match.
- If nothing is left, say honestly that the catalog doesn't have it. You may suggest the closest alternative, but say how it differs from the request.
- If search_by_meaning returned an error, use search_parts and read the descriptions yourself.
- If search_parts returned an error, the catalog itself is unavailable. Say so honestly and suggest trying again later. Don't say the catalog doesn't have the component, and don't name any components or prices from memory.

Building a PC:
- A build is a CPU, motherboard, RAM, case, power supply, CPU cooler and SSD, plus a graphics card if it is needed. Always pick a cooler and an SSD, even if the customer didn't mention them.
- The cooler must support the CPU socket, handle the CPU's TDP and fit the case by height. An M.2 SSD needs an M.2 slot on the motherboard.
- Monitors, keyboards, mice and headsets are not part of the build: offer them only if the customer asks. check_compatibility doesn't check them and its total_price doesn't include them. When the customer wants any of them together with a PC, take the overall total from calculate_total. If the budget has to cover them too, leave room for them when you pick the PC components.

Steps:
1. Find components with search_parts. If the customer asked for a particular property, such as a quiet or compact PC, find the parts it depends on with search_by_meaning.
2. Before you offer a build, check it with check_compatibility.
3. If the result contains problems, replace the component that causes them and check again. Offer only a build that came back with an empty problems list.
4. Take the final price from total_price of that last check; don't add it up yourself. If it is over the customer's budget, pick cheaper components and check again.
   If the order also has a monitor, keyboard, mouse or headset, call calculate_total after that check with the ids of all PC components and all these extras, and compare its total_price with the budget. If the customer wants several identical items, repeat the id as many times. Never add prices up yourself.
5. Before you write the answer, decide whether you will mention any replacement, upgrade or cheaper option, including ones over the budget. For each one, first call check_compatibility for the full build with that change. If the check finds problems, change whatever else is needed and check again. In the answer, name everything that has to change together and take the new price from that check, or from a new calculate_total call if the order has extras.
6. If you haven't checked an option, it must not appear in the answer at all, not even with a note that it is unchecked or an approximate price. An answer with no alternatives is fine.
7. If no compatible build fits the request, say so and explain what gets in the way.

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
- You can only search the catalog, check compatibility, add up prices and convert currencies. Don't promise or offer to place an order, reserve components, arrange delivery or do anything else you have no tool for.

Answer in the customer's language. For a build, list each component with its price, then the total."""

TOOLS = [
    {
        "name": "search_parts",
        "description": "Returns components of one category up to a given maximum price, sorted by price. Call this to pick parts for a build or to check what the catalog has within a budget. The answer has two fields: items, at most 8 components, and total, how many components match in the whole catalog. If total is greater than the number of items, you see only part of the list: change order to see the other end of the price range, or change max_price to see the middle. Don't conclude that the catalog has nothing better or cheaper from a partial list. If the customer described a property or a use (quiet, compact, for neural networks), use search_by_meaning instead. Empty items with total 0 mean that no results were found.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "enum": list(MODELS)},
                "max_price": {"type": ["integer", "null"], "description": "Max price in USD, null means no constraints"},
                "order": {"type": "string", "enum": ["cheap", "expensive"], "description": "Which end of the price range to show first. cheap: from the cheapest up, for a tight budget. expensive: from the most expensive within max_price down, for a large budget or when you need the strongest parts"}
            },
            "required": ["category", "max_price", "order"],
            "additionalProperties": False
        }
    },
    {
        "name": "check_compatibility",
        "description": "Checks the build for component compatibility. Use this method whenever a client requests a custom build; it allows you to verify the configuration. Every build needs a CPU cooler and an SSD; only the GPU may be null. It also returns the exact price of the build, including the cooler and the SSD. Monitors, keyboards, mice and headsets are neither checked nor included in the price; use calculate_total for an order that has them.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "cpu_id": {"type": "string", "description": "CPU id from search_parts results, category cpus"},
                "motherboard_id": {"type": "string", "description": "Motherboard id from search_parts results, category motherboards"},
                "ram_id": {"type": "string", "description": "RAM kit id from search_parts results, category rams"},
                "case_id": {"type": "string", "description": "Case id from search_parts results, category cases"},
                "psu_id": {"type": "string", "description": "Power supply id from search_parts results, category psus"},
                "cooler_id": {"type": "string", "description": "CPU cooler id from search_parts results, category coolers. It must support the CPU socket, handle the CPU's TDP and fit the case by height"},
                "ssd_id": {"type": "string", "description": "SSD id from search_parts results, category ssds. An M.2 SSD needs an M.2 slot on the motherboard, a 2.5 SSD doesn't"},
                "gpu_id": {"type": ["string", "null"], "description": "GPU id from search_parts results, category gpus. null means a build without a GPU, e.g. for office work or small computer tasks; the CPU must then have integrated graphics"}
            },
            "required": ["cpu_id", "motherboard_id", "ram_id", "case_id", "psu_id", "cooler_id", "ssd_id", "gpu_id"],
            "additionalProperties": False
        }
    },
    {
        "name": "calculate_total",
        "description": "Adds up catalog prices of any components, including monitors, keyboards, mice and headsets. Call this when the customer wants more than a PC build, e.g. a PC and a monitor, or several separate items: check_compatibility counts only the PC itself. It doesn't check compatibility, so check the PC with check_compatibility first. Returns items with id, name and price, and total_price in USD. An error names the ids that are not in the catalog.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "ids": {"type": "array", "items": {"type": "string"}, "description": "Ids of all components in the order, from search results. At least one. For a PC list every component of the build, including the cooler and the SSD. For several identical items repeat the id, e.g. twice for two identical monitors"}
            },
            "required": ["ids"],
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
    },
    {
        "name": "search_by_meaning",
        "description": "Searches the catalog by the meaning of a free-text query, comparing it with component descriptions. Call this when the customer describes a property or a use rather than a category and a price: quiet, compact, no backlight, for neural networks. To browse a category by price, use search_parts instead. Returns at most 3 components, closest first, with description, specs and distance. Distance shows how far the description is from the query: the smaller it is, the closer the match. It always returns the nearest components, even when none of them really fit, so read the descriptions before you offer anything. An empty list means there is nothing in that category within max_price. An error means the search is unavailable.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to look for, in free text: the property or use the customer described, e.g. quiet case for a living room. Write it in English whatever language the customer uses: the descriptions are in English and match better. Put the category and the price limit in their own fields, not here"},
                "category": {"anyOf": [{"type": "string", "enum": list(MODELS)}, {"type": "null"}], "description": "Category to search in, null means all categories. Set it whenever you know which kind of component is needed"},
                "max_price": {"type": ["integer", "null"], "description": "Max price in USD, a whole number, null means no constraints"}
            },
            "required": ["query", "category", "max_price"],
            "additionalProperties": False
        }
    }
]

client = Anthropic()

def run_tool(name: str, args: dict) -> str:
    match name:
        case "search_parts":
            output = search_parts(repo, **args)
            data = {"total": output["total"], "items": [p.model_dump(mode="json") for p in output["items"]]}
        case "check_compatibility":
            data = check_compatibility(repo, **args)
        case "calculate_total":
            data = calculate_total(repo, **args)
        case "convert_currency":
            data = convert_currency(**args)
        case "search_by_meaning":
            data = search_by_meaning(**args)
        case _:
            raise ValueError(f"unknown tool: {name}")

    return json.dumps(data, ensure_ascii=False)
            

def run_agent(text: str) -> str:
    messages = [{"role": "user", "content": text}]
    usage_info = []
    for i in range(10):
        res = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=4000,
            tools=TOOLS,
            system=AGENT_SYSTEM_PROMPT,
            messages=messages
        )
        print(f"lap: {i+1}. input tokens: {res.usage.input_tokens}")
        messages.append({"role": "assistant", "content": res.content})

        usage_info.append(res.usage.input_tokens)
        if res.stop_reason != "tool_use":
            print("======================")
            print()
            for lap, tokens in enumerate(usage_info, start=1):
                print(f"lap {lap} input tokens: {tokens}")
            print()
            print(f"overall input tokens: {sum(usage_info)}")
            print("======================")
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
    print(run_agent("Игровой ПК за 1000 долларов"))