from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from clientes.models import Cliente, PagamentoFiado
from produtos.models import Produto
from .models import ItemVenda, Venda
from .services import EstoqueInsuficiente, registrar_venda, FiadoInvalido, LimiteExcedido
from .forms import PagamentoForm
from datetime import timedelta
from django.utils import timezone
from .relatorios import produtos_com_estoque_baixo, resumo_do_dia, total_a_receber
from django.contrib.auth.models import Group


class RegistrarVendaTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("caixa", password="senha123")
        self.arroz = Produto.objects.create(
            nome="Arroz",
            preco_custo=Decimal("4.00"),
            preco_venda=Decimal("6.50"),
            estoque=Decimal("10"),
        )
        self.banana = Produto.objects.create(
            nome="Banana",
            preco_custo=Decimal("5.00"),
            preco_venda=Decimal("8.00"),
            estoque=Decimal("5"),
        )

    def test_venda_baixa_o_estoque_de_todos_os_itens(self):
        registrar_venda(
            self.usuario,
            "pix",
            [(self.arroz.pk, Decimal("2")), (self.banana.pk, Decimal("1.5"))],
        )

        self.arroz.refresh_from_db()
        self.banana.refresh_from_db()
        self.assertEqual(self.arroz.estoque, Decimal("8"))
        self.assertEqual(self.banana.estoque, Decimal("3.5"))

    def test_total_da_venda(self):
        venda = registrar_venda(
            self.usuario,
            "dinheiro",
            [(self.arroz.pk, Decimal("2")), (self.banana.pk, Decimal("1.5"))],
        )

        # 2 x 6,50 + 1,5 x 8,00 = 13,00 + 12,00
        self.assertEqual(venda.total, Decimal("25.00"))

    def test_venda_por_peso_arredonda_o_subtotal_em_centavos(self):
        self.banana.preco_venda = Decimal("7.99")
        self.banana.save()

        venda = registrar_venda(self.usuario, "pix", [(self.banana.pk, Decimal("0.250"))])

        # 0,250 x 7,99 = 1,9975 -> 2,00
        self.assertEqual(venda.total, Decimal("2.00"))

    def test_preco_fica_gravado_no_item(self):
        venda = registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("1"))])

        self.arroz.preco_venda = Decimal("9.99")
        self.arroz.save()

        item = venda.itens.get()
        self.assertEqual(item.preco_unitario, Decimal("6.50"))
        self.assertEqual(venda.total, Decimal("6.50"))

    def test_estoque_insuficiente_nao_grava_nada(self):
        itens = [(self.arroz.pk, Decimal("2")), (self.banana.pk, Decimal("99"))]

        with self.assertRaises(EstoqueInsuficiente):
            registrar_venda(self.usuario, "pix", itens)

        self.arroz.refresh_from_db()
        self.banana.refresh_from_db()
        # o arroz era válido, mas a venda toda foi desfeita
        self.assertEqual(self.arroz.estoque, Decimal("10"))
        self.assertEqual(self.banana.estoque, Decimal("5"))
        self.assertEqual(Venda.objects.count(), 0)
        self.assertEqual(ItemVenda.objects.count(), 0)

    def test_pode_vender_exatamente_o_que_resta_em_estoque(self):
        registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("10"))])

        self.arroz.refresh_from_db()
        self.assertEqual(self.arroz.estoque, Decimal("0"))
class FiadoTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("caixa", password="senha123")
        self.arroz = Produto.objects.create(
            nome="Arroz",
            preco_custo=Decimal("6.00"),
            preco_venda=Decimal("10.00"),
            estoque=Decimal("100"),
        )
        self.cliente = Cliente.objects.create(
            nome="Dona Maria", limite_credito=Decimal("50.00")
        )

    def vender_fiado(self, quantidade):
        return registrar_venda(
            self.usuario,
            "fiado",
            [(self.arroz.pk, Decimal(quantidade))],
            cliente=self.cliente,
        )

    def test_fiado_exige_cliente(self):
        with self.assertRaises(FiadoInvalido):
            registrar_venda(self.usuario, "fiado", [(self.arroz.pk, Decimal("1"))])

        self.assertEqual(Venda.objects.count(), 0)

    def test_fiado_dentro_do_limite_aumenta_o_saldo(self):
        self.vender_fiado("3")

        self.assertEqual(self.cliente.saldo_devedor, Decimal("30.00"))

    def test_fiado_acima_do_limite_e_recusado_e_desfeito(self):
        self.vender_fiado("4")  # deve R$ 40

        with self.assertRaises(LimiteExcedido):
            self.vender_fiado("2")  # iria a R$ 60, limite é R$ 50

        self.arroz.refresh_from_db()
        self.assertEqual(self.arroz.estoque, Decimal("96"))
        self.assertEqual(self.cliente.saldo_devedor, Decimal("40.00"))
        self.assertEqual(Venda.objects.count(), 1)

    def test_pagamento_reduz_o_saldo_e_libera_credito(self):
        self.vender_fiado("4")  # deve R$ 40
        PagamentoFiado.objects.create(cliente=self.cliente, valor=Decimal("30.00"))

        self.assertEqual(self.cliente.saldo_devedor, Decimal("10.00"))

        self.vender_fiado("4")  # R$ 10 + R$ 40 = R$ 50, exatamente o limite
        self.assertEqual(self.cliente.saldo_devedor, Decimal("50.00"))

    def test_venda_a_vista_nao_entra_na_divida(self):
        registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("3"))])

        self.assertEqual(self.cliente.saldo_devedor, Decimal("0"))
        
class PagamentoFormTests(TestCase):
    def test_fiado_sem_cliente_e_invalido(self):
        form = PagamentoForm({"forma_pagamento": "fiado"})

        self.assertFalse(form.is_valid())
        self.assertIn("cliente", form.errors)

    def test_pix_nao_exige_cliente(self):
        form = PagamentoForm({"forma_pagamento": "pix"})

        self.assertTrue(form.is_valid())
        
class AcessoTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user("ana", password="senha123")

    def test_caixa_exige_login(self):
        resposta = self.client.get("/caixa/")

        self.assertRedirects(resposta, "/login/?next=/caixa/")

    def test_login_leva_ao_caixa(self):
        resposta = self.client.post(
            "/login/", {"username": "ana", "password": "senha123"}
        )

        self.assertRedirects(resposta, "/caixa/")

    def test_senha_errada_nao_entra(self):
        resposta = self.client.post(
            "/login/", {"username": "ana", "password": "errada"}
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.client.get("/caixa/").status_code, 302)

    def test_atendente_nao_acessa_o_admin(self):
        self.client.login(username="ana", password="senha123")

        resposta = self.client.get("/admin/")

        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/admin/login/", resposta.url)

class PainelTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("dono", password="senha123")
        self.arroz = Produto.objects.create(
            nome="Arroz",
            preco_custo=Decimal("6.00"),
            preco_venda=Decimal("10.00"),
            estoque=Decimal("100"),
            estoque_minimo=Decimal("5"),
        )

    def test_resumo_soma_vendas_e_lucro(self):
        registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("2"))])
        registrar_venda(self.usuario, "dinheiro", [(self.arroz.pk, Decimal("1"))])

        resumo = resumo_do_dia(timezone.localdate())

        self.assertEqual(resumo["quantidade"], 2)
        self.assertEqual(resumo["total"], Decimal("30.00"))  # 20 + 10
        self.assertEqual(resumo["lucro"], Decimal("12.00"))  # 30 - (12 + 6)

    def test_resumo_separa_por_forma_de_pagamento(self):
        registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("2"))])
        registrar_venda(self.usuario, "dinheiro", [(self.arroz.pk, Decimal("1"))])

        formas = {f["codigo"]: f for f in resumo_do_dia(timezone.localdate())["por_forma"]}

        self.assertEqual(formas["pix"]["total"], Decimal("20.00"))
        self.assertEqual(formas["dinheiro"]["quantidade"], 1)
        self.assertEqual(formas["cartao"]["quantidade"], 0)

    def test_custo_fica_gravado_no_item(self):
        venda = registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("1"))])

        self.arroz.preco_custo = Decimal("9.00")
        self.arroz.save()

        self.assertEqual(venda.itens.get().custo_unitario, Decimal("6.00"))
        self.assertEqual(venda.custo, Decimal("6.00"))

    def test_vendas_de_outro_dia_nao_entram_no_resumo_de_hoje(self):
        registrar_venda(self.usuario, "pix", [(self.arroz.pk, Decimal("1"))])
        Venda.objects.update(data=timezone.now() - timedelta(days=1))

        self.assertEqual(resumo_do_dia(timezone.localdate())["quantidade"], 0)

    def test_estoque_baixo_inclui_o_que_esta_no_minimo(self):
        self.arroz.estoque = Decimal("5")  # igual ao mínimo
        self.arroz.save()
        Produto.objects.create(
            nome="Leite",
            preco_custo=Decimal("4.00"),
            preco_venda=Decimal("6.00"),
            estoque=Decimal("50"),
            estoque_minimo=Decimal("5"),
        )

        nomes = list(produtos_com_estoque_baixo().values_list("nome", flat=True))

        self.assertEqual(nomes, ["Arroz"])

    def test_total_a_receber_desconta_os_pagamentos(self):
        cliente = Cliente.objects.create(nome="Dona Maria", limite_credito=Decimal("100"))
        registrar_venda(
            self.usuario, "fiado", [(self.arroz.pk, Decimal("3"))], cliente=cliente
        )
        PagamentoFiado.objects.create(cliente=cliente, valor=Decimal("10.00"))

        self.assertEqual(total_a_receber(), Decimal("20.00"))

    def test_painel_exige_login(self):
        resposta = self.client.get("/painel/")

        self.assertRedirects(resposta, "/login/?next=/painel/")

    def test_painel_abre_para_o_dono(self):
        Group.objects.get(name="Dono").user_set.add(self.usuario)
        self.client.login(username="dono", password="senha123")

        self.assertEqual(self.client.get("/painel/").status_code, 200)

        

class PermissoesTests(TestCase):
    URLS_DO_DONO = ["/painel/", "/clientes/", "/clientes/pagamento/"]

    def setUp(self):
        User = get_user_model()
        self.atendente = User.objects.create_user("ana", password="senha123")
        self.dono = User.objects.create_user("jose", password="senha123")
        Group.objects.get(name="Dono").user_set.add(self.dono)
        User.objects.create_superuser("admin", password="senha123")

    def test_visitante_vai_para_o_login(self):
        for url in self.URLS_DO_DONO:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"/login/?next={url}")

    def test_atendente_recebe_acesso_negado(self):
        self.client.login(username="ana", password="senha123")

        for url in self.URLS_DO_DONO:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_dono_acessa_as_telas(self):
        self.client.login(username="jose", password="senha123")

        for url in self.URLS_DO_DONO:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_superusuario_acessa_as_telas(self):
        self.client.login(username="admin", password="senha123")

        for url in self.URLS_DO_DONO:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_atendente_usa_o_caixa_sem_ver_links_do_dono(self):
        self.client.login(username="ana", password="senha123")

        resposta = self.client.get("/caixa/")

        self.assertEqual(resposta.status_code, 200)
        self.assertNotContains(resposta, "/painel/")
        self.assertNotContains(resposta, "/clientes/")

    def test_dono_ve_os_links_no_caixa(self):
        self.client.login(username="jose", password="senha123")

        resposta = self.client.get("/caixa/")

        self.assertContains(resposta, "/painel/")
        self.assertContains(resposta, "/clientes/")