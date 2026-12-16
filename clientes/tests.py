from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from produtos.models import Produto
from vendas.services import registrar_venda
from .models import Cliente, PagamentoFiado


class PagamentoFiadoTests(TestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user("caixa", password="senha123")
        arroz = Produto.objects.create(
            nome="Arroz",
            preco_custo=Decimal("6.00"),
            preco_venda=Decimal("10.00"),
            estoque=Decimal("100"),
        )
        self.cliente = Cliente.objects.create(
            nome="Dona Maria", limite_credito=Decimal("50.00")
        )
        # a cliente passa a dever R$ 30
        registrar_venda(
            usuario, "fiado", [(arroz.pk, Decimal("3"))], cliente=self.cliente
        )

    def test_pagamento_maior_que_a_divida_e_recusado(self):
        pagamento = PagamentoFiado(cliente=self.cliente, valor=Decimal("30.01"))

        with self.assertRaises(ValidationError):
            pagamento.full_clean()

    def test_pagamento_igual_a_divida_quita_o_saldo(self):
        pagamento = PagamentoFiado(cliente=self.cliente, valor=Decimal("30.00"))
        pagamento.full_clean()
        pagamento.save()

        self.assertEqual(self.cliente.saldo_devedor, Decimal("0"))

# Create your tests here.
