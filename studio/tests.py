from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Barber, Booking, Service


class BookingTests(TestCase):
    def setUp(self):
        self.book = reverse("book")
        self.slots = reverse("slots")
        self.date = timezone.localdate() + timedelta(days=1)
        self.service = Service.objects.get(slug="haircut")
        self.barber = Barber.objects.get(slug="anton")
        self.selection = {
            "service": self.service.pk,
            "barber": self.barber.pk,
            "date": self.date.isoformat(),
        }
        self.details = {"name": "Проверка", "phone": "8 (900) 000-00-00"}

    def post(self, start, **updates):
        return self.client.post(self.book, {
            **self.selection, **self.details, "time": start, **updates,
        })

    def available(self, **updates):
        response = self.client.get(self.slots, {**self.selection, **updates})
        self.assertEqual(response.status_code, 200)
        return {slot["value"] for slot in response.json()["slots"]}

    def test_booking_persists_and_normalizes_phone(self):
        self.assertRedirects(self.post("10:00"), reverse("confirmation"))
        booking = Booking.objects.get()
        self.assertEqual(booking.phone, "+79000000000")
        self.assertEqual(booking.duration, 60)

    def test_overlapping_booking_is_rejected_server_side(self):
        self.post("11:00")
        overlap = self.post("10:45")
        self.assertContains(overlap, "Это время уже занято.")
        self.assertEqual(Booking.objects.count(), 1)
        self.assertRedirects(self.post("12:00"), reverse("confirmation"))

    def test_availability_respects_duration_and_cancellation(self):
        self.post("11:00")
        # A later catalog edit must not change the duration of a saved visit.
        Service.objects.filter(pk=self.service.pk).update(duration=30)
        starts = self.available()
        self.assertNotIn("10:45", starts)
        self.assertNotIn("11:45", starts)
        self.assertIn("12:00", starts)
        self.assertIn("11:00", self.available(barber=Barber.objects.get(slug="darya").pk))
        Booking.objects.update(status=Booking.Status.CANCELLED)
        self.assertIn("11:00", self.available())

    def test_rejects_bad_date_and_phone_and_visit_after_closing(self):
        self.assertContains(self.post("10:00", phone="123"), "Введите номер")
        self.assertContains(
            self.post("10:00", date=(timezone.localdate() - timedelta(days=1)).isoformat()),
            "Выберите дату в пределах ближайших 30 дней.",
        )
        self.assertContains(self.post("20:15"), "выходит за пределы расписания")
        self.assertFalse(Booking.objects.exists())
