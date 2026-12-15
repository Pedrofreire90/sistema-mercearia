from decimal import Decimal
from produtos.models import Produto

CHAVE = "carrinho"


class Carrinho:
    """Guarda {produto_id: quantidade} na sessão. A quantidade vai como texto,
    porque a sessão não aceita Decimal."""

    def __init__(self, session):
        self.session = session
        self.itens = session.get(CHAVE, {})

    def _salvar(self):
        self.session[CHAVE] = self.itens
        self.session.modified = True

    def quantidade_de(self, produto):
        return Decimal(self.itens.get(str(produto.pk), "0"))

    def adicionar(self, produto, quantidade):
        self.itens[str(produto.pk)] = str(self.quantidade_de(produto) + quantidade)
        self._salvar()

    def remover(self, produto_id):
        self.itens.pop(str(produto_id), None)
        self._salvar()

    def limpar(self):
        self.itens = {}
        self._salvar()

    def linhas(self):
        produtos = Produto.objects.in_bulk([int(pk) for pk in self.itens])
        linhas = []
        for pk, qtd in self.itens.items():
            produto = produtos.get(int(pk))
            if produto is None:  # produto apagado depois de entrar no carrinho
                continue
            quantidade = Decimal(qtd)
            subtotal = (quantidade * produto.preco_venda).quantize(Decimal("0.01"))
            linhas.append(
                {"produto": produto, "quantidade": quantidade, "subtotal": subtotal}
            )
        return linhas

    def total(self):
        return sum((linha["subtotal"] for linha in self.linhas()), Decimal("0"))

    def para_registro(self):
        """Formato que registrar_venda espera: lista de (produto_id, quantidade)."""
        return [(int(pk), Decimal(qtd)) for pk, qtd in sorted(self.itens.items(), key=lambda i: int(i[0]))]