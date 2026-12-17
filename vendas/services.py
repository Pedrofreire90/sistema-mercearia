from django.db import transaction
from clientes.models import Cliente
from produtos.models import Produto
from .models import Venda, ItemVenda


class EstoqueInsuficiente(Exception):
    pass


class FiadoInvalido(Exception):
    pass


class LimiteExcedido(FiadoInvalido):
    pass


@transaction.atomic
def registrar_venda(usuario, forma_pagamento, itens, cliente=None):
    """itens: lista de (produto_id, quantidade)"""
    fiado = forma_pagamento == "fiado"
    if fiado:
        if cliente is None:
            raise FiadoInvalido("Selecione o cliente para vender fiado.")
        cliente = Cliente.objects.select_for_update().get(pk=cliente.pk)

    venda = Venda.objects.create(
        usuario=usuario,
        forma_pagamento=forma_pagamento,
        cliente=cliente if fiado else None,
    )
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
            custo_unitario=produto.preco_custo,
        )
        produto.estoque -= quantidade
        produto.save(update_fields=["estoque"])

    # a venda já está gravada, então o saldo já inclui o valor dela
    if fiado and cliente.saldo_devedor > cliente.limite_credito:
        raise LimiteExcedido(
            f"Limite excedido: {cliente.nome} ficaria devendo "
            f"R$ {cliente.saldo_devedor} (limite R$ {cliente.limite_credito})."
        )
    return venda