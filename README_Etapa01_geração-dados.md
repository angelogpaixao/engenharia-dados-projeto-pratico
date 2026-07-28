# Etapa 1 — Geração Automatizada de Dados Fictícios

## 1. Visão geral

A Etapa 1 implementa a geração automatizada da massa de dados usada no projeto prático de Engenharia de Dados.

Antes desta etapa, os arquivos CSV eram produzidos manualmente. Agora, qualquer pessoa que clonar o repositório poderá apagar os dados existentes e recriar toda a massa fictícia executando um único comando:

```powershell
python src\generate_data.py
```

O gerador cria dados relacionados entre si para simular uma operação comercial com:

- cadastro de clientes;
- cadastro de produtos;
- cadastro de vendedores;
- pedidos diários;
- itens de pedidos;
- parcelas e pagamentos;
- posições diárias de estoque.

A massa também contém erros intencionais, permitindo praticar:

- ingestão de dados;
- validação;
- deduplicação;
- tratamento de valores nulos;
- integridade referencial;
- validação de datas;
- validação de cálculos;
- separação de registros válidos e inválidos;
- auditoria de qualidade dos dados.

---

## 2. Critérios de conclusão

A Etapa 1 é considerada concluída quando:

1. existe o arquivo `src/generate_data.py`;
2. as dependências estão declaradas no `requirements.txt`;
3. o script gera 500 clientes;
4. o script gera 100 produtos;
5. o script gera 10 vendedores;
6. o script gera arquivos para 90 dias;
7. são gerados pelo menos 5.000 pedidos;
8. cada pedido possui entre 1 e 5 itens;
9. existem pagamentos à vista e parcelados;
10. existem posições diárias de estoque;
11. os erros intencionais estão presentes;
12. os arquivos anteriores podem ser apagados e recriados com um único comando.

Com a configuração padrão, o script gera:

| Conjunto | Quantidade |
|---|---:|
| Clientes | 500 |
| Produtos | 100 |
| Vendedores | 10 |
| Dias processados | 90 |
| Pedidos | 5.401 |
| Itens de pedidos | 16.279 |
| Pagamentos e parcelas | 11.703 |
| Posições de estoque | 18.000 |
| Arquivos CSV | 363 |

O total de pedidos é 5.401 porque são produzidos 5.400 pedidos normais e uma linha de pedido é duplicada propositalmente.

---

## 3. Arquivos envolvidos

### 3.1 Script principal

```text
src/generate_data.py
```

Esse arquivo contém toda a lógica de geração, injeção de erros, limpeza dos dados anteriores e gravação dos CSVs.

### 3.2 Dependências

```text
requirements.txt
```

Conteúdo mínimo:

```text
Faker
pandas
psycopg[binary]
python-dotenv
SQLAlchemy
```

Para a geração dos dados, as bibliotecas diretamente utilizadas são:

| Biblioteca | Finalidade |
|---|---|
| `Faker` | Gerar nomes, empresas, CPFs, CNPJs e datas fictícias |
| `pandas` | Organizar os registros e gravar os arquivos CSV |
| `random` | Controlar escolhas, distribuições, quantidades e valores |

O módulo `random` pertence à biblioteca padrão do Python e não precisa ser instalado.

### 3.3 Diretório de saída

```text
dados/
```

Todos os arquivos `.csv` são gravados nessa pasta.

---

## 4. Estrutura esperada do projeto

```text
Engenharia de Dados/
├── .env
├── .env.example
├── .gitignore
├── compose.yaml
├── requirements.txt
├── README.md
│
├── dados/
│   └── .gitkeep
│
├── docs/
│   └── etapa-01-geracao-de-dados.md
│
├── sql/
│   ├── init/
│   │   └── 001_create_schemas.sql
│   └── 002_importar_csvs_raw.sql
│
└── src/
    ├── generate_data.py
    └── test_connection.py
```

A pasta `dados` pode permanecer vazia no repositório. Os arquivos são criados pelo gerador.

---

## 5. Preparação do ambiente

### 5.1 Acessar a raiz do projeto

```powershell
cd "C:\Users\angel\Desktop\Engenharia de Dados"
```

### 5.2 Ativar o ambiente virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

O terminal deverá apresentar algo semelhante a:

```text
(.venv) PS C:\Users\angel\Desktop\Engenharia de Dados>
```

### 5.3 Instalar as dependências

```powershell
python -m pip install -r requirements.txt
```

### 5.4 Verificar Faker e pandas

```powershell
python -m pip show Faker
python -m pip show pandas
```

Também é possível testar as importações:

```powershell
python -c "from faker import Faker; import pandas; print('Dependências disponíveis')"
```

---

## 6. Execução

Na raiz do projeto, execute:

```powershell
python src\generate_data.py
```

Não é necessário entrar na pasta `src`.

O script descobre a raiz do projeto usando:

```python
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "dados"
```

Isso faz com que a pasta de saída seja definida com base na localização do próprio script, e não no diretório atual do terminal.

---

## 7. Limpeza automática dos dados anteriores

Antes de criar a nova massa, o script remove todos os arquivos com extensão `.csv` existentes em:

```text
dados/
```

A lógica é:

```python
def clean_previous_files() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    removed = 0

    for file_path in DATA_DIR.glob("*.csv"):
        file_path.unlink()
        removed += 1

    return removed
```

### Consequência

A execução:

```powershell
python src\generate_data.py
```

realiza duas ações:

1. apaga os CSVs antigos;
2. gera uma nova massa completa.

### Atenção

Não coloque na pasta `dados` arquivos CSV que não possam ser recriados, pois eles também serão removidos.

O arquivo `.gitkeep` não é apagado porque não possui extensão `.csv`.

---

## 8. Configuração da geração

No início do script existem configurações globais:

```python
SEED = int(os.getenv("DATA_SEED", "20260701"))
START_DATE = date.fromisoformat(
    os.getenv("DATA_START", "2026-07-01")
)
DAYS = int(os.getenv("DATA_DAYS", "90"))
TOTAL_ORDERS = max(
    5000,
    int(os.getenv("DATA_TOTAL_ORDERS", "5400"))
)

CLIENT_COUNT = 500
PRODUCT_COUNT = 100
SELLER_COUNT = 10
```

### Valores padrão

| Configuração | Valor |
|---|---:|
| Semente | `20260701` |
| Data inicial | `2026-07-01` |
| Quantidade de dias | `90` |
| Pedidos normais | `5.400` |
| Clientes | `500` |
| Produtos | `100` |
| Vendedores | `10` |

O período padrão vai de:

```text
2026-07-01
```

até:

```text
2026-09-28
```

### Limite mínimo de pedidos

Mesmo que uma quantidade inferior a 5.000 seja informada, o script utiliza no mínimo 5.000:

```python
TOTAL_ORDERS = max(5000, valor_informado)
```

---

## 9. Personalização pelas variáveis do terminal

O script usa `os.getenv`, portanto lê variáveis disponíveis no processo do sistema operacional.

No PowerShell:

```powershell
$env:DATA_SEED = "20260701"
$env:DATA_START = "2026-07-01"
$env:DATA_DAYS = "90"
$env:DATA_TOTAL_ORDERS = "5400"

python src\generate_data.py
```

Esses valores permanecem definidos apenas na sessão atual do terminal.

Para remover:

```powershell
Remove-Item Env:DATA_SEED
Remove-Item Env:DATA_START
Remove-Item Env:DATA_DAYS
Remove-Item Env:DATA_TOTAL_ORDERS
```

Fechar o terminal também elimina essas variáveis da sessão.

### Observação sobre o `.env`

Na versão atual, o `generate_data.py` não chama `load_dotenv()`. Portanto, apenas adicionar `DATA_SEED`, `DATA_START`, `DATA_DAYS` e `DATA_TOTAL_ORDERS` ao `.env` não altera a geração automaticamente.

Para permitir a leitura direta do `.env`, pode-se adicionar:

```python
from dotenv import load_dotenv
```

E, depois da definição de `PROJECT_ROOT`:

```python
load_dotenv(PROJECT_ROOT / ".env")
```

Com essa melhoria, as configurações poderiam ser declaradas no `.env`. Para a execução padrão, essa alteração não é obrigatória.

---

## 10. Reprodutibilidade

O script utiliza uma semente fixa:

```python
SEED = 20260701
```

Ela é aplicada ao Faker e ao `random`:

```python
fake.seed_instance(SEED)
random.seed(SEED)
```

Com a mesma:

- versão do Python;
- versão do Faker;
- versão do pandas;
- semente;
- configuração;
- ordem de execução;

o resultado será reproduzível.

### Importância

A reprodução dos mesmos dados facilita:

- comparar transformações;
- repetir testes;
- validar regras;
- depurar problemas;
- verificar se uma alteração no pipeline mudou o resultado.

### Fixação de versões

Para aumentar a previsibilidade:

```powershell
python -m pip freeze > requirements.txt
```

Uma mudança de versão do Faker pode alterar os valores gerados mesmo com a mesma semente.

---

## 11. Padrão dos arquivos CSV

Os arquivos são gravados por:

```python
def write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(
        path,
        index=False,
        encoding="utf-8-sig",
        sep=",",
        na_rep="",
    )
```

### Configurações

| Configuração | Resultado |
|---|---|
| `index=False` | Não grava o índice interno do DataFrame |
| `encoding="utf-8-sig"` | Mantém acentos e facilita abertura no Excel |
| `sep=","` | Utiliza vírgula como delimitador |
| `na_rep=""` | Grava valores nulos como campos vazios |

Exemplo de campo nulo:

```csv
data_pagamento,valor_pago
,
```

---

## 12. Arquivos de cadastro

São criados três arquivos sem data no nome:

```text
clientes.csv
produtos.csv
vendedores.csv
```

### 12.1 Clientes

Quantidade:

```text
500 registros
```

Campos:

```text
cliente_id
nome
cpf_cnpj
tipo_pessoa
cidade
estado
data_cadastro
situacao
```

Aproximadamente 35% dos clientes são pessoas jurídicas.

Para pessoas físicas:

- nome gerado pelo Faker;
- CPF;
- tipo `FISICA`.

Para pessoas jurídicas:

- razão social gerada pelo Faker;
- CNPJ;
- tipo `JURIDICA`.

As cidades e estados são selecionados de uma lista pré-definida, concentrada principalmente no Nordeste.

A situação é escolhida com os pesos:

| Situação | Peso |
|---|---:|
| `ATIVO` | 88 |
| `INATIVO` | 12 |

### 12.2 Produtos

Quantidade:

```text
100 registros
```

Campos:

```text
produto_id
descricao
categoria
fornecedor
unidade
preco_custo
preco_venda
estoque_minimo
situacao
```

Os códigos começam em:

```text
101
```

e terminam em:

```text
200
```

Categorias utilizadas:

- Fertilizantes;
- Sementes;
- Defensivos;
- Irrigação;
- Ferramentas;
- Nutrição Animal;
- EPIs;
- Equipamentos;
- Cercas;
- Saúde Animal.

O preço de venda é calculado aplicando uma margem aleatória sobre o custo:

```python
sale_price = cost * margin
```

A margem varia aproximadamente entre:

```text
1,20 e 1,85
```

A situação utiliza os pesos:

| Situação | Peso |
|---|---:|
| `ATIVO` | 94 |
| `INATIVO` | 6 |

### 12.3 Vendedores

Quantidade:

```text
10 registros
```

Campos:

```text
vendedor_id
nome
equipe
cidade_base
data_admissao
percentual_comissao
situacao
```

Equipes:

- Comercial Norte;
- Comercial Sul;
- Comercial Litoral;
- Comercial Metropolitana.

Percentuais possíveis:

```text
1,00%
1,50%
1,75%
2,00%
2,50%
```

---

## 13. Arquivos diários

Para cada um dos 90 dias, o script cria:

```text
pedidos_YYYYMMDD.csv
itens_pedido_YYYYMMDD.csv
pagamentos_YYYYMMDD.csv
estoque_YYYYMMDD.csv
```

Exemplo para 1º de julho de 2026:

```text
pedidos_20260701.csv
itens_pedido_20260701.csv
pagamentos_20260701.csv
estoque_20260701.csv
```

Quantidade de arquivos:

```text
90 × 4 = 360 arquivos diários
```

Somando os três cadastros:

```text
360 + 3 = 363 arquivos CSV
```

---

## 14. Distribuição dos pedidos

Os 5.400 pedidos normais são distribuídos de maneira equilibrada entre os 90 dias.

Cálculo:

```text
5.400 ÷ 90 = 60 pedidos por dia
```

A função também suporta totais que não sejam divisíveis exatamente pela quantidade de dias:

```python
def distribute_orders(total: int, days: int) -> list[int]:
    base = total // days
    remainder = total % days
```

O restante é distribuído entre alguns dias e a lista é embaralhada.

Na configuração padrão, cada dia recebe 60 pedidos normais.

Um dos dias recebe uma linha duplicada propositalmente, resultando em 5.401 linhas de pedido no total.

---

## 15. Geração dos pedidos

Campos:

```text
pedido_id
cliente_id
vendedor_id
data_pedido
status
forma_pagamento
quantidade_parcelas
valor_produtos
valor_desconto
valor_frete
valor_total
```

Os códigos dos pedidos começam em:

```text
100001
```

### Status

| Status | Peso |
|---|---:|
| `ABERTO` | 18 |
| `FATURADO` | 70 |
| `CANCELADO` | 8 |
| `DEVOLVIDO` | 4 |

### Formas de pagamento

| Forma | Peso |
|---|---:|
| `PIX` | 28 |
| `DINHEIRO` | 8 |
| `BOLETO` | 24 |
| `CARTAO` | 32 |
| `TRANSFERENCIA` | 8 |

### Parcelamento

| Forma | Parcelas |
|---|---:|
| PIX | 1 |
| Dinheiro | 1 |
| Transferência | 1 |
| Boleto | 1 a 4 |
| Cartão | 1 a 6 |

---

## 16. Geração dos itens

Cada pedido possui entre:

```text
1 e 5 itens
```

Campos:

```text
pedido_id
sequencia
produto_id
quantidade
valor_unitario
valor_bruto
valor_desconto
valor_liquido
custo_unitario
```

### Escolha dos produtos

Os produtos são selecionados sem repetição dentro do mesmo pedido:

```python
random.sample(product_records, item_count)
```

### Quantidade

Nos registros normais:

```text
1 a 8 unidades
```

### Preço unitário

O preço do cadastro pode receber pequenas variações comerciais:

```text
95%
98%
100%
100%
103%
```

### Desconto

Percentuais possíveis:

```text
0%
0%
0%
2%
5%
10%
```

O valor zero aparece mais vezes para que nem todos os itens tenham desconto.

### Cálculos

```text
valor_bruto = quantidade × valor_unitario
```

```text
valor_liquido = valor_bruto - valor_desconto
```

---

## 17. Cálculo dos pedidos

Para cada pedido:

```text
valor_produtos = soma dos valores brutos dos itens
```

```text
valor_desconto = soma dos descontos dos itens
```

```text
valor_total =
valor_produtos
- valor_desconto
+ valor_frete
```

Valores possíveis para frete:

```text
0,00
12,50
18,00
25,00
35,00
48,50
```

O valor zero aparece com maior frequência.

---

## 18. Geração dos pagamentos

Campos:

```text
pagamento_id
pedido_id
numero_parcela
data_vencimento
data_pagamento
valor_parcela
valor_pago
forma_pagamento
status
```

Os códigos começam em:

```text
900001
```

### Divisão do valor

A função `split_amount()` divide o total pelo número de parcelas.

Os centavos restantes são ajustados na última parcela:

```python
values[-1] = total - sum(values[:-1])
```

Isso evita que a soma das parcelas normais seja diferente do total do pedido por arredondamento.

### Vencimentos

| Forma | Primeiro vencimento |
|---|---|
| PIX | Data do pedido |
| Dinheiro | Data do pedido |
| Transferência | Data do pedido |
| Boleto | 15 dias depois |
| Cartão | 30 dias depois |

As parcelas seguintes vencem mensalmente.

### Status das parcelas

Pedidos cancelados ou devolvidos:

```text
CANCELADO
```

PIX, dinheiro e transferência:

```text
PAGO
```

Boleto e cartão podem ser:

| Status | Peso |
|---|---:|
| `PAGO` | 58 |
| `PENDENTE` | 36 |
| `PARCIAL` | 6 |

### Campos vazios

Uma parcela pendente possui:

```text
data_pagamento vazio
valor_pago vazio
```

Esses valores são gravados como campos vazios no CSV.

---

## 19. Geração do estoque

São utilizados dois locais:

| Local ID | Descrição |
|---:|---|
| 1 | `DEPOSITO CENTRAL` |
| 2 | `LOJA ALAGOINHAS` |

Para cada dia:

```text
100 produtos × 2 locais = 200 posições
```

Em 90 dias:

```text
200 × 90 = 18.000 posições
```

Campos:

```text
produto_id
data_estoque
local_id
local_descricao
quantidade_disponivel
quantidade_reservada
quantidade_total
custo_medio
```

### Estoque inicial

Cada produto/local começa com uma quantidade aleatória entre:

```text
80 e 500
```

### Distribuição das vendas

As quantidades vendidas são distribuídas entre os locais:

| Local | Participação |
|---|---:|
| Depósito Central | 65% |
| Loja Alagoinhas | 35% |

Somente pedidos com status:

```text
ABERTO
FATURADO
```

participam da redução simulada do estoque.

### Reposição

Pode ocorrer reposição quando:

- o estoque está abaixo de 60 unidades; ou
- uma condição aleatória de aproximadamente 8% é atendida.

A reposição varia entre:

```text
40 e 180 unidades
```

### Cálculos

```text
quantidade_disponivel =
quantidade_total - quantidade_reservada
```

O custo médio recebe pequena variação sobre o custo do cadastro:

```text
98%
99%
100%
101%
102%
```

### Limitação da simulação

A posição de estoque foi criada para estudo e não representa um livro contábil completo de movimentações.

Ela não substitui uma tabela de entradas, saídas, transferências e ajustes. Essa evolução pode ser adicionada em uma etapa posterior.

---

## 20. Erros intencionais

A função:

```python
inject_transaction_errors()
```

insere problemas controlados em dias diferentes.

Isso permite identificar cada anomalia sem deixar toda a base inválida.

### 20.1 Cliente duplicado

No cadastro de clientes:

```python
frame.iloc[-1] = frame.iloc[0].copy()
```

Consequências:

- o arquivo continua com 500 linhas;
- o cliente `1` aparece duas vezes;
- o código `500` deixa de existir;
- existem 499 identificadores distintos.

### 20.2 CPF ou CNPJ vazio

São esvaziados os documentos das linhas correspondentes aos IDs:

```text
25
312
```

Com a semente padrão, esses registros continuam com nome e demais campos preenchidos.

### 20.3 Data inválida

Com a data inicial padrão, o erro é inserido em:

```text
pedidos_20260706.csv
```

Valor:

```text
2026-02-30
```

Esse valor possui formato semelhante a uma data ISO, mas não representa uma data válida.

Se `DATA_START` for alterada, o erro permanecerá no sexto dia do período, embora o nome do arquivo mude.

### 20.4 Pedido repetido

Com a configuração padrão:

```text
pedidos_20260718.csv
```

Uma linha de pedido é duplicada integralmente.

Consequências:

- o arquivo possui 61 linhas;
- um `pedido_id` aparece duas vezes;
- o total geral passa de 5.400 para 5.401 linhas.

### 20.5 Produto inexistente em um item

Com a configuração padrão:

```text
itens_pedido_20260729.csv
```

Um item recebe:

```text
produto_id = 999999
```

O cadastro de produtos contém somente os IDs de 101 a 200.

### 20.6 Quantidade negativa

Com a configuração padrão:

```text
itens_pedido_20260811.csv
```

Um item recebe:

```text
quantidade = -3.00
```

Os valores monetários originais do item não são recalculados.

Esse registro pode produzir duas validações:

- quantidade inválida;
- valor bruto incompatível com quantidade × preço unitário.

### 20.7 Pagamento sem pedido

Com a configuração padrão:

```text
pagamentos_20260827.csv
```

É adicionada uma parcela com:

```text
pedido_id = 99999999
```

Esse pedido não existe nos arquivos de pedidos.

A parcela possui:

```text
valor_parcela = 250.00
forma_pagamento = BOLETO
status = PENDENTE
```

### 20.8 Total diferente da soma dos itens

Com a configuração padrão:

```text
pedidos_20260912.csv
```

O valor total de um pedido recebe:

```text
+ 37.41
```

Portanto:

```text
valor_total !=
valor_produtos - valor_desconto + valor_frete
```

---

## 21. Localização padrão dos erros

A tabela abaixo considera:

```text
DATA_START=2026-07-01
DATA_SEED=20260701
```

| Erro | Arquivo padrão |
|---|---|
| Cliente duplicado | `clientes.csv` |
| CPF/CNPJ vazio | `clientes.csv` |
| Data inválida | `pedidos_20260706.csv` |
| Pedido repetido | `pedidos_20260718.csv` |
| Produto inexistente | `itens_pedido_20260729.csv` |
| Quantidade negativa | `itens_pedido_20260811.csv` |
| Pagamento sem pedido | `pagamentos_20260827.csv` |
| Total incorreto | `pedidos_20260912.csv` |

Alterar a data inicial desloca os arquivos diários que recebem os erros.

---

## 22. Fluxo interno do programa

O ponto de entrada é:

```python
if __name__ == "__main__":
    main()
```

A função `main()` executa:

```text
1. validar configurações
2. apagar CSVs antigos
3. gerar clientes
4. gerar produtos
5. gerar vendedores
6. gerar pedidos
7. gerar itens
8. gerar pagamentos
9. injetar erros transacionais
10. gerar posições de estoque
11. gravar os arquivos
12. exibir o resumo
```

Representação:

```text
main
  |
  +--> clean_previous_files
  |
  +--> generate_clients
  |
  +--> generate_products
  |
  +--> generate_sellers
  |
  +--> generate_orders_items_payments
  |       |
  |       +--> distribute_orders
  |       +--> choose_installments
  |       +--> build_payment_rows
  |       +--> inject_transaction_errors
  |
  +--> generate_daily_stock
  |
  +--> save_generated_data
  |
  +--> print_summary
```

---

## 23. Funções principais

| Função | Responsabilidade |
|---|---|
| `money()` | Arredondar valores monetários |
| `decimal_text()` | Formatar decimal com duas casas |
| `digits_only()` | Remover pontuação de CPF/CNPJ |
| `add_months()` | Calcular vencimentos mensais |
| `split_amount()` | Dividir o total em parcelas |
| `write_csv()` | Salvar DataFrames |
| `clean_previous_files()` | Excluir CSVs antigos |
| `distribute_orders()` | Distribuir pedidos pelos dias |
| `generate_clients()` | Gerar clientes |
| `generate_products()` | Gerar produtos |
| `generate_sellers()` | Gerar vendedores |
| `generate_orders_items_payments()` | Gerar transações |
| `build_payment_rows()` | Criar parcelas |
| `inject_transaction_errors()` | Inserir erros controlados |
| `generate_daily_stock()` | Criar posições de estoque |
| `save_generated_data()` | Gravar todos os arquivos |
| `print_summary()` | Mostrar o resultado |

---

## 24. Resultado esperado no terminal

```text
==============================================================
GERAÇÃO DE DADOS CONCLUÍDA
==============================================================
Diretório: ...\Engenharia de Dados\dados
Arquivos CSV antigos removidos: ...
Arquivos CSV gerados: 363
Clientes: 500
Produtos: 100
Vendedores: 10
Pedidos: 5401
Itens de pedido: 16279
Pagamentos/parcelas: 11703
Posições de estoque: 18000
Período: 2026-07-01 a 2026-09-28

Problemas intencionais incluídos:
- clientes duplicados
- CPF ou CNPJ vazio
- produto inexistente em item
- quantidade negativa
- data inválida
- pedido repetido
- pagamento sem pedido
- valor total diferente da soma dos itens
==============================================================
```

Esses valores correspondem à semente e às configurações padrão.

---

## 25. Conferência dos arquivos

### Contar os CSVs no PowerShell

```powershell
(Get-ChildItem dados -Filter *.csv).Count
```

Resultado esperado:

```text
363
```

### Mostrar os primeiros arquivos

```powershell
Get-ChildItem dados -Filter *.csv |
    Sort-Object Name |
    Select-Object -First 20
```

### Conferir os cadastros

```powershell
python -c "import pandas as pd; print(len(pd.read_csv('dados/clientes.csv')))"
python -c "import pandas as pd; print(len(pd.read_csv('dados/produtos.csv')))"
python -c "import pandas as pd; print(len(pd.read_csv('dados/vendedores.csv')))"
```

Resultados:

```text
500
100
10
```

### Contar pedidos em todos os dias

```powershell
python -c "from pathlib import Path; import pandas as pd; print(sum(len(pd.read_csv(p)) for p in Path('dados').glob('pedidos_*.csv')))"
```

Resultado esperado:

```text
5401
```

### Contar itens

```powershell
python -c "from pathlib import Path; import pandas as pd; print(sum(len(pd.read_csv(p)) for p in Path('dados').glob('itens_pedido_*.csv')))"
```

Resultado esperado:

```text
16279
```

### Contar pagamentos

```powershell
python -c "from pathlib import Path; import pandas as pd; print(sum(len(pd.read_csv(p)) for p in Path('dados').glob('pagamentos_*.csv')))"
```

Resultado esperado:

```text
11703
```

### Contar posições de estoque

```powershell
python -c "from pathlib import Path; import pandas as pd; print(sum(len(pd.read_csv(p)) for p in Path('dados').glob('estoque_*.csv')))"
```

Resultado esperado:

```text
18000
```

---

## 26. Validações rápidas dos erros

### Clientes duplicados

```powershell
python -c "import pandas as pd; d=pd.read_csv('dados/clientes.csv'); print(d[d.duplicated(keep=False)])"
```

### Documentos vazios

```powershell
python -c "import pandas as pd; d=pd.read_csv('dados/clientes.csv'); print(d[d['cpf_cnpj'].isna()][['cliente_id','nome']])"
```

### Produto inexistente

```powershell
python -c "import pandas as pd; d=pd.read_csv('dados/itens_pedido_20260729.csv'); print(d[d['produto_id']==999999])"
```

### Quantidade negativa

```powershell
python -c "import pandas as pd; d=pd.read_csv('dados/itens_pedido_20260811.csv'); print(d[d['quantidade']<0])"
```

### Pagamento sem pedido

```powershell
python -c "import pandas as pd; d=pd.read_csv('dados/pagamentos_20260827.csv'); print(d[d['pedido_id']==99999999])"
```

Essas verificações utilizam os nomes padrão. Se a data inicial for modificada, os erros diários aparecerão em outros arquivos.

---

## 27. Integração com a camada `raw`

A Etapa 1 apenas gera os arquivos.

A importação para o PostgreSQL é uma responsabilidade separada.

Como agora existem 90 arquivos de cada tipo, um script SQL fixo para apenas `20260701` não será suficiente para carregar todo o período.

A próxima evolução deverá:

1. localizar todos os arquivos compatíveis;
2. identificar a data pelo nome;
3. carregar os arquivos na ordem adequada;
4. registrar o arquivo processado;
5. impedir ou controlar recargas;
6. armazenar metadados de carga;
7. registrar falhas no schema `audit`.

Padrões que deverão ser processados:

```text
pedidos_*.csv
itens_pedido_*.csv
pagamentos_*.csv
estoque_*.csv
```

---

## 28. Versionamento no Git

Os arquivos gerados não precisam ser versionados.

Acrescente ao `.gitignore`:

```gitignore
# Dados fictícios gerados
dados/*.csv
```

Mantenha a pasta no repositório:

```powershell
New-Item -ItemType File -Force -Path dados\.gitkeep
```

### Arquivos que devem ser versionados

```text
src/generate_data.py
requirements.txt
dados/.gitkeep
docs/etapa-01-geracao-de-dados.md
.gitignore
```

### Arquivos que não precisam ser versionados

```text
dados/*.csv
```

### Commit sugerido

```powershell
git add src\generate_data.py
git add requirements.txt
git add dados\.gitkeep
git add docs\etapa-01-geracao-de-dados.md
git add .gitignore

git commit -m "feat: documenta geração automatizada de dados"
git push
```

---

## 29. Como outra pessoa reproduz a Etapa 1

Depois de clonar o projeto:

```powershell
git clone URL_DO_REPOSITORIO
cd engenharia-dados-projeto-pratico
```

Criar o ambiente:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instalar as dependências:

```powershell
python -m pip install -r requirements.txt
```

Gerar a massa:

```powershell
python src\generate_data.py
```

Não é necessário receber os 363 arquivos pelo GitHub.

---

## 30. Solução de problemas

### `ModuleNotFoundError: No module named 'faker'`

Causa:

- Faker não instalado no ambiente ativo.

Solução:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### `ModuleNotFoundError: No module named 'pandas'`

```powershell
python -m pip install pandas
```

ou:

```powershell
python -m pip install -r requirements.txt
```

### O Python usado não pertence ao `.venv`

Verificar:

```powershell
python -c "import sys; print(sys.executable)"
```

O caminho deve conter:

```text
.venv\Scripts\python.exe
```

### Permissão negada ao apagar arquivos

Possíveis causas:

- CSV aberto no Excel;
- arquivo sendo usado por outro programa;
- antivírus bloqueando o acesso.

Feche os programas que usam os arquivos e execute novamente.

### A geração não cria a pasta `dados`

O script possui:

```python
DATA_DIR.mkdir(parents=True, exist_ok=True)
```

Portanto, a pasta deveria ser criada automaticamente.

Verifique se o script está em:

```text
src/generate_data.py
```

Se ele for movido para outro local, o cálculo da raiz do projeto poderá apontar para uma pasta diferente.

### A quantidade de dados mudou

Isso pode ocorrer ao alterar:

- `DATA_SEED`;
- `DATA_START`;
- `DATA_DAYS`;
- `DATA_TOTAL_ORDERS`;
- versões das bibliotecas;
- lógica do script.

### Os valores do `.env` não foram aplicados

A versão atual lê variáveis do processo usando `os.getenv`, mas não carrega o `.env` automaticamente.

Utilize `$env:NOME_DA_VARIAVEL` no PowerShell ou adicione `load_dotenv()` ao script.

### O script apagou arquivos importantes

A função de limpeza remove todos os arquivos:

```text
dados/*.csv
```

Mantenha nessa pasta apenas dados descartáveis ou reproduzíveis.

---

## 31. Boas práticas aplicadas

### Automação

Toda a massa é recriada com um único comando.

### Dados reproduzíveis

A geração utiliza semente.

### Separação de responsabilidades

O gerador cria arquivos, mas não executa a carga no banco.

### Caminhos portáveis

O caminho é calculado com `pathlib`.

### Valores monetários

Os cálculos utilizam `Decimal`, reduzindo problemas de ponto flutuante.

### Datas padronizadas

Datas válidas seguem:

```text
YYYY-MM-DD
```

### Nulos padronizados

Valores ausentes são gravados como campos vazios.

### Codificação

Os arquivos utilizam UTF-8 com BOM.

### Erros controlados

As falhas são inseridas de forma proposital e previsível.

### Dados gerados fora do Git

O repositório armazena o código necessário para produzir os dados, em vez de armazenar centenas de CSVs.

---

## 32. Pontos de evolução

Possíveis melhorias futuras:

1. carregar configurações diretamente do `.env`;
2. adicionar argumentos de linha de comando com `argparse`;
3. permitir escolher a quantidade de clientes, produtos e vendedores;
4. gerar relatório JSON com as anomalias inseridas;
5. adicionar testes automatizados com `pytest`;
6. validar os arquivos após a geração;
7. gerar logs estruturados;
8. criar tabela de movimentações de estoque;
9. simular sazonalidade e finais de semana;
10. criar clientes e produtos com histórico;
11. gerar alterações incrementais;
12. adicionar falhas opcionais por categoria;
13. separar o código em módulos menores;
14. integrar a geração a um `Makefile` ou script PowerShell;
15. executar a geração em pipeline de integração contínua.

---

## 33. Checklist final da Etapa 1

### Script

- [ ] `src/generate_data.py` existe;
- [ ] o script executa sem erros;
- [ ] o caminho de saída é `dados/`.

### Dependências

- [ ] Faker está no `requirements.txt`;
- [ ] pandas está no `requirements.txt`;
- [ ] o ambiente virtual está ativo;
- [ ] as dependências foram instaladas.

### Dados

- [ ] 500 clientes;
- [ ] 100 produtos;
- [ ] 10 vendedores;
- [ ] 90 dias;
- [ ] pelo menos 5.000 pedidos;
- [ ] entre 1 e 5 itens por pedido;
- [ ] pagamentos à vista;
- [ ] pagamentos parcelados;
- [ ] estoque diário.

### Erros intencionais

- [ ] cliente duplicado;
- [ ] CPF ou CNPJ vazio;
- [ ] produto inexistente;
- [ ] quantidade negativa;
- [ ] data inválida;
- [ ] pedido repetido;
- [ ] pagamento sem pedido;
- [ ] total incompatível com os itens.

### Reexecução

- [ ] os CSVs antigos podem ser apagados;
- [ ] todos os arquivos podem ser recriados;
- [ ] apenas o comando abaixo é necessário:

```powershell
python src\generate_data.py
```

### Git

- [ ] `generate_data.py` versionado;
- [ ] documentação versionada;
- [ ] `requirements.txt` atualizado;
- [ ] `dados/*.csv` ignorado;
- [ ] `dados/.gitkeep` versionado.

---

## 34. Encerramento

Ao finalizar esta etapa, o projeto deixa de depender de arquivos criados manualmente.

A massa de testes passa a ser:

- automatizada;
- reproduzível;
- relacionada;
- suficientemente volumosa;
- propositalmente imperfeita;
- adequada para exercícios de qualidade de dados.

O próximo passo natural é desenvolver a carga automatizada de todos os arquivos da pasta `dados` para o schema `raw`, registrando no schema `audit` quais arquivos foram processados, quantas linhas foram carregadas e quais falhas ocorreram.
