from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Doctor, Specialty
from .slots import available_slots

# How far ahead we look for a doctor's next free time on the list page.
NEXT_AVAILABLE_DAYS = 14


def next_available(doctor, days=NEXT_AVAILABLE_DAYS):
    """Return the doctor's earliest free slot in the next `days` days,
    or None if the doctor is fully booked or not working in that period.
    Uses available_slots, so booked and past times are already excluded."""
    today = date.today()
    for i in range(days):
        slots = available_slots(doctor, today + timedelta(days=i))
        if slots:
            return slots[0]  # slots come back in time order
    return None


@login_required
def doctor_list(request):
    doctors = Doctor.objects.filter(is_active=True).select_related("user")
    # Optional filter, e.g. /doctors/?specialty=3
    specialty_id = request.GET.get("specialty")
    if specialty_id:
        doctors = doctors.filter(specialties__id=specialty_id)

    # prefetch_related loads all specialties in one query instead of one per card.
    doctors = list(doctors.distinct().prefetch_related("specialties"))
    # Attach the next free time to each doctor for the template:
    # {{ d.next_available }} is a datetime, or None.
    for d in doctors:
        d.next_available = next_available(d)

    return render(request, "doctors/doctor_list.html", {
        "doctors": doctors,
        "specialties": Specialty.objects.all(),
        "selected": specialty_id,
    })


@login_required
def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk, is_active=True)
    # Open slots for the next 7 days, grouped by day. Booked times are
    # already removed by available_slots.
    days = []
    for i in range(7):
        day = date.today() + timedelta(days=i)
        slots = available_slots(doctor, day)
        if slots:
            days.append({"day": day, "slots": slots})
    return render(request, "doctors/doctor_detail.html", {
        "doctor": doctor,
        "days": days,
    })