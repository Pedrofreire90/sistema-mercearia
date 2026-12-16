from decimal import Decimal
from django import forms
from .models import Cliente, PagamentoFiado


class PagamentoFiadoForm(forms.ModelForm):
    cliente = forms.ModelChoiceField(queryset=Cliente.objects.order_by("nome"))
    valor = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )

    class Meta:
        model = PagamentoFiado
        fields = ["cliente", "valor"]