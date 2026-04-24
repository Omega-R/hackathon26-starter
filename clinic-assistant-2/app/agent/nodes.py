import chainlit as cl
import random
from typing import List
from pydantic import BaseModel, Field
from langchain_core.runnables import RunnableConfig, ensure_config
from langgraph.types import interrupt

from app.agent.state import BookingState
from app.services.llm import get_llm
from app.utils.logger import LOGGER
from app.utils.strings import generate_short_uuid

DOCTORS_DB = [
    {"id": "d1", "name": "Иванов А.А.", "specialty": "терапевт"},
    {"id": "d2", "name": "Петрова М.В.", "specialty": "терапевт"},
    {"id": "d3", "name": "Сидоров К.П.", "specialty": "кардиолог"},
    {"id": "d4", "name": "Кузнецова Е.С.", "specialty": "невролог"},
    {"id": "d5", "name": "Морозов Д.И.", "specialty": "офтальмолог"},
]

def get_slots_for_doctor(doctor_id: str) -> List[str]:
    base_hours = [9, 10, 11, 14, 15, 16]
    slots = []
    for _ in range(3):
        h = random.choice(base_hours)
        m = random.choice(["00", "30"])
        slots.append(f"{h:02d}:{m}")

    return sorted(list(set(slots)))

class SpecialtyResponse(BaseModel):
    specialty: str = Field(description="Название медицинской специальности на русском")

async def analyze_symptoms(state: BookingState, config: RunnableConfig) -> dict:
    safe_config = ensure_config(config)
    
    symptoms = state.get('symptoms', '')
    LOGGER.info(f"Analyzing symptoms: {symptoms}")

    prompt = (
        f"Проанализируй симптомы пациента и определи наиболее подходящую медицинскую специальность.\nОтвечай только на русскомя языке. Выбирай тлько из специальностей: терапевт, кардиолог, невролог, офтальмолог. Если они не подходят, выбирай - терапевт."
        f"Симптомы: {symptoms}\n"
        f"Верни только JSON с полем specialty."
    )
    try:
        result = await get_llm(SpecialtyResponse).ainvoke(prompt, config=safe_config)
        specialty = result.specialty.lower().strip()
        
        LOGGER.info(f"LLM determined specialty: {specialty}")
    except Exception as e:
        LOGGER.error(f"Error during symptom analysis: {e}")
        specialty = "терапевт"
        
        LOGGER.info("Falling back to default specialty: терапевт")

    filtered = [d for d in DOCTORS_DB if d["specialty"] == specialty]
    if not filtered:
        specialty = "терапевт"
        filtered = [d for d in DOCTORS_DB if d["specialty"] == specialty]

    return {"specialty": specialty, "available_doctors": filtered}

async def select_doctor_node(state: BookingState) -> dict:
    options = [d["name"] for d in state["available_doctors"]]
    LOGGER.info(f"Will offer doctors in select_doctor_node")
    chosen_name = interrupt({
        "type": "select_doctor",
        "title": "👨‍⚕️ Выберите врача",
        "message": f"Подходящая специальность: **{state['specialty']}**",
        "options": options
    })
    doctor = next((d for d in state["available_doctors"] if d["name"] == chosen_name), state["available_doctors"][0])
    LOGGER.info(f"Doctor selected: {doctor['name']} (ID: {doctor['id']})")

    return {"selected_doctor_id": doctor["id"], "selected_doctor_name": doctor["name"]}

async def select_slot_node(state: BookingState) -> dict:
    slots = get_slots_for_doctor(state["selected_doctor_id"])
    chosen_slot = interrupt({
        "type": "select_slot",
        "title": "📅 Выберите время",
        "message": "Доступные слоты:",
        "options": slots
    })
    LOGGER.info(f"Time slot selected: {chosen_slot}")

    return {"selected_slot": chosen_slot}

async def book_appointment(state: BookingState) -> dict:
    booking_id = generate_short_uuid()
    LOGGER.info(f"Booking successful! ID: {booking_id}, Doctor: {state['selected_doctor_name']}, Slot: {state['selected_slot']}")
    msg = (
        f"✅ **Запись успешно создана!**\n\n"
        f"👨‍⚕️ Врач: {state['selected_doctor_name']}\n"
        f"🏥 Специальность: {state['specialty']}\n"
        f"⏰ Время: {state['selected_slot']}\n"
        f"🔢 Номер записи: `{booking_id}`\n\n"
        f"Сохраните номер для подтверждения."
    )
    await cl.Message(content=f"{msg}").send()
  
    return {"booking_id": booking_id, "confirmation_msg": msg}