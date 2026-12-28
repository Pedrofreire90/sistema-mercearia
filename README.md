# Sistema para mercearia

Sistema de vendas e controle de estoque para uma mercearia de bairro, feito em Django. Inclui caixa com carrinho, baixa automática de estoque, venda fiado com limite de crédito e um painel para o dono.

Projeto de portfólio, desenvolvido com foco em regras de negócio e testes.

![Testes](https://github.com/Pedrofreire90/sistema-mercearia/actions/workflows/testes.yml/badge.svg)

## Capturas de tela

| Caixa | Regra de estoque |
|---|---|
| ![Caixa](docs/capturas/caixa.png) | ![Erro de estoque](docs/capturas/caixa-erro.png) |

| Painel do dono | Clientes devendo |
|---|---|
| ![Painel](docs/capturas/painel.png) | ![Devedores](docs/capturas/devedores.png) |

## Funcionalidades

- **Caixa:** carrinho com vários produtos, venda por peso (3 casas decimais), pagamento em dinheiro, Pix, cartão ou fiado.
- **Estoque:** baixa automática a cada venda; venda recusada se faltar mercadoria.
- **Fiado:** limite de crédito por cliente, saldo devedor e registro de pagamentos (não aceita pagar mais do que se deve).
- **Painel do dono:** vendas do dia por forma de pagamento, lucro estimado, produtos com estoque baixo e total de fiado a receber.
- **Acesso por perfil:** o atendente usa só o caixa; painel, devedores e pagamentos são do dono.

## Tecnologias

Python 3.12, Django, SQLite (desenvolvimento).

## Como rodar

```bash
git clone https://github.com/Pedrofreire90/sistema-mercearia.git
cd sistema-mercearia
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`. Cadastre produtos e clientes em `/admin/`. Para criar um atendente, crie um usuário sem "Staff status". Para um dono que não seja superusuário, coloque-o no grupo **Dono**.

## Testes

```bash
python manage.py test
```

Os testes cobrem a baixa de estoque, o total e o arredondamento por peso, o limite do fiado, os pagamentos, o painel e as permissões.

## Decisões de projeto

- **Venda em uma transação.** Gravar a venda e baixar o estoque acontece dentro de `transaction.atomic`. Se qualquer item falhar, nada é gravado.
- **Regras em um só lugar.** Toda venda passa por `registrar_venda` (`vendas/services.py`). O admin só consulta vendas, porque gravar por ali ignoraria o estoque e o limite do fiado.
- **Preço e custo gravados no item.** O histórico e o lucro de vendas antigas não mudam quando o produto muda de preço.
- **Dinheiro com `Decimal`.** Nunca `float`, para não acumular erros de centavos.
- **Bloqueio de linhas.** `select_for_update` evita que duas vendas simultâneas vendam o mesmo estoque.
- **Permissões nas views.** Esconder um link é só conforto; a proteção real está no decorador `dono_required`, que devolve 403 ao atendente.
- **Fuso horário de São Paulo.** Para que o "dia" do painel feche à meia-noite local.

## Limitações conhecidas

- Não emite nota fiscal (NFC-e); em uso real, isso seria feito por um serviço de emissão.
- O lucro do painel é das vendas feitas, e inclui vendas fiado ainda não recebidas.
- Não há leitor de código de barras, balança nem impressora de cupom.
- O saldo do fiado é calculado a partir das vendas e dos pagamentos, o que é simples e correto, mas ficaria lento com muitos registros.

## Próximos passos

- Publicação online com usuário de demonstração.
- Relatórios por período e cadastro de fornecedores.
- Alerta de validade dos produtos.