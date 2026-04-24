from typing import Annotated, TypedDict, List, Optional
from langchain_core.messages import BaseMessage
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages

class AgentState(MessagesState):
    some_additional_info: Optional[str] # пример доп поля
