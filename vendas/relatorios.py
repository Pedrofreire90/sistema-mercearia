from decimal import Decimal

from django.db.models import F

from clientes.models import Cliente
from produtos.models import Produto
from .models import Venda

ZERO = Decimal("0")


def resumo_do_dia(dia):
    vendas = list(Venda.objects.filter(data__date=dia).prefetch_related("itens"))
    por_forma = {
        codigo: {"codigo": codigo, "nome": nome, "quantidade": 0, "total": ZERO}
        for codigo, nome in Venda.FORMAS
    }
    total = custo = ZERO
    for venda in vendas:
        valor = venda.total
        linha = por_forma[venda.forma_pagamento]
        linha["quantidade"] += 1
        linha["total"] += valor
        total += valor
        custo += venda.custo
    return {
        "quantidade": len(vendas),
        "total": total,
        "custo": custo,
        "lucro": total - custo,
        "por_forma": list(por_forma.values()),
    }


def produtos_com_estoque_baixo():
    return Produto.objects.filter(estoque__lte=F("estoque_minimo")).order_by("nome")


def total_a_receber():
    return sum((c.saldo_devedor for c in Cliente.objects.all()), ZERO)