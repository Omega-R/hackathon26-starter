from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from app.agent.state import AgentState
from app.agent.tools import search_doctor_by_symptoms, get_doctor_availability, book_appointment
from app.agent.prompts import SYSTEM_PROMPT
from app.services.llm import get_llm
from langchain_core.messages import SystemMessage

# определяем набор tools
tools = [search_doctor_by_symptoms, get_doctor_availability, book_appointment]
tool_node = ToolNode(tools)

# привязываем tools к LLM
# вообще инстансов LLM может быть несколько - под разные задачи, с разной температурой и тд
llm = get_llm().bind_tools(tools)

# наш агент в этом стартере - назовем его просто agent, это нода в графе
def agent(state: AgentState):
    """
    The main agent node that decides the next action.
    """
    messages = state["messages"]
    
    # Add system prompt if it's the first message
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    
    response = llm.invoke(messages)
    return {"messages": [response]}

def create_graph():
    """
    Constructs the LangGraph workflow.
    """
    workflow = StateGraph(AgentState)

    # добавим все ноды в граф
    workflow.add_node("agent", agent)
    workflow.add_node("tools", tool_node)

    # входная точка
    workflow.add_edge(START, "agent")

    # добавляем conditional edges - tools_condition: переход к ToolNode если в последнем сообщении был вызов tool. Иначе переход к END
    workflow.add_conditional_edges(
        "agent",
        tools_condition,
    )

    # добавляем переход от tools обратно к agent
    workflow.add_edge("tools", "agent")

    return workflow.compile()

# создаем граф
app_graph = create_graph()