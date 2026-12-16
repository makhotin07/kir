import re
from datetime import time

from django import forms

from .models import Barber, Booking, Service
from .schedule import START_TIMES, date_limits


class SlotSelectionForm(forms.Form):
    service = forms.ModelChoiceField(
        label="Услуга", queryset=Service.objects.filter(active=True), empty_label="Выберите услугу"
    )
    barber = forms.ModelChoiceField(
        label="Мастер", queryset=Barber.objects.filter(active=True), empty_label="Выберите мастера"
    )
    date = forms.DateField(label="Дата", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today, last_day = date_limits()
        self.fields["date"].widget.attrs.update(min=today.isoformat(), max=last_day.isoformat())

    def clean_date(self):
        day = self.cleaned_data["date"]
        today, last_day = date_limits()
        if not today <= day <= last_day:
            raise forms.ValidationError("Выберите дату в пределах ближайших 30 дней.")
        return day


class BookingForm(SlotSelectionForm):
    time = forms.TypedChoiceField(
        label="Время", coerce=time.fromisoformat,
        choices=[("", "Выберите время"), *((t.strftime("%H:%M"), t.strftime("%H:%M")) for t in START_TIMES)],
    )
    name = forms.CharField(label="Имя", max_length=100, widget=forms.TextInput(
        attrs={"autocomplete": "given-name", "placeholder": "Александр"}
    ))
    phone = forms.CharField(label="Телефон", max_length=32, widget=forms.TextInput(
        attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+7 (___) ___-__-__"}
    ))

    def clean_phone(self):
        value = self.cleaned_data["phone"]
        digits = re.sub(r"[\s()+-]", "", value)
        if re.fullmatch(r"[78][0-9]{10}", digits):
            return "+7" + digits[1:]
        raise forms.ValidationError("Введите номер в формате +7 (999) 123-45-67.")

    def booking(self):
        return Booking(**self.cleaned_data)
