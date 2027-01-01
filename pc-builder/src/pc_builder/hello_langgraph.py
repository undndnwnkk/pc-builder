import operator
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph

# ========== TASK 1

class State(TypedDict):                                  # коробка
    messages: Annotated[list[str], operator.add]         # новое дописывать в конец

def cook(state: State) -> dict:                          # узел 1
    return {"messages": ["испёк пиццу"]}

def pack(state: State) -> dict:                          # узел 2
    return {"messages": ["упаковал"]}

def deliver(state: State) -> dict:
    return {"messages": ["доставил"]}

def deliver_or_self(state: State) -> str:
    order = state["messages"][0]
    if "самовывоз" in order:
        return "finish"
    return "need_delivery"

builder = StateGraph(State)
builder.add_node("cook", cook)
builder.add_node("pack", pack)
builder.add_node("deliver", deliver)
builder.add_edge(START, "cook")                          # стрелки
builder.add_edge("cook", "pack")
builder.add_conditional_edges(
    "pack",
    deliver_or_self,
    {
        "finish": END,
        "need_delivery": "deliver"
    }
)
builder.add_edge("deliver", END)
graph = builder.compile()

result = graph.invoke({"messages": ["заказ: пепперони, самовывоз"]})
result2 = graph.invoke({"messages": ["заказ: римская, доставка"]})
print(result["messages"])
print(result2["messages"])
# ['заказ: пепперони', 'испёк пиццу', 'упаковал']