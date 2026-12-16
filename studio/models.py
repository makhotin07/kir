from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

from .schedule import date_limits, overlaps, time_fits

PHONE_VALIDATOR = RegexValidator(r"^\+7[0-9]{10}\Z", "Укажите российский номер телефона.")


class Service(models.Model):
    slug = models.SlugField("Код", unique=True)
    name = models.CharField("Название", max_length=100)
    description = models.TextField("Описание")
    price = models.PositiveIntegerField("Цена, ₽", validators=[MinValueValidator(1)])
    duration = models.PositiveSmallIntegerField(
        "Длительность, мин", validators=[MinValueValidator(15), MaxValueValidator(660)]
    )
    position = models.PositiveSmallIntegerField("Порядок", default=0)
    active = models.BooleanField("Показывать на сайте", default=True)

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "услуга"
        verbose_name_plural = "услуги"

    def __str__(self):
        return self.name


class Barber(models.Model):
    slug = models.SlugField("Код", unique=True)
    name = models.CharField("Имя", max_length=100)
    specialty = models.CharField("Специализация", max_length=160)
    portrait = models.PositiveSmallIntegerField(
        "Портрет", choices=[(1, "Антон"), (2, "Дарья"), (3, "Михаил")], default=1
    )
    active = models.BooleanField("Показывать на сайте", default=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = "мастер"
        verbose_name_plural = "мастера"

    def __str__(self):
        return self.name


class Booking(models.Model):
    class Status(models.TextChoices):
        RESERVED = "reserved", "Записан"
        COMPLETED = "completed", "Выполнена"
        CANCELLED = "cancelled", "Отменена"

    service = models.ForeignKey(Service, models.PROTECT, verbose_name="Услуга")
    barber = models.ForeignKey(Barber, models.PROTECT, verbose_name="Мастер")
    date = models.DateField("Дата")
    time = models.TimeField("Время")
    name = models.CharField("Имя клиента", max_length=100)
    phone = models.CharField("Телефон", max_length=12, validators=[PHONE_VALIDATOR])
    duration = models.PositiveSmallIntegerField("Длительность, мин", editable=False, default=0)
    status = models.CharField(
        "Статус", max_length=12, choices=Status.choices, default=Status.RESERVED
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        ordering = ["-date", "-time"]
        verbose_name = "запись"
        verbose_name_plural = "записи"
        constraints = [
            models.UniqueConstraint(
                fields=["barber", "date", "time"],
                condition=~models.Q(status="cancelled"),
                name="unique_occupied_start",
            ),
        ]
        indexes = [models.Index(fields=["barber", "date"])]

    def __str__(self):
        return f"{self.name} — {self.date:%d.%m.%Y} {self.time:%H:%M}"

    @classmethod
    def occupied(cls, barber, date):
        return cls.objects.filter(barber=barber, date=date).exclude(status=cls.Status.CANCELLED)

    def clean(self):
        super().clean()
        if not all((self.barber_id, self.service_id, self.date, self.time)):
            return
        previous = Booking.objects.filter(pk=self.pk).first() if self.pk else None
        if not previous or previous.service_id != self.service_id:
            self.duration = self.service.duration
        if self.status == self.Status.CANCELLED:
            return

        schedule_fields = ("date", "time", "barber_id", "service_id")
        schedule_changed = previous is None or any(
            getattr(previous, field) != getattr(self, field) for field in schedule_fields
        )
        if schedule_changed:
            today, last_day = date_limits()
            if not today <= self.date <= last_day:
                raise ValidationError({"date": "Выберите дату в пределах ближайших 30 дней."})
            if datetime.combine(self.date, self.time) <= timezone.localtime().replace(tzinfo=None):
                raise ValidationError({"time": "Выберите время в будущем."})
        if not time_fits(self.date, self.time, self.duration):
            raise ValidationError({"time": "Это время выходит за пределы расписания."})

        occupied = self.occupied(self.barber, self.date).exclude(pk=self.pk)
        if overlaps(self.date, self.time, self.duration, occupied.values_list("time", "duration")):
            raise ValidationError({"time": "Это время уже занято. Выберите другой интервал."})
