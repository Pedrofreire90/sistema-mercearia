from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .forms import VendaForm
from .services import registrar_venda, EstoqueInsuficiente

@login_required
def caixa(request):
    form = VendaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        dados = form.cleaned_data
        try:
            venda = registrar_venda(
                request.user,
                dados["forma_pagamento"],
                [(dados["produto"].pk, dados["quantidade"])],
            )
        except EstoqueInsuficiente as erro:
            form.add_error(None, str(erro))
        else:
            messages.success(request, f"Venda {venda.pk} registrada. Total: R$ {venda.total}")
            return redirect("caixa")
    return render(request, "vendas/caixa.html", {"form": form})
# Create your views here.
