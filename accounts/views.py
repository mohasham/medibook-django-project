from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from doctors.models import Doctor, Specialty
from doctors.views import next_available

from .forms import PatientRegistrationForm


def register(request):
    # Already logged in? No need to register again.
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # log them in straight after registering
            messages.success(request, "Welcome! Your account has been created.")
            return redirect("home")
    else:
        form = PatientRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def home(request):
    """The site's front page.
    - Logged-out visitors see the public landing page (landing.html),
      filled with REAL data: all specialties and up to 3 active doctors.
    - Logged-in users see their personal home page (home.html).
    No @login_required here, on purpose: visitors must be able to see it."""
    if not request.user.is_authenticated:
        doctors = list(
            Doctor.objects.filter(is_active=True)
            .select_related("user")
            .prefetch_related("specialties")[:3]
        )
        # Same "next free time" as on the Doctors list page.
        for d in doctors:
            d.next_available = next_available(d)
        return render(request, "landing.html", {
            "specialties": Specialty.objects.all(),
            "doctors": doctors,
        })
    return render(request, "home.html")
