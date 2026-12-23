from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .carrinho import Carrinho
from .forms import ItemForm, PagamentoForm
from .services import EstoqueInsuficiente, registrar_venda, FiadoInvalido
from django.utils import timezone
from mercearia.permissoes import dono_required, eh_dono
from .relatorios import produtos_com_estoque_baixo, resumo_do_dia, total_a_receber


def _render_caixa(request, carrinho, item_form=None, pagamento_form=None):
    contexto = {
        "item_form": item_form or ItemForm(),
        "pagamento_form": pagamento_form or PagamentoForm(),
        "linhas": carrinho.linhas(),
        "total": carrinho.total(),
        "eh_dono": eh_dono(request.user),
    }
    return render(request, "vendas/caixa.html", contexto)


@login_required
def caixa(request):
    return _render_caixa(request, Carrinho(request.session))


@login_required
@require_POST
def adicionar(request):
    carrinho = Carrinho(request.session)
    form = ItemForm(request.POST)
    if form.is_valid():
        produto = form.cleaned_data["produto"]
        quantidade = form.cleaned_data["quantidade"]
        if carrinho.quantidade_de(produto) + quantidade > produto.estoque:
            form.add_error(
                "quantidade", f"Estoque insuficiente: restam {produto.estoque}."
            )
        else:
            carrinho.adicionar(produto, quantidade)
            return redirect("caixa")
    return _render_caixa(request, carrinho, item_form=form)


@login_required
@require_POST
def remover(request, produto_id):
    Carrinho(request.session).remover(produto_id)
    return redirect("caixa")


@login_required
@require_POST
def limpar(request):
    Carrinho(request.session).limpar()
    return redirect("caixa")


@login_required
@require_POST
def finalizar(request):
    carrinho = Carrinho(request.session)
    if not carrinho.itens:
        messages.error(request, "O carrinho está vazio.")
        return redirect("caixa")

    form = PagamentoForm(request.POST)
    if not form.is_valid():
        return _render_caixa(request, carrinho, pagamento_form=form)

    try:
        venda = registrar_venda(
            request.user,
            form.cleaned_data["forma_pagamento"],
            carrinho.para_registro(),
            cliente=form.cleaned_data["cliente"],
        )
    except (EstoqueInsuficiente, FiadoInvalido) as erro:
        messages.error(request, str(erro))
        return redirect("caixa")

    carrinho.limpar()
    messages.success(request, f"Venda {venda.pk} registrada. Total: R$ {venda.total}")
    return redirect("caixa")

@dono_required
def painel(request):
    hoje = timezone.localdate()
    contexto = {
        "hoje": hoje,
        "resumo": resumo_do_dia(hoje),
        "estoque_baixo": produtos_com_estoque_baixo(),
        "a_receber": total_a_receber(),
    }
    return render(request, "vendas/painel.html", contexto)