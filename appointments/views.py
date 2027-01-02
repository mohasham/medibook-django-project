from datetime import date, datetime, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from doctors.slots import available_slots

from .models import CHANGE_DEADLINE_HOURS, Appointment
from .services import (
    BookingError,
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
)

# Statuses that still count as an active booking.
ACTIVE = (Appointment.Status.PENDING, Appointment.Status.CONFIRMED)


@login_required
@require_POST
def book(request, doctor_id):
    # Only patients book. Doctors and admins are turned away.
    if request.user.role != User.Role.PATIENT:
        messages.error(request, "Only patients can book appointments.")
        return redirect("doctors:detail", pk=doctor_id)

    try:
        # The radio's value is ISO text such as 2026-12-30T15:00:00+02:00.
        start = datetime.fromisoformat(request.POST["start_time"])
        book_appointment(doctor_id, request.user, start)
        messages.success(request, "Appointment booked.")
        return redirect("appointments:mine")  # show the new booking
    except BookingError as e:
        messages.error(request, str(e))
    except (KeyError, ValueError):
        messages.error(request, "Invalid time.")

    return redirect("doctors:detail", pk=doctor_id)


def _badge(appt, now):
    """Which status badge to show: (css key, label).
    A confirmed visit whose time has passed is shown as "Past",
    so it no longer looks like an upcoming appointment."""
    if appt.status in ACTIVE and appt.start_time < now:
        return ("past", "Past")
    return (appt.status, appt.get_status_display())


@login_required
def my_appointments(request):
    now = timezone.now()
    deadline = timedelta(hours=CHANGE_DEADLINE_HOURS)
    mine = (
        Appointment.objects.filter(patient=request.user)
        .select_related("doctor__user")
        .prefetch_related("doctor__specialties")
    )

    # Upcoming = active AND in the future, soonest first.
    upcoming = list(mine.filter(status__in=ACTIVE, start_time__gte=now).order_by("start_time"))
    # Past = everything else: time has passed, or cancelled/completed. Newest first.
    past = list(
        mine.filter(Q(start_time__lt=now) | ~Q(status__in=ACTIVE)).order_by("-start_time")
    )

    for a in upcoming:
        # Buttons only while the 2-hour rule still allows changes.
        # The service enforces the rule anyway; this only avoids useless buttons.
        a.can_change = a.start_time - deadline > now
        a.badge_key, a.badge_label = _badge(a, now)
    for a in past:
        a.badge_key, a.badge_label = _badge(a, now)

    return render(request, "appointments/my_appointments.html", {
        "upcoming": upcoming,
        "past": past,
        "deadline_hours": CHANGE_DEADLINE_HOURS,
    })


@login_required
@require_POST
def cancel(request, pk):
    # 404 if it does not exist or belongs to someone else.
    get_object_or_404(Appointment, pk=pk, patient=request.user)
    try:
        # The service enforces the 2-hour rule and the status rules.
        cancel_appointment(pk, request.user)
        messages.success(request, "Appointment cancelled.")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("appointments:mine")


@login_required
def reschedule(request, pk):
    appt = get_object_or_404(
        Appointment.objects.select_related("doctor__user"), pk=pk, patient=request.user
    )

    if request.method == "POST":
        try:
            new_start = datetime.fromisoformat(request.POST["start_time"])
            # Books the new slot and cancels the old one in one transaction.
            reschedule_appointment(pk, request.user, new_start)
            messages.success(request, "Appointment rescheduled.")
            return redirect("appointments:mine")
        except BookingError as e:
            messages.error(request, str(e))
        except (KeyError, ValueError):
            messages.error(request, "Invalid time.")
        return redirect("appointments:reschedule", pk=pk)

    # GET: the same doctor's free slots for the next 7 days.
    days = []
    for i in range(7):
        day = date.today() + timedelta(days=i)
        slots = available_slots(appt.doctor, day)
        if slots:
            days.append({"day": day, "slots": slots})
    return render(request, "appointments/reschedule.html", {"appt": appt, "days": days})