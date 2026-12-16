from django.urls import path
from . import views

urlpatterns = [
    path("", views.devedores, name="devedores"),
    path("pagamento/", views.registrar_pagamento, name="pagamento"),
]