from datetime import datetime

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .forms import BookingForm, SlotSelectionForm
from .models import Barber, Booking, Service
from .schedule import START_TIMES, overlaps, time_fits


@require_GET
def home(request):
    services = list(Service.objects.filter(active=True))
    categories = {
        "haircut": "Стрижки", "fade": "Фейды", "beard": "Борода", "shave": "Бритьё",
    }
    active_slugs = {service.slug for service in services}
    return render(request, "studio/home.html", {
        "services": services,
        "categories": [(slug, label) for slug, label in categories.items() if slug in active_slugs],
        "barbers": Barber.objects.filter(active=True),
    })


@require_http_methods(["GET", "POST"])
def book(request):
    initial = {}
    for key in ("service", "barber"):
        value = request.GET.get(key, "")
        if len(value) <= 19 and value.isascii() and value.isdecimal():
            initial[key] = value

    form = BookingForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        try:
            # SQLite takes a write lock before reading availability, serializing
            # overlapping requests from public and admin views.
            with transaction.atomic():
                if form.is_valid():
                    booking = form.booking()
                    booking.full_clean()
                    booking.save()
                else:
                    return render(request, "studio/book.html", {"form": form})
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error("time", "Это время уже занято. Выберите другой интервал.")
        else:
            request.session["booking_confirmation"] = {
                "service": booking.service.name,
                "barber": booking.barber.name,
                "date": booking.date.strftime("%d.%m.%Y"),
                "time": booking.time.strftime("%H:%M"),
            }
            return redirect("confirmation")
    return render(request, "studio/book.html", {"form": form})


@require_GET
@never_cache
def slots(request):
    form = SlotSelectionForm(request.GET)
    if not form.is_valid():
        error = next(iter(form.errors.values()))[0]
        return JsonResponse({"error": error}, status=400)

    service = form.cleaned_data["service"]
    barber = form.cleaned_data["barber"]
    day = form.cleaned_data["date"]
    occupied = list(Booking.occupied(barber, day).values_list("time", "duration"))
    now = timezone.localtime().replace(tzinfo=None)
    return JsonResponse({"slots": [
        {"value": start.strftime("%H:%M"), "label": start.strftime("%H:%M")}
        for start in START_TIMES
        if datetime.combine(day, start) > now
        and time_fits(day, start, service.duration)
        and not overlaps(day, start, service.duration, occupied)
    ]})


@require_GET
@never_cache
def confirmation(request):
    details = request.session.get("booking_confirmation")
    if details is None:
        return redirect("book")
    return render(request, "studio/confirmation.html", {"details": details})
