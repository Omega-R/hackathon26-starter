import chainlit as cl
import json
from app.agent.graph import app_graph
from app.agent.state import AgentState
from langgraph.graph import MessagesState
from langchain_core.messages import HumanMessage, AIMessage

from app.utils.logger import LOGGER

@cl.on_chat_start
async def start():
    """
    Initializes the chat session and the LangGraph state.
    """
    state: AgentState = {"messages": []}
    cl.user_session.set("state", state)

    await cl.Message(content="Здравствуйте! Я ваш медицинский ассистент. Расскажите, пожалуйста, что вас беспокоит?").send()

@cl.on_message
async def main(message: cl.Message):
    """
    Handles incoming user messages and runs the LangGraph agent.
    """
    state: AgentState = cl.user_session.get("state")
    
    # добавляем сообщение юзера в state
    state["messages"].append(HumanMessage(content=message.content))
    
    config = {"configurable": {"thread_id": cl.user_session.get("id")}}
    
    # запускаем граф пока *он не дойдет до END* (clinic-assistant-1) или *нам нужно вызывать interrupt чтобы получить ответ юзера* (clinic-assistant-2)
    # в этом стартере просто запускаем граф до END
    result = await app_graph.ainvoke(state, config=config)
    
    # получили результат (агент дополнил наши сообщения)
    state["messages"] = result["messages"]
    cl.user_session.set("state", state)
    
    # берем последнее сообщение
    last_message = result["messages"][-1]
    
    if isinstance(last_message, AIMessage):
        # проверим, предлагает ли агент докторов или слоты
        # ищем в сообщениях tool-ответы
        actions = await handle_actions(state)
        msg = cl.Message(content=last_message.content)
        if actions:
            msg.actions = actions
        await msg.send()
    else:
        # если не AIMessage, просто отправляем
        await cl.Message(content=str(last_message.content)).send()

async def handle_actions(state: AgentState) -> list[cl.Action]:
    """
    Analyzes the state and provides cl.Action buttons if necessary.
    """
    messages = state["messages"]
    
    # LOGGER.info(f"Called handle_actions with last_message {state["messages"][-1]}...")

    # ищем в сообщениях ToolMessage
    for i in range(len(messages) - 1, -1, -1):
        msg = messages[i]
        if msg.type == "tool":
            try:
                tool_output = json.loads(msg.content)
                
                # если был поиск доктора через tool
                if "doctors" in tool_output and tool_output["doctors"]:
                    actions = []
                    for doc in tool_output["doctors"]:
                        actions.append(cl.Action(
                            name="select_doctor",
                            payload={"id": doc["id"]},
                            label=f"{doc['name']} ({doc['specialty']})"
                        ))
                    return actions
                
                # если был поиск слотов через tool
                if "slots" in tool_output and tool_output["slots"]:
                    actions = []
                    for slot in tool_output["slots"]:
                        actions.append(cl.Action(
                            name="select_time",
                            payload={"time": slot},
                            label=slot
                        ))
                    return actions
                
                # если был вызов бронирования, не добавляем actions
                if "booking_id" in tool_output:
                    actions = []
                    return actions
                
            except Exception as e:
                print(f"Error parsing tool output: {e}")
                continue
    return []

# юзер выбрал доктора
@cl.action_callback("select_doctor")
async def on_select_doctor(action: cl.Action):
    """
    Handles the selection of a doctor.
    """
    state: AgentState = cl.user_session.get("state")
    doctor_id = action.payload.get("id")
    
    # можно найти доктора в мок-данных или в сообщениях от tool
    # для простоты отправим id доктора агенту, и он сам найдет нужного доктора
    
    await cl.Message(content=f"Вы выбрали врача с ID: {doctor_id}. Подбираю доступное время...").send()
    
    # наш выбор по кнопке превращается в HumanMessage и добавляется в переписку
    state["messages"].append(HumanMessage(content=f"Я выбираю этого врача: {doctor_id}"))
    cl.user_session.set("state", state)
    
    # запускаем граф до END, смотрим что ответит LLM
    config = {"configurable": {"thread_id": cl.user_session.get("id")}}
    result = await app_graph.ainvoke(state, config=config)
    state["messages"] = result["messages"]
    cl.user_session.set("state", state)
    
    last_message = result["messages"][-1]
    actions = await handle_actions(state)
    msg = cl.Message(content=last_message.content)
    if actions:
        msg.actions = actions
    await msg.send()

# юзер выбрал слот
@cl.action_callback("select_time")
async def on_select_time(action: cl.Action):
    """
    Handles the selection of a time slot.
    """
    state: AgentState = cl.user_session.get("state")
    selected_time = action.payload.get("time")
    
    await cl.Message(content=f"Вы выбрали время: {selected_time}. Бронирую...").send()
    
    state["messages"].append(HumanMessage(content=f"Я выбираю это время: {selected_time}"))
    cl.user_session.set("state", state)
    
    config = {"configurable": {"thread_id": cl.user_session.get("id")}}
    result = await app_graph.ainvoke(state, config=config)
    state["messages"] = result["messages"]
    cl.user_session.set("state", state)
    
    last_message = result["messages"][-1]
    actions = await handle_actions(state)
    msg = cl.Message(content=last_message.content)
    if actions:
        msg.actions = actions
    await msg.send()
