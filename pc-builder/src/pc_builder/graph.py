from anthropic import Anthropic
from dotenv import load_dotenv
from typing import Annotated, TypedDict
import operator
from langgraph.graph import END, START, StateGraph
import os
import psycopg
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
import sys


from pc_builder.agent import TOOLS, AGENT_SYSTEM_PROMPT, run_tool

load_dotenv()

client = Anthropic()
conn = psycopg.connect(os.environ["VECTOR_URL"], autocommit=True, row_factory=dict_row)
saver = PostgresSaver(conn)
saver.setup()

class State(TypedDict):
    messages: Annotated[list[dict], operator.add]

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
            print(block["name"], block["input"])
            try:
                answer = run_tool(block["name"], block["input"])
                is_error = False
            except ValueError as e:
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
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            return "tool"

    return "end"

builder = StateGraph(State)
builder.add_node("call_model", call_model)
builder.add_node("call_tool", call_tool)
builder.add_edge(START, "call_model")
builder.add_conditional_edges(
    "call_model",
    next_step,
    {
        "tool": "call_tool",
        "end": END
    }
)
builder.add_edge("call_tool", "call_model")

graph = builder.compile(checkpointer=saver)

def run_graph(text: str, thread_id: str) -> str:
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, {"recursion_limit": 20, "configurable": {"thread_id": thread_id}})
    last = result["messages"][-1]
    results = []
    for block in last["content"]:
        if block["type"] == "text":
            results.append(block["text"])

    return " ".join(results)
if __name__ == "__main__":
    print(run_graph(sys.argv[1], "lev"))

    