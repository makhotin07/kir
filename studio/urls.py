from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("booking/", views.book, name="book"),
    path("booking/success/", views.confirmation, name="confirmation"),
    path("booking/slots/", views.slots, name="slots"),
]
