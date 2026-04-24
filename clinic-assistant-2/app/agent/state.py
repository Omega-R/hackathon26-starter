from typing import Annotated, TypedDict, List, Optional, Dict

class BookingState(TypedDict, total=False):
    symptoms: str
    specialty: str
    available_doctors: List[Dict[str, str]]
    selected_doctor_id: str
    selected_doctor_name: str
    available_slots: List[str]
    selected_slot: str
    booking_id: str
    confirmation_msg: str
