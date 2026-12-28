from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from clientes.models import Cliente
from produtos.models import Produto
from vendas.models import Venda
from vendas.services import registrar_venda

SENHA_DEMO = "demo1234"

PRODUTOS = [
    # nome, custo, venda, estoque, mínimo
    ("Arroz 5kg", "17.50", "24.90", "40", "10"),
    ("Feijão 1kg", "5.80", "8.90", "60", "15"),
    ("Leite integral 1L", "4.20", "5.99", "80", "20"),
    ("Banana (kg)", "3.50", "6.90", "25.500", "8"),
    ("Café 500g", "12.00", "18.50", "3", "5"),  # abaixo do mínimo
    ("Açúcar 1kg", "3.90", "5.49", "50", "10"),
]


class Command(BaseCommand):
    help = "Cria usuários, produtos, clientes e vendas fictícios para demonstração."

    def handle(self, *args, **options):
        User = get_user_model()

        dono = self._usuario(User, "dono")
        self._usuario(User, "atendente")
        Group.objects.get(name="Dono").user_set.add(dono)

        produtos = {}
        for nome, custo, venda, estoque, minimo in PRODUTOS:
            produto, _ = Produto.objects.get_or_create(
                nome=nome,
                defaults={
                    "preco_custo": Decimal(custo),
                    "preco_venda": Decimal(venda),
                    "estoque": Decimal(estoque),
                    "estoque_minimo": Decimal(minimo),
                },
            )
            produtos[nome] = produto

        cliente, _ = Cliente.objects.get_or_create(
            nome="Cliente Exemplo",
            defaults={"telefone": "(11) 90000-0000", "limite_credito": Decimal("100.00")},
        )

        if not Venda.objects.exists():
            arroz = produtos["Arroz 5kg"]
            leite = produtos["Leite integral 1L"]
            feijao = produtos["Feijão 1kg"]
            banana = produtos["Banana (kg)"]
            registrar_venda(dono, "pix", [(arroz.pk, Decimal("1")), (leite.pk, Decimal("3"))])
            registrar_venda(dono, "dinheiro", [(banana.pk, Decimal("1.250"))])
            registrar_venda(dono, "fiado", [(feijao.pk, Decimal("4"))], cliente=cliente)

        self.stdout.write(self.style.SUCCESS("Dados de demonstração prontos."))

    def _usuario(self, User, username):
        usuario, criado = User.objects.get_or_create(username=username)
        if criado:
            usuario.set_password(SENHA_DEMO)
            usuario.save()
        return usuario