from __future__ import annotations

import os
import random
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import pandas as pd
from faker import Faker


# ============================================================
# CONFIGURAÇÕES
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "dados"

SEED = int(os.getenv("DATA_SEED", "20260701"))
START_DATE = date.fromisoformat(os.getenv("DATA_START", "2026-07-01"))
DAYS = int(os.getenv("DATA_DAYS", "90"))
TOTAL_ORDERS = max(5000, int(os.getenv("DATA_TOTAL_ORDERS", "5400")))

CLIENT_COUNT = 500
PRODUCT_COUNT = 100
SELLER_COUNT = 10

fake = Faker("pt_BR")
fake.seed_instance(SEED)
random.seed(SEED)

MONEY = Decimal("0.01")


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def money(value: Decimal | int | float | str) -> Decimal:
    """Arredonda valores monetários para duas casas decimais."""
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)


def decimal_text(value: Decimal | int | float | str) -> str:
    """Converte um número para texto decimal com duas casas."""
    return f"{money(value):.2f}"


def digits_only(value: str) -> str:
    """Remove pontuação de CPF, CNPJ e telefone."""
    return re.sub(r"\D", "", value)


def add_months(value: date, months: int) -> date:
    """Adiciona meses preservando o dia sempre que possível."""
    target_month = value.month - 1 + months
    year = value.year + target_month // 12
    month = target_month % 12 + 1

    days_in_month = [
        31,
        29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ]

    day = min(value.day, days_in_month[month - 1])
    return date(year, month, day)


def split_amount(total: Decimal, installments: int) -> list[Decimal]:
    """Divide o total em parcelas e ajusta os centavos na última."""
    total = money(total)
    base = (total / installments).quantize(MONEY, rounding=ROUND_DOWN)
    values = [base for _ in range(installments)]
    values[-1] = money(total - sum(values[:-1], Decimal("0.00")))
    return values


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    """Salva um DataFrame no padrão utilizado pelo projeto."""
    frame.to_csv(
        path,
        index=False,
        encoding="utf-8-sig",
        sep=",",
        na_rep="",
    )


def clean_previous_files() -> int:
    """Remove todos os CSVs anteriores da pasta dados."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    removed = 0
    for file_path in DATA_DIR.glob("*.csv"):
        file_path.unlink()
        removed += 1

    return removed


def distribute_orders(total: int, days: int) -> list[int]:
    """Distribui os pedidos entre os dias de maneira equilibrada."""
    base = total // days
    remainder = total % days
    distribution = [base] * days

    for index in range(remainder):
        distribution[index] += 1

    random.shuffle(distribution)
    return distribution


# ============================================================
# CADASTROS
# ============================================================

LOCATIONS = [
    ("Alagoinhas", "BA"),
    ("Araçás", "BA"),
    ("Aramari", "BA"),
    ("Catu", "BA"),
    ("Entre Rios", "BA"),
    ("Esplanada", "BA"),
    ("Feira de Santana", "BA"),
    ("Inhambupe", "BA"),
    ("Irará", "BA"),
    ("Pojuca", "BA"),
    ("Salvador", "BA"),
    ("Serrinha", "BA"),
    ("Aracaju", "SE"),
    ("Maceió", "AL"),
    ("Recife", "PE"),
    ("Petrolina", "PE"),
]

PRODUCT_CATALOG = {
    "Fertilizantes": [
        "Fertilizante NPK 10-10-10",
        "Fertilizante NPK 20-05-20",
        "Ureia Agrícola",
        "Fosfato Natural",
        "Adubo Orgânico",
    ],
    "Sementes": [
        "Semente de Milho Híbrido",
        "Semente de Feijão Carioca",
        "Semente de Capim Mombaça",
        "Semente de Tomate",
        "Semente de Alface",
    ],
    "Defensivos": [
        "Herbicida Glifosato",
        "Herbicida Seletivo",
        "Inseticida Agrícola",
        "Fungicida Sistêmico",
        "Óleo Mineral Agrícola",
    ],
    "Irrigação": [
        "Mangueira para Irrigação",
        "Mangueira Gotejadora",
        "Aspersor Rotativo",
        "Conector para Mangueira",
        "Filtro de Disco",
    ],
    "Ferramentas": [
        "Enxada Larga",
        "Facão para Mato",
        "Pá Quadrada",
        "Carrinho de Mão",
        "Tesoura de Poda",
    ],
    "Nutrição Animal": [
        "Ração para Bovinos",
        "Ração para Aves",
        "Sal Mineral Bovino",
        "Suplemento para Equinos",
        "Núcleo para Suínos",
    ],
    "EPIs": [
        "Luva de Raspa",
        "Bota de PVC",
        "Máscara Respiratória",
        "Óculos de Proteção",
        "Avental Impermeável",
    ],
    "Equipamentos": [
        "Pulverizador Costal",
        "Pulverizador Manual",
        "Roçadeira a Gasolina",
        "Bomba Submersa",
        "Balança Digital",
    ],
    "Cercas": [
        "Arame Farpado",
        "Arame Liso Galvanizado",
        "Mourão Tratado",
        "Grampo para Cerca",
        "Tela Soldada",
    ],
    "Saúde Animal": [
        "Vacina Veterinária",
        "Vermífugo Bovino",
        "Antisséptico Veterinário",
        "Seringa Veterinária",
        "Brinco de Identificação",
    ],
}

PACKAGE_OPTIONS = [
    ("1 KG", "UN"),
    ("5 KG", "UN"),
    ("10 KG", "SC"),
    ("20 KG", "SC"),
    ("25 KG", "SC"),
    ("50 KG", "SC"),
    ("1 LITRO", "UN"),
    ("5 LITROS", "GL"),
    ("100 METROS", "RL"),
    ("CAIXA", "CX"),
]


def generate_clients() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    for client_id in range(1, CLIENT_COUNT + 1):
        legal_entity = random.random() < 0.35
        city, state = random.choice(LOCATIONS)

        if legal_entity:
            name = fake.company()
            document = digits_only(fake.cnpj())
            person_type = "JURIDICA"
        else:
            name = fake.name()
            document = digits_only(fake.cpf())
            person_type = "FISICA"

        registration_date = fake.date_between_dates(
            date_start=date(2022, 1, 1),
            date_end=START_DATE,
        )

        rows.append(
            {
                "cliente_id": client_id,
                "nome": name,
                "cpf_cnpj": document,
                "tipo_pessoa": person_type,
                "cidade": city,
                "estado": state,
                "data_cadastro": registration_date.isoformat(),
                "situacao": random.choices(
                    ["ATIVO", "INATIVO"],
                    weights=[88, 12],
                    k=1,
                )[0],
            }
        )

    frame = pd.DataFrame(rows)

    # Erros intencionais:
    # - um cliente totalmente duplicado;
    # - dois documentos vazios.
    frame.iloc[-1] = frame.iloc[0].copy()
    frame.loc[frame.index[24], "cpf_cnpj"] = ""
    frame.loc[frame.index[311], "cpf_cnpj"] = ""

    return frame


def generate_products() -> pd.DataFrame:
    suppliers = [fake.company() for _ in range(18)]
    catalog_entries: list[tuple[str, str]] = []

    for category, descriptions in PRODUCT_CATALOG.items():
        for description in descriptions:
            catalog_entries.append((category, description))

    rows: list[dict[str, Any]] = []

    for offset in range(PRODUCT_COUNT):
        product_id = 101 + offset
        category, base_description = catalog_entries[offset % len(catalog_entries)]
        package, unit = PACKAGE_OPTIONS[(offset // len(catalog_entries) + offset) % len(PACKAGE_OPTIONS)]

        cost = money(random.uniform(4.0, 850.0))
        margin = Decimal(str(random.uniform(1.20, 1.85)))
        sale_price = money(cost * margin)

        rows.append(
            {
                "produto_id": product_id,
                "descricao": f"{base_description} {package}",
                "categoria": category,
                "fornecedor": random.choice(suppliers),
                "unidade": unit,
                "preco_custo": decimal_text(cost),
                "preco_venda": decimal_text(sale_price),
                "estoque_minimo": decimal_text(random.randint(5, 60)),
                "situacao": random.choices(
                    ["ATIVO", "INATIVO"],
                    weights=[94, 6],
                    k=1,
                )[0],
            }
        )

    return pd.DataFrame(rows)


def generate_sellers() -> pd.DataFrame:
    teams = [
        "Comercial Norte",
        "Comercial Sul",
        "Comercial Litoral",
        "Comercial Metropolitana",
    ]

    rows: list[dict[str, Any]] = []

    for seller_id in range(1, SELLER_COUNT + 1):
        city, _ = random.choice(LOCATIONS)

        rows.append(
            {
                "vendedor_id": seller_id,
                "nome": fake.name(),
                "equipe": random.choice(teams),
                "cidade_base": city,
                "data_admissao": fake.date_between_dates(
                    date_start=date(2019, 1, 1),
                    date_end=START_DATE,
                ).isoformat(),
                "percentual_comissao": decimal_text(
                    random.choice([1.0, 1.5, 1.75, 2.0, 2.5])
                ),
                "situacao": random.choices(
                    ["ATIVO", "INATIVO"],
                    weights=[90, 10],
                    k=1,
                )[0],
            }
        )

    return pd.DataFrame(rows)


# ============================================================
# PEDIDOS, ITENS E PAGAMENTOS
# ============================================================

def choose_installments(payment_method: str) -> int:
    if payment_method in {"PIX", "DINHEIRO", "TRANSFERENCIA"}:
        return 1
    if payment_method == "BOLETO":
        return random.randint(1, 4)
    return random.randint(1, 6)


def build_payment_rows(
    order: dict[str, Any],
    payment_id_start: int,
) -> tuple[list[dict[str, Any]], int]:
    order_date = date.fromisoformat(order["data_pedido"])
    installments = int(order["quantidade_parcelas"])
    total = money(order["valor_total"])
    installment_values = split_amount(total, installments)

    method = order["forma_pagamento"]
    order_status = order["status"]

    if method in {"PIX", "DINHEIRO", "TRANSFERENCIA"}:
        first_due_date = order_date
    elif method == "BOLETO":
        first_due_date = order_date + timedelta(days=15)
    else:
        first_due_date = order_date + timedelta(days=30)

    rows: list[dict[str, Any]] = []
    next_payment_id = payment_id_start

    for installment_number, installment_value in enumerate(
        installment_values,
        start=1,
    ):
        due_date = add_months(first_due_date, installment_number - 1)
        payment_date: str | None = None
        paid_value: str | None = None

        if order_status in {"CANCELADO", "DEVOLVIDO"}:
            payment_status = "CANCELADO"
        elif method in {"PIX", "DINHEIRO", "TRANSFERENCIA"}:
            payment_status = "PAGO"
            payment_date = order_date.isoformat()
            paid_value = decimal_text(installment_value)
        else:
            payment_status = random.choices(
                ["PAGO", "PENDENTE", "PARCIAL"],
                weights=[58, 36, 6],
                k=1,
            )[0]

            if payment_status == "PAGO":
                payment_day = min(
                    due_date,
                    order_date + timedelta(days=random.randint(0, 25)),
                )
                payment_date = payment_day.isoformat()
                paid_value = decimal_text(installment_value)

            elif payment_status == "PARCIAL":
                payment_date = order_date.isoformat()
                paid_value = decimal_text(
                    installment_value * Decimal(
                        str(random.choice([0.25, 0.50, 0.75]))
                    )
                )

        rows.append(
            {
                "pagamento_id": next_payment_id,
                "pedido_id": order["pedido_id"],
                "numero_parcela": installment_number,
                "data_vencimento": due_date.isoformat(),
                "data_pagamento": payment_date,
                "valor_parcela": decimal_text(installment_value),
                "valor_pago": paid_value,
                "forma_pagamento": method,
                "status": payment_status,
            }
        )

        next_payment_id += 1

    return rows, next_payment_id


def generate_orders_items_payments(
    clients: pd.DataFrame,
    products: pd.DataFrame,
    sellers: pd.DataFrame,
) -> tuple[
    dict[date, pd.DataFrame],
    dict[date, pd.DataFrame],
    dict[date, pd.DataFrame],
    dict[date, dict[int, Decimal]],
]:
    client_ids = sorted(set(int(value) for value in clients["cliente_id"]))
    seller_ids = sorted(set(int(value) for value in sellers["vendedor_id"]))

    product_records = products.to_dict("records")
    product_by_id = {
        int(product["produto_id"]): product
        for product in product_records
    }

    order_distribution = distribute_orders(TOTAL_ORDERS, DAYS)

    daily_orders: dict[date, pd.DataFrame] = {}
    daily_items: dict[date, pd.DataFrame] = {}
    daily_payments: dict[date, pd.DataFrame] = {}
    daily_sales_by_product: dict[date, dict[int, Decimal]] = {}

    next_order_id = 100001
    next_payment_id = 900001

    statuses = ["ABERTO", "FATURADO", "CANCELADO", "DEVOLVIDO"]
    payment_methods = ["PIX", "DINHEIRO", "BOLETO", "CARTAO", "TRANSFERENCIA"]

    for day_offset, order_count in enumerate(order_distribution):
        order_date = START_DATE + timedelta(days=day_offset)

        order_rows: list[dict[str, Any]] = []
        item_rows: list[dict[str, Any]] = []
        payment_rows: list[dict[str, Any]] = []
        sales_by_product: defaultdict[int, Decimal] = defaultdict(
            lambda: Decimal("0.00")
        )

        for _ in range(order_count):
            order_id = next_order_id
            next_order_id += 1

            client_id = random.choice(client_ids)
            seller_id = random.choice(seller_ids)
            status = random.choices(
                statuses,
                weights=[18, 70, 8, 4],
                k=1,
            )[0]
            payment_method = random.choices(
                payment_methods,
                weights=[28, 8, 24, 32, 8],
                k=1,
            )[0]
            installments = choose_installments(payment_method)

            item_count = random.randint(1, 5)
            selected_products = random.sample(product_records, item_count)

            order_gross = Decimal("0.00")
            order_discount = Decimal("0.00")

            for sequence, product in enumerate(selected_products, start=1):
                product_id = int(product["produto_id"])
                quantity = Decimal(str(random.randint(1, 8)))
                base_price = money(product["preco_venda"])

                price_factor = Decimal(
                    str(random.choice([0.95, 0.98, 1.00, 1.00, 1.03]))
                )
                unit_price = money(base_price * price_factor)
                gross_value = money(quantity * unit_price)

                discount_rate = Decimal(
                    str(random.choice([0, 0, 0, 0.02, 0.05, 0.10]))
                )
                item_discount = money(gross_value * discount_rate)
                net_value = money(gross_value - item_discount)

                item_rows.append(
                    {
                        "pedido_id": order_id,
                        "sequencia": sequence,
                        "produto_id": product_id,
                        "quantidade": decimal_text(quantity),
                        "valor_unitario": decimal_text(unit_price),
                        "valor_bruto": decimal_text(gross_value),
                        "valor_desconto": decimal_text(item_discount),
                        "valor_liquido": decimal_text(net_value),
                        "custo_unitario": product["preco_custo"],
                    }
                )

                order_gross += gross_value
                order_discount += item_discount

                if status in {"ABERTO", "FATURADO"}:
                    sales_by_product[product_id] += quantity

            freight = money(
                random.choice([0, 0, 0, 12.50, 18.00, 25.00, 35.00, 48.50])
            )
            total = money(order_gross - order_discount + freight)

            order = {
                "pedido_id": order_id,
                "cliente_id": client_id,
                "vendedor_id": seller_id,
                "data_pedido": order_date.isoformat(),
                "status": status,
                "forma_pagamento": payment_method,
                "quantidade_parcelas": installments,
                "valor_produtos": decimal_text(order_gross),
                "valor_desconto": decimal_text(order_discount),
                "valor_frete": decimal_text(freight),
                "valor_total": decimal_text(total),
            }

            order_rows.append(order)

            generated_payments, next_payment_id = build_payment_rows(
                order,
                next_payment_id,
            )
            payment_rows.extend(generated_payments)

        daily_orders[order_date] = pd.DataFrame(order_rows)
        daily_items[order_date] = pd.DataFrame(item_rows)
        daily_payments[order_date] = pd.DataFrame(payment_rows)
        daily_sales_by_product[order_date] = dict(sales_by_product)

    inject_transaction_errors(
        daily_orders=daily_orders,
        daily_items=daily_items,
        daily_payments=daily_payments,
        product_by_id=product_by_id,
    )

    return (
        daily_orders,
        daily_items,
        daily_payments,
        daily_sales_by_product,
    )


def inject_transaction_errors(
    daily_orders: dict[date, pd.DataFrame],
    daily_items: dict[date, pd.DataFrame],
    daily_payments: dict[date, pd.DataFrame],
    product_by_id: dict[int, dict[str, Any]],
) -> None:
    """Insere os problemas obrigatórios em dias diferentes."""

    dates = sorted(daily_orders)
    invalid_date_day = dates[5]
    repeated_order_day = dates[17]
    missing_product_day = dates[28]
    negative_quantity_day = dates[41]
    orphan_payment_day = dates[57]
    wrong_total_day = dates[73]

    # Data inválida em um pedido.
    daily_orders[invalid_date_day].loc[
        daily_orders[invalid_date_day].index[0],
        "data_pedido",
    ] = "2026-02-30"

    # Pedido repetido: duplica uma linha sem criar novos itens ou pagamentos.
    repeated_row = daily_orders[repeated_order_day].iloc[[0]].copy()
    daily_orders[repeated_order_day] = pd.concat(
        [daily_orders[repeated_order_day], repeated_row],
        ignore_index=True,
    )

    # Produto inexistente em um item.
    daily_items[missing_product_day].loc[
        daily_items[missing_product_day].index[0],
        "produto_id",
    ] = 999999

    # Quantidade negativa sem recalcular os valores monetários.
    daily_items[negative_quantity_day].loc[
        daily_items[negative_quantity_day].index[1],
        "quantidade",
    ] = "-3.00"

    # Pagamento sem pedido.
    payments = daily_payments[orphan_payment_day]
    new_payment_id = int(payments["pagamento_id"].max()) + 1

    orphan_row = pd.DataFrame(
        [
            {
                "pagamento_id": new_payment_id,
                "pedido_id": 99999999,
                "numero_parcela": 1,
                "data_vencimento": orphan_payment_day.isoformat(),
                "data_pagamento": None,
                "valor_parcela": "250.00",
                "valor_pago": None,
                "forma_pagamento": "BOLETO",
                "status": "PENDENTE",
            }
        ]
    )

    daily_payments[orphan_payment_day] = pd.concat(
        [payments, orphan_row],
        ignore_index=True,
    )

    # Total do pedido diferente da soma dos itens e frete.
    target_index = daily_orders[wrong_total_day].index[0]
    original_total = money(
        daily_orders[wrong_total_day].loc[target_index, "valor_total"]
    )
    daily_orders[wrong_total_day].loc[
        target_index,
        "valor_total",
    ] = decimal_text(original_total + Decimal("37.41"))


# ============================================================
# ESTOQUE
# ============================================================

STOCK_LOCATIONS = [
    (1, "DEPOSITO CENTRAL"),
    (2, "LOJA ALAGOINHAS"),
]


def generate_daily_stock(
    products: pd.DataFrame,
    daily_sales_by_product: dict[date, dict[int, Decimal]],
) -> dict[date, pd.DataFrame]:
    product_records = products.to_dict("records")

    stock_state: dict[tuple[int, int], Decimal] = {}

    for product in product_records:
        product_id = int(product["produto_id"])

        for location_id, _ in STOCK_LOCATIONS:
            initial_quantity = Decimal(str(random.randint(80, 500)))
            stock_state[(product_id, location_id)] = initial_quantity

    daily_stock: dict[date, pd.DataFrame] = {}

    for stock_date in sorted(daily_sales_by_product):
        rows: list[dict[str, Any]] = []
        sales = daily_sales_by_product[stock_date]

        for product in product_records:
            product_id = int(product["produto_id"])
            daily_sold = sales.get(product_id, Decimal("0.00"))

            for location_id, location_description in STOCK_LOCATIONS:
                key = (product_id, location_id)
                current_total = stock_state[key]

                location_share = (
                    Decimal("0.65")
                    if location_id == 1
                    else Decimal("0.35")
                )
                sold_here = money(daily_sold * location_share)

                restock = Decimal("0.00")
                if current_total < Decimal("60") or random.random() < 0.08:
                    restock = Decimal(str(random.randint(40, 180)))

                physical_total = max(
                    Decimal("0.00"),
                    money(current_total + restock - sold_here),
                )

                reserved = min(
                    physical_total,
                    Decimal(str(random.randint(0, 15))),
                )
                available = money(physical_total - reserved)

                cost = money(product["preco_custo"])
                cost_factor = Decimal(
                    str(random.choice([0.98, 0.99, 1.00, 1.01, 1.02]))
                )
                average_cost = money(cost * cost_factor)

                rows.append(
                    {
                        "produto_id": product_id,
                        "data_estoque": stock_date.isoformat(),
                        "local_id": location_id,
                        "local_descricao": location_description,
                        "quantidade_disponivel": decimal_text(available),
                        "quantidade_reservada": decimal_text(reserved),
                        "quantidade_total": decimal_text(physical_total),
                        "custo_medio": decimal_text(average_cost),
                    }
                )

                stock_state[key] = physical_total

        daily_stock[stock_date] = pd.DataFrame(rows)

    return daily_stock


# ============================================================
# GRAVAÇÃO E RESUMO
# ============================================================

def save_generated_data(
    clients: pd.DataFrame,
    products: pd.DataFrame,
    sellers: pd.DataFrame,
    daily_orders: dict[date, pd.DataFrame],
    daily_items: dict[date, pd.DataFrame],
    daily_payments: dict[date, pd.DataFrame],
    daily_stock: dict[date, pd.DataFrame],
) -> None:
    write_csv(clients, DATA_DIR / "clientes.csv")
    write_csv(products, DATA_DIR / "produtos.csv")
    write_csv(sellers, DATA_DIR / "vendedores.csv")

    for file_date in sorted(daily_orders):
        suffix = file_date.strftime("%Y%m%d")

        write_csv(
            daily_orders[file_date],
            DATA_DIR / f"pedidos_{suffix}.csv",
        )
        write_csv(
            daily_items[file_date],
            DATA_DIR / f"itens_pedido_{suffix}.csv",
        )
        write_csv(
            daily_payments[file_date],
            DATA_DIR / f"pagamentos_{suffix}.csv",
        )
        write_csv(
            daily_stock[file_date],
            DATA_DIR / f"estoque_{suffix}.csv",
        )


def print_summary(
    removed_files: int,
    clients: pd.DataFrame,
    products: pd.DataFrame,
    sellers: pd.DataFrame,
    daily_orders: dict[date, pd.DataFrame],
    daily_items: dict[date, pd.DataFrame],
    daily_payments: dict[date, pd.DataFrame],
    daily_stock: dict[date, pd.DataFrame],
) -> None:
    order_count = sum(len(frame) for frame in daily_orders.values())
    item_count = sum(len(frame) for frame in daily_items.values())
    payment_count = sum(len(frame) for frame in daily_payments.values())
    stock_count = sum(len(frame) for frame in daily_stock.values())
    generated_files = len(list(DATA_DIR.glob("*.csv")))

    print("=" * 62)
    print("GERAÇÃO DE DADOS CONCLUÍDA")
    print("=" * 62)
    print(f"Diretório: {DATA_DIR}")
    print(f"Arquivos CSV antigos removidos: {removed_files}")
    print(f"Arquivos CSV gerados: {generated_files}")
    print(f"Clientes: {len(clients)}")
    print(f"Produtos: {len(products)}")
    print(f"Vendedores: {len(sellers)}")
    print(f"Pedidos: {order_count}")
    print(f"Itens de pedido: {item_count}")
    print(f"Pagamentos/parcelas: {payment_count}")
    print(f"Posições de estoque: {stock_count}")
    print(f"Período: {START_DATE} a {START_DATE + timedelta(days=DAYS - 1)}")
    print()
    print("Problemas intencionais incluídos:")
    print("- clientes duplicados")
    print("- CPF ou CNPJ vazio")
    print("- produto inexistente em item")
    print("- quantidade negativa")
    print("- data inválida")
    print("- pedido repetido")
    print("- pagamento sem pedido")
    print("- valor total diferente da soma dos itens")
    print("=" * 62)


def main() -> None:
    if DAYS < 1:
        raise ValueError("DATA_DAYS deve ser maior que zero.")

    removed_files = clean_previous_files()

    clients = generate_clients()
    products = generate_products()
    sellers = generate_sellers()

    (
        daily_orders,
        daily_items,
        daily_payments,
        daily_sales_by_product,
    ) = generate_orders_items_payments(
        clients=clients,
        products=products,
        sellers=sellers,
    )

    daily_stock = generate_daily_stock(
        products=products,
        daily_sales_by_product=daily_sales_by_product,
    )

    save_generated_data(
        clients=clients,
        products=products,
        sellers=sellers,
        daily_orders=daily_orders,
        daily_items=daily_items,
        daily_payments=daily_payments,
        daily_stock=daily_stock,
    )

    print_summary(
        removed_files=removed_files,
        clients=clients,
        products=products,
        sellers=sellers,
        daily_orders=daily_orders,
        daily_items=daily_items,
        daily_payments=daily_payments,
        daily_stock=daily_stock,
    )


if __name__ == "__main__":
    main()
