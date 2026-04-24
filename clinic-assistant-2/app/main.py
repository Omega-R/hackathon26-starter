import random
import chainlit as cl
from app.utils.logger import LOGGER
from app.agent.graph import app_graph
from langgraph.types import Command

@cl.on_chat_start
async def start():
    cl.user_session.set("thread_id", f"thread_{random.randint(1000, 9999)}")
    await cl.Message(
        content="👋 Здравствуйте! Я помогу вам записаться к врачу. Опишите ваши симптомы."
    ).send()

async def check_and_send_interrupts(config: dict):
    """Checks if the graph is interrupted and sends actions to Chainlit."""
    state = app_graph.get_state(config)
    if state.tasks:
        for task in state.tasks:
            if task.interrupts:
                for interrupt_info in task.interrupts:
                    data = interrupt_info.value
                    
                    # определим action на основе типа
                    action_name = ""
                    if data.get("type") == "select_doctor":
                        action_name = "select_doctor"
                    elif data.get("type") == "select_slot":
                        action_name = "select_slot"
                    
                    # если нашелся, отправляем сообщение с actions
                    if action_name:
                        actions = [
                            cl.Action(name=action_name, label=opt, payload={"value": opt})
                            for opt in data.get("options", [])
                        ]
                        await cl.Message(
                            content=f"{data.get('title')}\n{data.get('message')}",
                            actions=actions
                        ).send()

@cl.on_message
async def handle_message(message: cl.Message):
    config = get_thread_config()
    try:
        await app_graph.ainvoke({"symptoms": message.content}, config)
        await check_and_send_interrupts(config)
    except Exception as e:
        LOGGER.error(f"Error in handle_message: {e}", exc_info=True)
        await cl.Message(content=f"⚠️ Ошибка: {str(e)}").send()

@cl.action_callback("select_doctor")
async def on_doctor_select(action: cl.Action):
    config = get_thread_config()

    LOGGER.info(f"Action 'select_doctor' received: {action.payload['value']}")

    # отправляем наш выбор
    await cl.Message(content=f"✅ Выбран врач: **{action.payload['value']}**").send()
    # и восстанваливаем работу графа после interrupt
    await app_graph.ainvoke(Command(resume=action.payload['value']), config)
    # проверим, не надо ли показать actions
    await check_and_send_interrupts(config)

@cl.action_callback("select_slot")
async def on_slot_select(action: cl.Action):
    config = get_thread_config()
    
    LOGGER.info(f"Action 'select_slot' received: {action.payload['value']}")

    await cl.Message(content=f"⏰ Выбрано время: **{action.payload['value']}**").send()
    await app_graph.ainvoke(Command(resume=action.payload['value']), config)
    await check_and_send_interrupts(config)

def get_thread_config() -> dict:
    thread_id = cl.user_session.get("thread_id")
    if not thread_id:
        thread_id = f"thread_{random.randint(1000, 9999)}"
        cl.user_session.set("thread_id", thread_id)
    return {"configurable": {"thread_id": thread_id}}
