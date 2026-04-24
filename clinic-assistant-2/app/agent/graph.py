from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from app.agent.state import BookingState
from app.agent.nodes import analyze_symptoms, book_appointment, select_doctor_node, select_slot_node

builder = StateGraph(BookingState)
builder.add_node("analyze", analyze_symptoms)
builder.add_node("pick_doctor", select_doctor_node)
builder.add_node("pick_slot", select_slot_node)
builder.add_node("book", book_appointment)

builder.add_edge(START, "analyze")
builder.add_edge("analyze", "pick_doctor")
builder.add_edge("pick_doctor", "pick_slot")
builder.add_edge("pick_slot", "book")
builder.add_edge("book", END)

checkpointer = MemorySaver()
app_graph = builder.compile(checkpointer=checkpointer)