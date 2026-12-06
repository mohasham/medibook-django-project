from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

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
    - Logged-out visitors see the public landing page (landing.html).
    - Logged-in users see their personal home page (home.html).
    No @login_required here, on purpose: visitors must be able to see it."""
    if not request.user.is_authenticated:
        return render(request, "landing.html")
    return render(request, "home.html")