from decimal import Decimal
from django.conf import settings
from django.db import models
from produtos.models import Produto

class Venda(models.Model):
    FORMAS = [("dinheiro", "Dinheiro"), ("pix", "Pix"), ("cartao", "Cartão"),("fiado", "Fiado")]

    data = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    cliente = models.ForeignKey(
        "clientes.Cliente",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="vendas",
    )
    forma_pagamento = models.CharField(max_length=10, choices=FORMAS)

    @property
    def total(self):
        return sum((item.subtotal for item in self.itens.all()), Decimal("0"))

    @property
    def custo(self):
        return sum((item.custo for item in self.itens.all()), Decimal("0"))

    def __str__(self):
        return f"Venda {self.pk}"

class ItemVenda(models.Model):
    venda = models.ForeignKey(Venda, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    quantidade = models.DecimalField(max_digits=10, decimal_places=3)
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    custo_unitario = models.DecimalField(max_digits=10, decimal_places=2, default=0)


    @property
    def subtotal(self):
        return (self.quantidade * self.preco_unitario).quantize(Decimal("0.01"))

    @property
    def custo(self):
        return (self.quantidade * self.custo_unitario).quantize(Decimal("0.01"))