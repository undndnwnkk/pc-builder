from anthropic import Anthropic
from dotenv import load_dotenv
from typing import Annotated, TypedDict
import operator
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
import os
import psycopg
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
import sys


from pc_builder.agent import TOOLS, AGENT_SYSTEM_PROMPT, run_tool, repo
from pc_builder.tools import calculate_total

load_dotenv()

client = Anthropic()
conn = psycopg.connect(os.environ["VECTOR_URL"], autocommit=True, row_factory=dict_row)
saver = PostgresSaver(conn)
saver.setup()

class State(TypedDict):
    messages: Annotated[list[dict], operator.add]
    answer: str

def call_model(state: State) -> dict:
    res = client.messages.create(
        model = "claude-haiku-5-5",
        max_tokens=4000,
        tools=TOOLS,
        system=AGENT_SYSTEM_PROMPT,
        messages=state["messages"]
    )

    return {"messages": [{"role": "assistant", "content": [block.to_dict() for block in res.content]}]}

def call_tool(state: State) -> dict:
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            if block["name"] == "place_order" and state["answer"] == "failed":
                answer = "The total could not be calculated, so the customer was not asked to confirm and the order was not placed. Check that all ids come from search results before you try again."
                is_error = True
            elif block["name"] == "place_order" and state["answer"] != "yes":
                answer = "The customer was asked to confirm this order and answered no. Nothing is broken, the order was not placed. Ask what they would like to change."
                is_error = False
            else:
                print(block["name"], block["input"])
                try:
                    answer = run_tool(block["name"], block["input"], block["id"])
                    is_error = False
                except ValueError as e:
                    print("tool error:", e, "| cause:", e.__cause__)
                    answer = str(e)
                    is_error = True
            results.append({
                "type": "tool_result",
                "tool_use_id": block["id"],
                "content": answer,
                "is_error": is_error
            })
    return {"messages": [{"role": "user", "content": results}]}

def next_step(state: State) -> str:
    names = [block["name"] for block in state["messages"][-1]["content"] if block["type"] == "tool_use"]
    if "place_order" in names:
        return "confirm"
    if names:
        return "tool"
    return "end"

def ask_human(state: State) -> dict:
    ids = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use" and block["name"] == "place_order":
            ids.extend(block["input"]["ids"])

    try:
        price = calculate_total(repo, ids)["total_price"]
    except ValueError as e:
        print("tool error:", e, "| cause:", e.__cause__)
        return {"answer": "failed"}

    answer = interrupt(f"Are you sure to proceed with ${price}? (yes/no)")
    return {"answer": answer}

builder = StateGraph(State)
builder.add_node("call_model", call_model)
builder.add_node("call_tool", call_tool)
builder.add_node("ask_human", ask_human)
builder.add_edge(START, "call_model")
builder.add_conditional_edges(
    "call_model",
    next_step,
    {
        "tool": "call_tool",
        "confirm": "ask_human",
        "end": END
    }
)
builder.add_edge("call_tool", "call_model")
builder.add_edge("ask_human", "call_tool")

graph = builder.compile(checkpointer=saver)

def run_graph(text: str, thread_id: str) -> str:
    config = {"recursion_limit": 20, "configurable": {"thread_id": thread_id}}
    while (state := graph.get_state(config)).next:
        graph.invoke(Command(resume="no") if state.interrupts else None, config)
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    while "__interrupt__" in result:
        print(result["__interrupt__"][0].value)
        result = graph.invoke(Command(resume=input("> ")), config)
    last = result["messages"][-1]
    results = []
    for block in last["content"]:
        if block["type"] == "text":
            results.append(block["text"])

    return " ".join(results)

if __name__ == "__main__":
    print(run_graph(sys.argv[1], sys.argv[2]))
