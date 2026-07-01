from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from enum import Enum

app = FastAPI(title="Room & Booking Management API")

rooms = [
    {"id": 1, "code": "R101", "name": "Room 101", "capacity": 30, "status": "AVAILABLE"},
    {"id": 2, "code": "R102", "name": "Room 102", "capacity": 20, "status": "AVAILABLE"},
    {"id": 3, "code": "R103", "name": "Room 103", "capacity": 40, "status": "MAINTENANCE"},
]

room_bookings = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date": "2026-07-01",
        "slot": "MORNING",
    }
]


class RoomStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    IN_USE = "IN_USE"
    MAINTENANCE = "MAINTENANCE"


class Slot(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"


class RoomCreate(BaseModel):
    code: str
    name: str
    capacity: int
    status: RoomStatus


class RoomUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    capacity: Optional[int] = None
    status: Optional[RoomStatus] = None


class BookingCreate(BaseModel):
    room_id: int
    class_name: str
    student_count: int
    date: str
    slot: Slot


def get_next_room_id():
    return max((r["id"] for r in rooms), default=0) + 1


def get_next_booking_id():
    return max((b["id"] for b in room_bookings), default=0) + 1


def validate_room(code: str, name: str, capacity: int, exclude_id: Optional[int] = None):
    if not name or not name.strip():
        raise HTTPException(status_code=400, detail="name không được rỗng")
    if capacity <= 0:
        raise HTTPException(status_code=400, detail="capacity phải lớn hơn 0")
    for r in rooms:
        if r["code"] == code and r["id"] != exclude_id:
            raise HTTPException(status_code=400, detail="code không được trùng")


def find_room(room_id: int):
    for r in rooms:
        if r["id"] == room_id:
            return r
    return None


# ---------------- ROOMS ----------------

@app.post("/rooms")
def create_room(room: RoomCreate):
    validate_room(room.code, room.name, room.capacity)
    new_room = {
        "id": get_next_room_id(),
        "code": room.code,
        "name": room.name,
        "capacity": room.capacity,
        "status": room.status.value,
    }
    rooms.append(new_room)
    return new_room


@app.get("/rooms")
def get_rooms(
    keyword: Optional[str] = None,
    status: Optional[RoomStatus] = None,
    min_capacity: Optional[int] = None,
):
    result = rooms
    if keyword:
        kw = keyword.lower()
        result = [r for r in result if kw in r["code"].lower() or kw in r["name"].lower()]
    if status:
        result = [r for r in result if r["status"] == status.value]
    if min_capacity is not None:
        result = [r for r in result if r["capacity"] >= min_capacity]
    return result


@app.get("/rooms/{room_id}")
def get_room(room_id: int):
    room = find_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


@app.put("/rooms/{room_id}")
def update_room(room_id: int, room: RoomUpdate):
    r = find_room(room_id)
    if not r:
        raise HTTPException(status_code=404, detail="Room not found")
    new_code = room.code if room.code is not None else r["code"]
    new_name = room.name if room.name is not None else r["name"]
    new_capacity = room.capacity if room.capacity is not None else r["capacity"]
    new_status = room.status.value if room.status is not None else r["status"]
    validate_room(new_code, new_name, new_capacity, exclude_id=room_id)
    r["code"] = new_code
    r["name"] = new_name
    r["capacity"] = new_capacity
    r["status"] = new_status
    return r


@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    for i, r in enumerate(rooms):
        if r["id"] == room_id:
            deleted = rooms.pop(i)
            return {"message": "Deleted", "room": deleted}
    raise HTTPException(status_code=404, detail="Room not found")


# ---------------- ROOM BOOKINGS ----------------

@app.post("/room-bookings")
def create_booking(booking: BookingCreate):
    room = find_room(booking.room_id)
    if not room:
        raise HTTPException(status_code=400, detail="room_id không tồn tại")
    if room["status"] != RoomStatus.AVAILABLE.value:
        raise HTTPException(status_code=400, detail="Phòng không ở trạng thái AVAILABLE")
    if booking.student_count <= 0:
        raise HTTPException(status_code=400, detail="student_count phải lớn hơn 0")
    if booking.student_count > room["capacity"]:
        raise HTTPException(status_code=400, detail="student_count vượt quá capacity của phòng")
    for b in room_bookings:
        if b["room_id"] == booking.room_id and b["date"] == booking.date and b["slot"] == booking.slot.value:
            raise HTTPException(status_code=400, detail="Phòng đã được đặt trong ngày và ca học này")

    new_booking = {
        "id": get_next_booking_id(),
        "room_id": booking.room_id,
        "class_name": booking.class_name,
        "student_count": booking.student_count,
        "date": booking.date,
        "slot": booking.slot.value,
    }
    room_bookings.append(new_booking)
    return new_booking


@app.get("/room-bookings")
def get_bookings():
    return room_bookings


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)