from django.db import transaction
from produtos.models import Produto
from .models import Venda, ItemVenda

class EstoqueInsuficiente(Exception):
    pass

@transaction.atomic
def registrar_venda(usuario, forma_pagamento, itens):
    """itens: lista de (produto_id, quantidade)"""
    venda = Venda.objects.create(usuario=usuario, forma_pagamento=forma_pagamento)
    for produto_id, quantidade in itens:
        produto = Produto.objects.select_for_update().get(pk=produto_id)
        if produto.estoque < quantidade:
            raise EstoqueInsuficiente(
                f"Estoque insuficiente de {produto.nome}: restam {produto.estoque}."
            )
        ItemVenda.objects.create(
            venda=venda,
            produto=produto,
            quantidade=quantidade,
            preco_unitario=produto.preco_venda,
        )
        produto.estoque -= quantidade
        produto.save(update_fields=["estoque"])
    return venda