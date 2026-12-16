from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError


class Cliente(models.Model):
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=20, blank=True)
    limite_credito = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    @property
    def total_fiado(self):
        vendas = self.vendas.filter(forma_pagamento="fiado")
        return sum((v.total for v in vendas), Decimal("0"))

    @property
    def total_pago(self):
        return sum((p.valor for p in self.pagamentos.all()), Decimal("0"))

    @property
    def saldo_devedor(self):
        return self.total_fiado - self.total_pago

    def __str__(self):
        return self.nome


class PagamentoFiado(models.Model):
    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name="pagamentos"
    )
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.cliente} pagou R$ {self.valor}"
    
    def clean(self):
        if self.cliente_id and self.valor is not None:
            saldo = self.cliente.saldo_devedor
            if self.valor > saldo:
                raise ValidationError(
                    f"O cliente deve apenas R$ {saldo}. O pagamento não pode ser maior."
                )