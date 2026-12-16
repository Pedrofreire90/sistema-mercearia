from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import PagamentoFiadoForm
from .models import Cliente


@login_required
def devedores(request):
    clientes = [c for c in Cliente.objects.order_by("nome") if c.saldo_devedor > 0]
    return render(request, "clientes/devedores.html", {"clientes": clientes})


@login_required
def registrar_pagamento(request):
    form = PagamentoFiadoForm(
        request.POST or None, initial={"cliente": request.GET.get("cliente")}
    )
    if request.method == "POST" and form.is_valid():
        pagamento = form.save()
        messages.success(
            request,
            f"Pagamento de R$ {pagamento.valor} de {pagamento.cliente} registrado.",
        )
        return redirect("devedores")
    return render(request, "clientes/pagamento.html", {"form": form})
# Create your views here.
