from django.urls import path
from . import views

urlpatterns = [
    path("", views.caixa, name="caixa"),
    path("adicionar/", views.adicionar, name="adicionar"),
    path("remover/<int:produto_id>/", views.remover, name="remover"),
    path("limpar/", views.limpar, name="limpar"),
    path("finalizar/", views.finalizar, name="finalizar"),
]