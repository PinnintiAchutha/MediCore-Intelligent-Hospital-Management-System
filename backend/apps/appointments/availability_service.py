"""Smart doctor slot availability calculator based on DoctorSchedule and existing Appointments."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from apps.appointments.models import Appointment
from apps.doctors.models import Doctor, DoctorSchedule


def compute_available_slots(doctor: Doctor, target_date: date) -> dict[str, Any]:
    """Return available and booked time slots for a doctor on target_date."""
    dow = target_date.weekday()
    schedules = list(
        DoctorSchedule.objects.filter(
            doctor=doctor,
            hospital=doctor.hospital,
            day_of_week=dow,
            is_active=True,
        ).order_by("start_time")
    )
    booked_times = set(
        Appointment.objects.filter(
            doctor=doctor,
            hospital=doctor.hospital,
            scheduled_date=target_date,
            is_active=True,
        )
        .exclude(status__in=["CANCELLED", "NO_SHOW"])
        .values_list("scheduled_time", flat=True)
    )

    slots: list[dict[str, Any]] = []
    for sched in schedules:
        cur = datetime.combine(target_date, sched.start_time)
        end_dt = datetime.combine(target_date, sched.end_time)
        step = timedelta(minutes=max(5, sched.slot_duration_minutes))
        while cur + step <= end_dt:
            t_val = cur.time()
            slots.append(
                {
                    "time": t_val.strftime("%H:%M:%S"),
                    "room_number": sched.room_number,
                    "is_available": t_val not in booked_times,
                }
            )
            cur += step

    return {
        "doctor_id": str(doctor.id),
        "date": target_date.isoformat(),
        "day_of_week": dow,
        "total_slots": len(slots),
        "available_count": sum(1 for s in slots if s["is_available"]),
        "slots": slots,
    }
