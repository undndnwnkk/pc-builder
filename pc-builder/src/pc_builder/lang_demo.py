import operator
from typing import Annotated, TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

class State(TypedDict):
    messages: Annotated[list[str], operator.add]
    answer: str                                          # новый ящик, для ответа человека

def cook(state: State) -> dict:
    print("готовлю")
    return {"messages": ["испёк пиццу"]}

def ask(state: State) -> dict:
    answer = interrupt("Оформляем доставку? (да/нет)")   # здесь граф замирает
    return {"answer": answer}                            # а отсюда продолжит

def deliver(state: State) -> dict:
    return {"messages": ["доставил"]}

def where_next(state: State) -> str:
    return "go" if state["answer"] == "да" else "cancel"

def cancel_order(state: State) -> dict:
    return {"messages": ["заказ отменен"]}

builder = StateGraph(State)
builder.add_node("cook", cook)
builder.add_node("ask", ask)
builder.add_node("deliver", deliver)
builder.add_node("cancel_order", cancel_order)
builder.add_edge(START, "cook")
builder.add_edge("cook", "ask")
builder.add_conditional_edges("ask", where_next, {"go": "deliver", "cancel": "cancel_order"})
builder.add_edge("deliver", END)
builder.add_edge("cancel_order", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}

result = graph.invoke({"messages": ["заказ: пепперони"]}, config)
print(result["__interrupt__"][0].value)                  # вопрос

answer = input("> ")
result = graph.invoke(Command(resume=answer), config)    # продолжаем тот же разговор
print(result["messages"])