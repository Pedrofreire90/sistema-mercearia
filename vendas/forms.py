from decimal import Decimal
from django import forms
from clientes.models import Cliente
from produtos.models import Produto
from .models import Venda


class ItemForm(forms.Form):
    produto = forms.ModelChoiceField(queryset=Produto.objects.order_by("nome"))
    quantidade = forms.DecimalField(
        max_digits=10, decimal_places=3, min_value=Decimal("0.001")
    )


class PagamentoForm(forms.Form):
    forma_pagamento = forms.ChoiceField(choices=Venda.FORMAS)
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.order_by("nome"),
        required=False,
        label="Cliente (só para fiado)",
    )

    def clean(self):
        dados = super().clean()
        if dados.get("forma_pagamento") == "fiado" and not dados.get("cliente"):
            self.add_error("cliente", "Selecione o cliente para vender fiado.")
        return dados