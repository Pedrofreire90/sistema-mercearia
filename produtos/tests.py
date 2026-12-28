from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from vendas.models import Venda
from .models import Produto


class CarregarDemoTests(TestCase):
    def test_comando_pode_rodar_duas_vezes_sem_duplicar(self):
        call_command("carregar_demo", stdout=StringIO())
        call_command("carregar_demo", stdout=StringIO())

        self.assertEqual(Produto.objects.count(), 6)
        self.assertEqual(Venda.objects.count(), 3)
        self.assertEqual(get_user_model().objects.count(), 2)