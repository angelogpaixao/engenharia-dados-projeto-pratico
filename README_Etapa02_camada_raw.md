# Etapa 2 — Camada RAW com Rastreabilidade e Auditoria

## 1. Visão geral

A Etapa 2 implementa a primeira camada de persistência do pipeline de Engenharia de Dados: a camada `raw`.

O objetivo da camada RAW é armazenar os dados recebidos dos arquivos CSV com o mínimo possível de transformação. Nessa camada, os registros devem permanecer disponíveis mesmo quando contêm problemas de qualidade, como:

- identificadores duplicados;
- documentos vazios;
- datas inválidas;
- quantidades negativas;
- referências para produtos inexistentes;
- pagamentos associados a pedidos inexistentes;
- valores totais incompatíveis com os itens;
- linhas repetidas.

A RAW não é a camada responsável por corrigir esses problemas. Sua responsabilidade é registrar o que foi recebido e permitir que cada linha seja rastreada até:

- o arquivo de origem;
- a linha correspondente no arquivo;
- o lote de carga;
- o momento da carga;
- o conteúdo original da linha.

A correção, conversão de tipos, deduplicação e separação entre registros válidos e inválidos serão realizadas posteriormente na camada `staging`.

---

## 2. Objetivos da etapa

Esta etapa foi criada para atender aos seguintes requisitos:

1. criar tabelas no schema `raw`;
2. representar os sete tipos de arquivos do projeto;
3. preservar valores inválidos;
4. carregar automaticamente todos os CSVs da pasta `dados`;
5. acrescentar metadados em cada registro;
6. criar um identificador único para cada execução;
7. rastrear cada linha até seu arquivo;
8. registrar o resultado de cada arquivo processado;
9. impedir recargas acidentais do mesmo arquivo com o mesmo conteúdo;
10. permitir reprocessamentos controlados;
11. armazenar falhas de carga no schema `audit`.

---

## 3. Critérios de conclusão

A Etapa 2 é considerada concluída quando:

- todos os arquivos esperados são encontrados e processados;
- as sete tabelas RAW existem;
- cada linha possui `source_file`;
- cada linha possui `loaded_at`;
- cada linha possui `batch_id`;
- cada linha possui `row_hash`;
- cada linha possui `source_row_number`;
- cada execução fica registrada em `audit.load_batches`;
- cada arquivo fica registrado em `audit.loaded_files`;
- é possível identificar o arquivo e a linha de origem de qualquer registro;
- valores inválidos continuam armazenados na RAW;
- nenhuma correção manual é feita diretamente nas tabelas RAW.

Na geração padrão da Etapa 1, são esperados:

| Conjunto | Quantidade |
|---|---:|
| Arquivos CSV | 363 |
| Clientes | 500 |
| Produtos | 100 |
| Vendedores | 10 |
| Pedidos | 5.401 |
| Itens de pedido | 16.279 |
| Pagamentos e parcelas | 11.703 |
| Posições de estoque | 18.000 |
| Total de linhas RAW | 51.993 |

Essas quantidades correspondem à configuração e à semente padrão do `generate_data.py`.

---

## 4. Arquivos implementados

A Etapa 2 utiliza três arquivos principais:

```text
src/load_raw.py
sql/raw/001_create_raw_tables.sql
sql/raw/002_validate_raw_load.sql
```

### `src/load_raw.py`

Responsável por:

- conectar ao PostgreSQL;
- criar ou validar a estrutura da RAW;
- localizar os CSVs;
- verificar os cabeçalhos;
- calcular hashes;
- gerar o `batch_id`;
- adicionar os metadados;
- carregar os dados com `COPY`;
- registrar lotes e arquivos;
- controlar recargas;
- apresentar o resumo da execução.

### `sql/raw/001_create_raw_tables.sql`

Responsável por criar:

- schemas `raw` e `audit`, caso ainda não existam;
- tabelas de controle de lotes;
- tabelas de controle de arquivos;
- sete tabelas RAW;
- índices de rastreabilidade e consulta.

### `sql/raw/002_validate_raw_load.sql`

Contém consultas para:

- consultar os últimos lotes;
- listar os arquivos do lote mais recente;
- conferir quantidades por tabela;
- conferir quantidades por arquivo;
- rastrear linhas;
- detectar conteúdos duplicados;
- validar o preenchimento dos metadados.

---

## 5. Estrutura do projeto

A estrutura recomendada é:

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
│   ├── clientes.csv
│   ├── produtos.csv
│   ├── vendedores.csv
│   ├── pedidos_*.csv
│   ├── itens_pedido_*.csv
│   ├── pagamentos_*.csv
│   └── estoque_*.csv
│
├── docs/
│   ├── etapa-01-geracao-de-dados.md
│   └── etapa-02-camada-raw.md
│
├── sql/
│   ├── init/
│   │   └── 001_create_schemas.sql
│   └── raw/
│       ├── 001_create_raw_tables.sql
│       └── 002_validate_raw_load.sql
│
└── src/
    ├── generate_data.py
    ├── load_raw.py
    └── test_connection.py
```

Caso a pasta `sql/raw` ainda não exista:

```powershell
New-Item -ItemType Directory -Force -Path sql\raw
```

---

## 6. Arquitetura da carga

O fluxo implementado é:

```text
CSV em dados/
    |
    v
src/load_raw.py
    |
    +--> identifica o tipo do arquivo
    +--> valida o cabeçalho
    +--> calcula file_hash
    +--> cria ou consulta o lote
    +--> lê todas as colunas como texto
    +--> calcula row_hash
    +--> adiciona metadados
    +--> usa COPY FROM STDIN
    |
    +-----------------------------+
    |                             |
    v                             v
raw.*                       audit.*
dados recebidos             controle de execução
```

Fluxo detalhado:

```text
1. carregar variáveis do .env
2. conectar ao PostgreSQL
3. recriar tabelas, se solicitado
4. executar o DDL
5. validar o modelo das tabelas RAW
6. descobrir os arquivos
7. criar um batch_id
8. registrar o lote como RUNNING
9. esvaziar a RAW, se solicitado
10. processar cada arquivo
11. registrar o arquivo
12. ler o CSV
13. calcular metadados
14. carregar a tabela correspondente
15. registrar sucesso ou falha
16. finalizar o lote
17. exibir o resumo
```

---

## 7. Princípio fundamental da RAW

A camada RAW deve representar o dado recebido.

Ela não deve representar o dado corrigido.

Exemplos de valores que devem entrar normalmente:

```text
2026-02-30
-3.00
999999
99999999
```

Isso significa que a RAW não deve:

- corrigir datas inválidas;
- trocar quantidade negativa por zero;
- excluir produto inexistente;
- alterar o valor total de um pedido;
- completar CPF ou CNPJ;
- excluir linhas duplicadas;
- padronizar status;
- converter campos vazios em valores inventados.

### Operações proibidas

Não corrigir diretamente:

```sql
UPDATE raw.pedidos
SET data_pedido = '2026-02-28'
WHERE data_pedido = '2026-02-30';
```

Não apagar o problema:

```sql
DELETE FROM raw.itens_pedido
WHERE produto_id = '999999';
```

Não sobrescrever o valor recebido:

```sql
UPDATE raw.itens_pedido
SET quantidade = '3.00'
WHERE quantidade = '-3.00';
```

O fluxo correto será:

```text
RAW
  |
  +--> leitura do valor original
  |
  +--> validação na STAGING
  |
  +--> registro do erro em AUDIT
  |
  +--> aprovação, correção derivada ou rejeição
```

---

## 8. Por que as colunas de negócio são `TEXT`

As tabelas RAW utilizam `TEXT` para as colunas recebidas dos arquivos.

Exemplo:

```sql
CREATE TABLE raw.pedidos (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pedido_id TEXT,
    cliente_id TEXT,
    vendedor_id TEXT,
    data_pedido TEXT,
    status TEXT,
    forma_pagamento TEXT,
    quantidade_parcelas TEXT,
    valor_produtos TEXT,
    valor_desconto TEXT,
    valor_frete TEXT,
    valor_total TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);
```

Se `data_pedido` fosse criada como `DATE`, o valor:

```text
2026-02-30
```

seria rejeitado pelo PostgreSQL.

Se `quantidade` fosse criada como uma coluna com validação positiva, o valor:

```text
-3.00
```

poderia ser recusado.

Na RAW, as conversões serão feitas posteriormente por expressões seguras na camada `staging`.

### O que é preservado

O carregador preserva o valor lógico de cada célula do CSV.

Exemplo:

```csv
100001,25,3,2026-02-30,FATURADO
```

é armazenado com os mesmos valores de coluna.

### Limite dessa preservação

O pandas interpreta a estrutura CSV antes da carga. Portanto, a RAW preserva os valores das células, mas não preserva aspectos físicos do arquivo, como:

- uso ou ausência de aspas;
- tipo de quebra de linha;
- quantidade de espaços fora dos valores;
- ordem dos bytes;
- BOM do arquivo.

Para rastrear o arquivo físico exato, é utilizado o `file_hash`.

---

## 9. Tabelas criadas

### 9.1 Tabelas RAW

```text
raw.clientes
raw.produtos
raw.vendedores
raw.pedidos
raw.itens_pedido
raw.pagamentos
raw.estoque
```

### 9.2 Tabelas de auditoria

```text
audit.load_batches
audit.loaded_files
```

---

# Parte I — Modelo das tabelas RAW

## 10. Estrutura comum

Todas as tabelas RAW possuem:

```text
raw_id
colunas da origem
source_file
source_row_number
loaded_at
batch_id
row_hash
```

### `raw_id`

Tipo:

```sql
BIGINT GENERATED ALWAYS AS IDENTITY
```

Função:

- identificar unicamente a linha dentro da tabela RAW;
- facilitar referências técnicas;
- permitir investigar duas ocorrências idênticas separadamente.

O `raw_id` não é o identificador de negócio.

Por exemplo:

```text
pedido_id = 100150
```

pode aparecer duas vezes, mas cada ocorrência terá um `raw_id` diferente.

### Colunas da origem

São as colunas presentes no CSV.

Elas são armazenadas como `TEXT`.

### Metadados técnicos

São acrescentados durante a carga e não existem nos CSVs.

---

## 11. `raw.clientes`

Colunas recebidas:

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

Metadados:

```text
source_file
source_row_number
loaded_at
batch_id
row_hash
```

A tabela permite preservar:

- cliente duplicado;
- CPF vazio;
- CNPJ vazio;
- estado inválido;
- data de cadastro inválida;
- situação fora do domínio.

---

## 12. `raw.produtos`

Colunas recebidas:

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

Pode preservar:

- produto duplicado;
- preço negativo;
- estoque mínimo vazio;
- situação desconhecida.

---

## 13. `raw.vendedores`

Colunas recebidas:

```text
vendedor_id
nome
equipe
cidade_base
data_admissao
percentual_comissao
situacao
```

Pode preservar:

- vendedor duplicado;
- nome vazio;
- comissão inválida;
- data inválida;
- situação desconhecida.

---

## 14. `raw.pedidos`

Colunas recebidas:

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

Pode preservar:

- pedido duplicado;
- cliente inexistente;
- vendedor inexistente;
- data inválida;
- forma de pagamento desconhecida;
- quantidade de parcelas inválida;
- total inconsistente.

---

## 15. `raw.itens_pedido`

Colunas recebidas:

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

Pode preservar:

- chave composta duplicada;
- produto inexistente;
- pedido inexistente;
- quantidade negativa;
- cálculo bruto incorreto;
- cálculo líquido incorreto;
- custo vazio.

---

## 16. `raw.pagamentos`

Colunas recebidas:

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

Pode preservar:

- pagamento duplicado;
- pagamento sem pedido;
- parcela zero;
- data inválida;
- pagamento sem valor;
- valor pago negativo;
- status desconhecido.

---

## 17. `raw.estoque`

Colunas recebidas:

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

Pode preservar:

- produto inexistente;
- data inválida;
- local vazio;
- quantidade negativa;
- total incompatível;
- custo negativo ou vazio.

---

# Parte II — Metadados de rastreabilidade

## 18. `source_file`

Exemplo:

```text
pedidos_20260718.csv
```

Esse campo informa o arquivo do qual a linha foi carregada.

O caminho é salvo de forma relativa à pasta de dados:

```python
source_file = path.relative_to(data_dir).as_posix()
```

Isso evita armazenar um caminho local específico, como:

```text
C:\Users\angel\Desktop\Engenharia de Dados\dados\...
```

O valor permanece portátil entre computadores.

Caso arquivos sejam organizados em subpastas, o campo pode conter:

```text
2026/07/pedidos_20260718.csv
```

---

## 19. `source_row_number`

Exemplo:

```text
2
```

Informa a linha física lógica do CSV.

A contagem começa em `2`:

```python
enumerate(..., start=2)
```

Isso acontece porque a linha `1` contém o cabeçalho.

Exemplo:

```text
source_file = pedidos_20260718.csv
source_row_number = 2
```

significa que a linha veio do primeiro registro de dados do arquivo.

Esse campo permite abrir o CSV e localizar o registro diretamente.

---

## 20. `loaded_at`

Tipo:

```sql
TIMESTAMPTZ
```

É preenchido com:

```python
datetime.now(timezone.utc)
```

Portanto, o horário é gerado em UTC.

Todas as linhas do mesmo arquivo recebem o mesmo `loaded_at`, porque o valor é calculado uma vez antes da carga daquele arquivo.

Exemplo:

```text
2026-07-23 18:42:15.254+00
```

### Por que utilizar fuso horário

O uso de `TIMESTAMPTZ` evita ambiguidades entre:

- horário local;
- horário de verão;
- servidores em localidades diferentes;
- processamento em nuvem.

Na exibição, o PostgreSQL ou o cliente pode converter o horário conforme o fuso da sessão.

---

## 21. `batch_id`

Tipo:

```sql
UUID
```

É gerado por:

```python
batch_id = uuid4()
```

Cada execução do `load_raw.py` recebe um novo identificador.

Exemplo:

```text
669cce4e-63fc-49fb-b63c-2b0d813fe310
```

Todas as linhas carregadas na mesma execução recebem esse valor.

O `batch_id` permite responder:

- quais arquivos entraram juntos;
- quantas linhas foram carregadas;
- qual execução introduziu determinada linha;
- quais arquivos falharam;
- quando o lote começou e terminou.

### Importante

Mesmo uma execução em que todos os arquivos são ignorados por já estarem carregados recebe um novo `batch_id`, desde que a descoberta dos arquivos seja concluída.

Se ocorrer uma falha antes da criação do lote, como:

- banco indisponível;
- DDL inexistente;
- diretório de dados inexistente;
- padrão obrigatório de arquivo ausente;

pode não existir registro do lote em `audit.load_batches`.

---

## 22. `row_hash`

Tipo:

```sql
CHAR(64)
```

O valor é um SHA-256 representado em hexadecimal.

Exemplo:

```text
d2f9f3cb3c2d01f9f2b7...
```

O hash é calculado apenas com as colunas recebidas do CSV.

A lógica é:

```python
payload = json.dumps(
    list(values),
    ensure_ascii=False,
    separators=(",", ":"),
)

hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

### Metadados que não entram

Não participam do `row_hash`:

```text
raw_id
source_file
source_row_number
loaded_at
batch_id
```

Consequência:

- duas linhas com o mesmo conteúdo recebem o mesmo hash;
- o mesmo registro recarregado em outro lote mantém o hash;
- linhas idênticas em arquivos diferentes podem ser identificadas.

### O `row_hash` não é uma restrição de unicidade

A RAW aceita hashes repetidos.

Isso é necessário para preservar:

- duplicidades reais;
- arquivos reenviados;
- recargas forçadas;
- linhas repetidas no mesmo arquivo.

### Uso futuro

Na `staging`, o `row_hash` poderá ajudar a:

- detectar duplicidades;
- implementar carga incremental;
- comparar versões;
- identificar alterações;
- evitar reprocessamento de linhas idênticas.

---

## 23. `file_hash`

Embora não seja armazenado em cada linha RAW, cada arquivo recebe um hash SHA-256 em:

```text
audit.loaded_files.file_hash
```

Ele é calculado sobre os bytes completos do arquivo, em blocos de 1 MB:

```python
for block in iter(lambda: file.read(1024 * 1024), b""):
    digest.update(block)
```

O `file_hash` permite distinguir:

```text
mesmo nome + mesmo conteúdo
```

de:

```text
mesmo nome + conteúdo alterado
```

### Diferença entre `file_hash` e `row_hash`

| Hash | Nível | Considera |
|---|---|---|
| `file_hash` | Arquivo | Todos os bytes do CSV |
| `row_hash` | Linha | Valores lógicos das colunas |

---

# Parte III — Tabelas de auditoria

## 24. `audit.load_batches`

Registra uma execução do carregador.

Estrutura principal:

```text
batch_id
started_at
finished_at
status
total_files
loaded_files
skipped_files
failed_files
total_rows
error_message
```

### Status possíveis

```text
RUNNING
SUCCESS
PARTIAL
FAILED
```

#### `RUNNING`

O lote foi criado e ainda não foi finalizado.

Um lote pode permanecer como `RUNNING` se o processo for encerrado de forma abrupta, por exemplo:

- fechamento forçado do terminal;
- interrupção do Python;
- desligamento do computador;
- encerramento do container durante a carga.

#### `SUCCESS`

Nenhum arquivo falhou.

Um lote em que todos os arquivos foram ignorados também pode terminar como `SUCCESS`, pois:

```text
failed_files = 0
```

#### `PARTIAL`

Pelo menos um arquivo foi carregado e pelo menos um falhou.

#### `FAILED`

Nenhum arquivo foi carregado com sucesso ou houve falha geral após o lote ter sido criado.

---

## 25. Colunas de `audit.load_batches`

### `total_files`

Quantidade de arquivos descobertos antes do processamento.

Na configuração padrão:

```text
363
```

### `loaded_files`

Arquivos efetivamente carregados.

### `skipped_files`

Arquivos ignorados porque o mesmo nome e conteúdo já haviam sido carregados com sucesso.

### `failed_files`

Arquivos que apresentaram erro.

### `total_rows`

Soma das linhas carregadas com sucesso naquele lote.

Arquivos ignorados não entram nessa soma.

### `error_message`

Armazena as mensagens dos arquivos que falharam, separadas por quebra de linha.

---

## 26. `audit.loaded_files`

Registra cada arquivo encontrado em uma execução.

Colunas:

```text
file_load_id
batch_id
source_file
target_table
file_hash
file_size_bytes
file_modified_at
started_at
finished_at
status
row_count
error_message
```

### Status possíveis

```text
RUNNING
SUCCESS
SKIPPED
FAILED
```

### Restrição

Existe uma unicidade por:

```text
batch_id + source_file
```

Assim, o mesmo arquivo não pode ser registrado duas vezes no mesmo lote.

### `target_table`

Exemplo:

```text
raw.pedidos
```

### `file_modified_at`

É obtido do sistema de arquivos e convertido para UTC.

Esse valor é informativo. O `file_hash` é a evidência principal para saber se o conteúdo mudou.

### `row_count`

Em caso de sucesso, contém a quantidade de linhas do CSV.

Em falha, o carregador registra:

```text
0
```

Em arquivo ignorado, permanece com o valor padrão `0`.

---

## 27. Índices criados

### Auditoria

```sql
CREATE INDEX idx_loaded_files_lookup
ON audit.loaded_files (source_file, file_hash, status);
```

Utilizado pela consulta que verifica se um arquivo já foi carregado.

```sql
CREATE INDEX idx_loaded_files_batch
ON audit.loaded_files (batch_id);
```

Facilita a listagem dos arquivos de um lote.

### RAW

Cada tabela possui índice por:

```text
batch_id + source_file
```

Exemplo:

```sql
CREATE INDEX idx_raw_pedidos_batch
ON raw.pedidos (batch_id, source_file);
```

Também foram criados índices de hash em:

```text
raw.clientes.row_hash
raw.pedidos.row_hash
```

Esses índices atendem aos principais exercícios iniciais de duplicidade. Outros podem ser adicionados quando surgirem consultas recorrentes.

---

# Parte IV — Descoberta e leitura dos arquivos

## 28. Mapeamento de arquivos

A classe `FileSpec` relaciona:

- padrão do nome;
- tabela de destino;
- cabeçalho esperado;
- obrigatoriedade.

Exemplo:

```python
FileSpec(
    pattern="pedidos_*.csv",
    table="pedidos",
    columns=(
        "pedido_id",
        "cliente_id",
        "vendedor_id",
        "data_pedido",
        "status",
        "forma_pagamento",
        "quantidade_parcelas",
        "valor_produtos",
        "valor_desconto",
        "valor_frete",
        "valor_total",
    ),
)
```

Padrões processados:

```text
clientes.csv
produtos.csv
vendedores.csv
pedidos_*.csv
itens_pedido_*.csv
pagamentos_*.csv
estoque_*.csv
```

Todos estão configurados como obrigatórios.

### Consequência

Se nenhum arquivo for encontrado para um padrão, a execução falha antes da criação do lote.

Exemplo:

```text
Nenhum arquivo encontrado para o padrão: pagamentos_*.csv
```

---

## 29. Ordem de descoberta

Os tipos são processados nesta ordem:

```text
1. clientes
2. produtos
3. vendedores
4. pedidos
5. itens_pedido
6. pagamentos
7. estoque
```

Dentro de cada tipo, os nomes são ordenados alfabeticamente.

Para arquivos diários no padrão `YYYYMMDD`, a ordem alfabética também representa a ordem cronológica.

---

## 30. Validação do cabeçalho

O pandas lê o arquivo usando:

```python
pd.read_csv(
    path,
    dtype=str,
    encoding="utf-8-sig",
    keep_default_na=False,
    na_filter=False,
    on_bad_lines="error",
)
```

Depois, compara:

```text
cabeçalho recebido
```

com:

```text
cabeçalho esperado
```

A comparação considera:

- nomes;
- ordem;
- quantidade de colunas.

Exemplo de erro:

```text
Cabeçalho inválido em pedidos_20260701.csv.
Esperado: [...]
Recebido: [...]
```

### Por que validar a ordem

O `COPY` é construído com a ordem definida no `FileSpec`.

Validar a ordem impede que uma coluna seja carregada na posição de outra.

---

## 31. Tratamento de campos vazios

As opções:

```python
keep_default_na=False
na_filter=False
```

fazem com que campos vazios sejam mantidos como string vazia:

```text
""
```

e não convertidos automaticamente para `NaN`.

Isso é importante para diferenciar a leitura dos valores da RAW.

Exemplo:

```csv
data_pagamento,valor_pago
,
```

é carregado com:

```text
data_pagamento = ''
valor_pago = ''
```

e não como um valor preenchido artificialmente.

---

## 32. Linhas CSV estruturalmente inválidas

A opção:

```python
on_bad_lines="error"
```

faz o pandas interromper o processamento daquele arquivo quando encontra uma linha com estrutura incompatível, como:

- quantidade de colunas maior que o cabeçalho;
- delimitadores quebrados;
- aspas não fechadas;
- registro CSV malformado.

Esse tipo de problema é diferente de um valor de negócio inválido.

Exemplo aceito:

```text
data_pedido = 2026-02-30
```

Exemplo que pode falhar:

```csv
1001,10,"texto sem fechamento
```

O primeiro é um problema de qualidade que entra na RAW. O segundo pode impedir a interpretação da linha como CSV.

---

# Parte V — Conexão e segurança

## 33. Leitura do `.env`

O carregador executa:

```python
load_dotenv(PROJECT_ROOT / ".env")
```

Variáveis utilizadas:

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=engenharia_dados
POSTGRES_USER=engenharia
POSTGRES_PASSWORD=SUA_SENHA
```

Valores padrão existem apenas para:

```text
POSTGRES_HOST
POSTGRES_PORT
```

São obrigatórios:

```text
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

Caso estejam ausentes:

```text
Variável obrigatória ausente no .env
```

Nenhuma senha fica escrita diretamente no código.

---

## 34. Conexão com PostgreSQL

A conexão utiliza:

```python
psycopg.connect(
    host=...,
    port=...,
    dbname=...,
    user=...,
    password=...,
    application_name="engenharia_dados_raw_loader",
    autocommit=True,
)
```

### `application_name`

Permite identificar a aplicação em consultas de monitoramento do PostgreSQL.

Exemplo:

```sql
SELECT
    pid,
    usename,
    application_name,
    state
FROM pg_stat_activity;
```

### `autocommit=True`

Os comandos de auditoria que não estão dentro de uma transação explícita são confirmados imediatamente.

As cargas dos arquivos utilizam blocos transacionais explícitos.

---

# Parte VI — Criação e validação da estrutura

## 35. Execução do DDL

O carregador lê:

```text
sql/raw/001_create_raw_tables.sql
```

e executa os comandos dentro de uma transação.

O arquivo utiliza:

```sql
CREATE ... IF NOT EXISTS
```

Por isso, pode ser executado novamente sem recriar objetos existentes.

---

## 36. Limitação do separador de comandos SQL

A função:

```python
split_sql_statements()
```

divide o arquivo por ponto e vírgula:

```python
script.split(";")
```

Isso funciona com o DDL atual, porque ele não contém:

- funções PL/pgSQL;
- blocos `DO`;
- procedures;
- strings com ponto e vírgula.

Se o arquivo passar a conter esses elementos, essa estratégia deverá ser substituída por:

- execução do arquivo por `psql`;
- biblioteca de parsing SQL;
- migrações estruturadas;
- ferramenta como Alembic.

---

## 37. Validação do modelo RAW

Depois do DDL, o carregador confere se todas as tabelas possuem:

```text
raw_id
source_file
source_row_number
loaded_at
batch_id
row_hash
```

Se uma tabela antiga da Etapa 0 ainda existir, aparece uma mensagem semelhante a:

```text
A tabela raw.pedidos está no modelo antigo.
Colunas ausentes: batch_id, loaded_at, raw_id, row_hash...
Execute novamente usando --recreate-tables.
```

---

# Parte VII — Carga no PostgreSQL

## 38. Uso do `COPY FROM STDIN`

O carregamento é realizado com:

```python
COPY raw.tabela (colunas...) FROM STDIN
```

e:

```python
copy.write_row(row)
```

Vantagens:

- melhor desempenho do que milhares de `INSERT`;
- integração com transações;
- envio direto das linhas pelo Python;
- não depende de o PostgreSQL enxergar o caminho local do Windows.

O Python lê o arquivo e transmite os registros para o banco.

---

## 39. Construção das linhas

Para cada linha do DataFrame:

1. os valores são convertidos para string;
2. a string vazia é preservada;
3. é calculado o `row_hash`;
4. são adicionados os metadados.

Estrutura final:

```text
colunas originais
+ source_file
+ source_row_number
+ loaded_at
+ batch_id
+ row_hash
```

---

## 40. Transação por arquivo

Cada arquivo é carregado dentro de:

```python
with connection.transaction():
```

Dentro da mesma transação estão:

- `COPY` das linhas;
- atualização do arquivo para `SUCCESS`.

Se o `COPY` falhar:

- as linhas daquele arquivo não permanecem na RAW;
- a atualização de sucesso é desfeita;
- o bloco `except` marca o arquivo como `FAILED`.

Os arquivos anteriores que já foram carregados com sucesso permanecem.

---

## 41. Continuidade após falhas

Uma falha em um arquivo não interrompe automaticamente todos os seguintes.

O carregador:

1. registra a falha;
2. imprime a mensagem;
3. continua o laço;
4. tenta os próximos arquivos;
5. finaliza o lote como `PARTIAL` ou `FAILED`.

Essa estratégia permite saber exatamente quais arquivos entraram.

---

# Parte VIII — Modos de execução

## 42. Primeira execução

Como as tabelas RAW da Etapa 0 não possuem os novos metadados, execute:

```powershell
python src\load_raw.py --recreate-tables
```

Esse modo:

1. apaga as sete tabelas RAW;
2. preserva as tabelas de auditoria existentes;
3. executa o DDL;
4. valida a estrutura;
5. descobre os arquivos;
6. cria o lote;
7. esvazia as novas tabelas;
8. força o carregamento de todos os arquivos.

### Atenção

O comando apaga os dados RAW existentes.

Os CSVs não são apagados.

Os schemas `staging`, `mart` e `audit` não são removidos.

---

## 43. Execução incremental padrão

Comando:

```powershell
python src\load_raw.py
```

Antes de carregar um arquivo, o script procura em `audit.loaded_files`:

```text
source_file
+ file_hash
+ status SUCCESS
```

Se já existir, o arquivo é marcado como:

```text
SKIPPED
```

e não é carregado novamente.

### Exemplo

Primeira execução:

```text
[CARREGADO] pedidos_20260701.csv
```

Segunda execução sem alterar o arquivo:

```text
[IGNORADO] pedidos_20260701.csv
```

### Arquivo com mesmo nome e conteúdo alterado

O `file_hash` será diferente.

Assim, o arquivo será carregado novamente e as linhas anteriores serão preservadas.

Isso permite histórico, mas também significa que a RAW poderá conter versões diferentes do mesmo arquivo.

---

## 44. `--force`

Comando:

```powershell
python src\load_raw.py --force
```

Esse modo ignora a verificação de arquivo já processado.

Ele:

- não apaga a RAW;
- carrega todos os arquivos novamente;
- gera outro `batch_id`;
- cria novos `raw_id`;
- mantém o mesmo `row_hash` para linhas iguais.

Consequência:

```text
a quantidade total da RAW aumenta
```

É útil para:

- simular reenvio;
- testar duplicidades;
- reconstruir histórico de ingestão;
- validar deduplicação na `staging`.

Não deve ser usado por engano em uma rotina incremental.

---

## 45. `--full-refresh`

Comando:

```powershell
python src\load_raw.py --full-refresh
```

Esse modo:

1. mantém a estrutura das tabelas;
2. mantém as tabelas de auditoria;
3. cria um novo lote;
4. executa `TRUNCATE` nas sete tabelas RAW;
5. reinicia os `raw_id`;
6. carrega todos os arquivos novamente.

### Consequência importante

O `TRUNCATE` ocorre antes do processamento dos arquivos.

Se alguns arquivos falharem, a RAW poderá terminar parcialmente recarregada.

Portanto, `--full-refresh` deve ser usado apenas quando:

- os arquivos estiverem disponíveis;
- o banco estiver estável;
- houver possibilidade de repetir a carga;
- a interrupção parcial for aceitável no ambiente.

Em produção, uma estratégia mais segura poderia utilizar:

- tabelas temporárias;
- schema de troca;
- carga paralela;
- validação completa;
- troca atômica de tabelas.

---

## 46. `--recreate-tables`

Comando:

```powershell
python src\load_raw.py --recreate-tables
```

Diferença para `--full-refresh`:

| Opção | Estrutura | Dados RAW | Identidades |
|---|---|---|---|
| `--full-refresh` | Mantida | Apagados | Reiniciadas |
| `--recreate-tables` | Recriada | Apagados | Novas |

Use `--recreate-tables` quando:

- a estrutura SQL mudou;
- ainda existem tabelas do modelo antigo;
- novos metadados foram acrescentados;
- índices ou tipos precisam ser recriados.

---

## 47. `--data-dir`

Permite carregar outro diretório:

```powershell
python src\load_raw.py --data-dir "C:\dados\carga_teste"
```

O diretório padrão é:

```text
<raiz-do-projeto>/dados
```

O diretório alternativo precisa conter todos os padrões obrigatórios.

---

## 48. Combinação das opções

Tecnicamente, as opções podem ser combinadas.

Exemplo:

```powershell
python src\load_raw.py --full-refresh --force
```

Entretanto, `--force` é redundante com:

- `--full-refresh`;
- `--recreate-tables`.

Isso ocorre porque o código já força a carga nesses dois modos.

A execução recomendada é usar apenas a opção necessária.

---

# Parte IX — Operação da etapa

## 49. Preparar os dados

Ative o ambiente:

```powershell
cd "C:\Users\angel\Desktop\Engenharia de Dados"
.\.venv\Scripts\Activate.ps1
```

Gere os CSVs:

```powershell
python src\generate_data.py
```

Confira:

```powershell
(Get-ChildItem dados -Filter *.csv).Count
```

Resultado esperado:

```text
363
```

---

## 50. Iniciar o PostgreSQL

```powershell
docker compose up -d
docker compose ps
```

O serviço deve aparecer como:

```text
Up
healthy
```

---

## 51. Instalar dependências

```powershell
python -m pip install -r requirements.txt
```

Dependências diretamente usadas pela carga:

```text
pandas
psycopg[binary]
python-dotenv
```

---

## 52. Executar a primeira carga

```powershell
python src\load_raw.py --recreate-tables
```

Saída aproximada:

```text
========================================================================
CARGA DA CAMADA RAW
========================================================================
Batch ID: 669cce4e-...
Diretório: ...\dados
Arquivos encontrados: 363

[CARREGADO] clientes.csv -> raw.clientes (500 linhas)
[CARREGADO] produtos.csv -> raw.produtos (100 linhas)
[CARREGADO] vendedores.csv -> raw.vendedores (10 linhas)
[CARREGADO] pedidos_20260701.csv -> raw.pedidos (60 linhas)
...
```

Resumo esperado:

```text
Status: SUCCESS
Arquivos carregados: 363
Arquivos ignorados: 0
Arquivos com falha: 0
Linhas carregadas: 51993
```

---

## 53. Executar novamente sem alterações

```powershell
python src\load_raw.py
```

Resultado esperado:

```text
Status: SUCCESS
Arquivos carregados: 0
Arquivos ignorados: 363
Arquivos com falha: 0
Linhas carregadas: 0
```

Essa execução cria um novo lote para registrar que a verificação foi realizada.

---

# Parte X — Validação da carga

## 54. Executar o arquivo de validação

Abra no DBeaver:

```text
sql/raw/002_validate_raw_load.sql
```

Execute as consultas individualmente ou o arquivo completo.

---

## 55. Consultar os últimos lotes

```sql
SELECT
    batch_id,
    started_at,
    finished_at,
    status,
    total_files,
    loaded_files,
    skipped_files,
    failed_files,
    total_rows,
    error_message
FROM audit.load_batches
ORDER BY started_at DESC
LIMIT 20;
```

Primeira carga esperada:

```text
status = SUCCESS
total_files = 363
loaded_files = 363
skipped_files = 0
failed_files = 0
total_rows = 51993
```

Segunda execução incremental esperada:

```text
status = SUCCESS
total_files = 363
loaded_files = 0
skipped_files = 363
failed_files = 0
total_rows = 0
```

---

## 56. Consultar os arquivos do lote mais recente

```sql
WITH latest_batch AS (
    SELECT batch_id
    FROM audit.load_batches
    ORDER BY started_at DESC
    LIMIT 1
)
SELECT
    loaded_files.source_file,
    loaded_files.target_table,
    loaded_files.status,
    loaded_files.row_count,
    loaded_files.started_at,
    loaded_files.finished_at,
    loaded_files.error_message
FROM audit.loaded_files AS loaded_files
JOIN latest_batch
  ON latest_batch.batch_id = loaded_files.batch_id
ORDER BY loaded_files.source_file;
```

Essa consulta ajuda a identificar:

- arquivo faltante;
- arquivo ignorado;
- arquivo com falha;
- quantidade carregada;
- tabela de destino.

---

## 57. Conferir quantidades por tabela

```sql
SELECT 'clientes' AS tabela, COUNT(*) AS quantidade
FROM raw.clientes
UNION ALL
SELECT 'produtos', COUNT(*) FROM raw.produtos
UNION ALL
SELECT 'vendedores', COUNT(*) FROM raw.vendedores
UNION ALL
SELECT 'pedidos', COUNT(*) FROM raw.pedidos
UNION ALL
SELECT 'itens_pedido', COUNT(*) FROM raw.itens_pedido
UNION ALL
SELECT 'pagamentos', COUNT(*) FROM raw.pagamentos
UNION ALL
SELECT 'estoque', COUNT(*) FROM raw.estoque
ORDER BY tabela;
```

Resultado padrão:

| Tabela | Quantidade |
|---|---:|
| clientes | 500 |
| estoque | 18.000 |
| itens_pedido | 16.279 |
| pagamentos | 11.703 |
| pedidos | 5.401 |
| produtos | 100 |
| vendedores | 10 |

---

## 58. Conferir quantidades por arquivo

Exemplo para pedidos:

```sql
SELECT
    source_file,
    COUNT(*) AS quantidade,
    MIN(loaded_at) AS primeira_carga,
    MAX(loaded_at) AS ultima_carga,
    COUNT(DISTINCT batch_id) AS lotes
FROM raw.pedidos
GROUP BY source_file
ORDER BY source_file;
```

Na geração padrão:

- a maioria dos arquivos de pedido possui 60 linhas;
- o arquivo com o pedido duplicado possui 61 linhas.

---

## 59. Rastrear uma linha

```sql
SELECT
    raw_id,
    pedido_id,
    data_pedido,
    valor_total,
    source_file,
    source_row_number,
    loaded_at,
    batch_id,
    row_hash
FROM raw.pedidos
ORDER BY raw_id
LIMIT 20;
```

Exemplo de interpretação:

```text
raw_id = 1021
pedido_id = 101020
source_file = pedidos_20260718.csv
source_row_number = 2
batch_id = 669cce4e-...
```

Isso significa que a linha pode ser localizada em:

```text
dados/pedidos_20260718.csv
```

na linha:

```text
2
```

---

## 60. Detectar conteúdos duplicados

Pedidos:

```sql
SELECT
    row_hash,
    COUNT(*) AS ocorrencias,
    ARRAY_AGG(source_file ORDER BY source_file) AS arquivos
FROM raw.pedidos
GROUP BY row_hash
HAVING COUNT(*) > 1
ORDER BY ocorrencias DESC;
```

Clientes:

```sql
SELECT
    row_hash,
    COUNT(*) AS ocorrencias,
    ARRAY_AGG(source_file ORDER BY source_file) AS arquivos
FROM raw.clientes
GROUP BY row_hash
HAVING COUNT(*) > 1
ORDER BY ocorrencias DESC;
```

### Interpretação

Um `row_hash` repetido pode significar:

- duplicidade proposital;
- linha repetida acidentalmente;
- recarga com `--force`;
- mesmo conteúdo presente em arquivos diferentes.

O hash identifica igualdade de conteúdo, mas não decide automaticamente se a ocorrência deve ser excluída.

---

## 61. Conferir os metadados obrigatórios

O arquivo de validação consulta todas as tabelas.

O resultado esperado é:

```text
linhas_sem_rastreabilidade = 0
```

para:

```text
clientes
produtos
vendedores
pedidos
itens_pedido
pagamentos
estoque
```

---

## 62. Rastrear um lote específico

```sql
SELECT *
FROM audit.load_batches
WHERE batch_id = 'UUID_DO_LOTE';
```

Arquivos:

```sql
SELECT *
FROM audit.loaded_files
WHERE batch_id = 'UUID_DO_LOTE'
ORDER BY source_file;
```

Linhas de pedidos:

```sql
SELECT *
FROM raw.pedidos
WHERE batch_id = 'UUID_DO_LOTE';
```

---

## 63. Rastrear um arquivo específico

```sql
SELECT *
FROM audit.loaded_files
WHERE source_file = 'pedidos_20260718.csv'
ORDER BY started_at;
```

Linhas:

```sql
SELECT *
FROM raw.pedidos
WHERE source_file = 'pedidos_20260718.csv'
ORDER BY source_row_number;
```

---

# Parte XI — Comportamento dos erros da Etapa 1

## 64. Cliente duplicado

A RAW carrega as duas ocorrências.

Consulta:

```sql
SELECT
    row_hash,
    COUNT(*) AS ocorrencias
FROM raw.clientes
GROUP BY row_hash
HAVING COUNT(*) > 1;
```

Nenhuma linha é removida.

---

## 65. CPF ou CNPJ vazio

É armazenado como string vazia.

Consulta:

```sql
SELECT *
FROM raw.clientes
WHERE cpf_cnpj = '';
```

Não é preenchido com `NULL`, zeros ou documento fictício.

---

## 66. Data inválida

É armazenada como texto:

```sql
SELECT *
FROM raw.pedidos
WHERE data_pedido = '2026-02-30';
```

A conversão segura será feita na `staging`.

---

## 67. Pedido repetido

As duas linhas recebem:

- `raw_id` diferentes;
- `source_row_number` diferentes;
- mesmo conteúdo;
- mesmo `row_hash`;
- mesmo `batch_id`, na carga inicial.

---

## 68. Produto inexistente

O item é carregado:

```sql
SELECT *
FROM raw.itens_pedido
WHERE produto_id = '999999';
```

Não existe chave estrangeira na RAW.

---

## 69. Quantidade negativa

É armazenada como:

```text
-3.00
```

Consulta:

```sql
SELECT *
FROM raw.itens_pedido
WHERE quantidade = '-3.00';
```

---

## 70. Pagamento sem pedido

É armazenado normalmente:

```sql
SELECT *
FROM raw.pagamentos
WHERE pedido_id = '99999999';
```

---

## 71. Total incorreto

A RAW não recalcula o pedido.

O valor do arquivo permanece disponível para comparação posterior.

---

# Parte XII — Tratamento de falhas

## 72. Banco indisponível

Possível mensagem:

```text
connection refused
```

Verifique:

```powershell
docker compose up -d
docker compose ps
```

---

## 73. Credenciais ausentes

Mensagem:

```text
Variável obrigatória ausente no .env
```

Confira:

```env
POSTGRES_DB=engenharia_dados
POSTGRES_USER=engenharia
POSTGRES_PASSWORD=SUA_SENHA
```

---

## 74. DDL não encontrado

Mensagem:

```text
Arquivo DDL não encontrado
```

Confirme:

```text
sql/raw/001_create_raw_tables.sql
```

---

## 75. Tabelas no modelo antigo

Execute:

```powershell
python src\load_raw.py --recreate-tables
```

---

## 76. Arquivo obrigatório ausente

Mensagem:

```text
Nenhum arquivo encontrado para o padrão
```

Gere novamente:

```powershell
python src\generate_data.py
```

ou confira a pasta informada em `--data-dir`.

---

## 77. Cabeçalho diferente

Confira:

- nome das colunas;
- ordem;
- delimitador;
- arquivo correto;
- alterações manuais no CSV.

A RAW aceita valor inválido, mas exige estrutura reconhecível.

---

## 78. Lote preso como `RUNNING`

Pode ocorrer se o processo for interrompido abruptamente.

Consulta:

```sql
SELECT *
FROM audit.load_batches
WHERE status = 'RUNNING'
ORDER BY started_at;
```

No ambiente de estudo, pode-se investigar e atualizar manualmente o status da auditoria, sem alterar os dados RAW.

Exemplo:

```sql
UPDATE audit.load_batches
SET
    status = 'FAILED',
    finished_at = CURRENT_TIMESTAMP,
    error_message = 'Processo interrompido externamente'
WHERE batch_id = 'UUID_DO_LOTE'
  AND status = 'RUNNING';
```

Essa atualização é permitida porque altera a auditoria do processo, não o dado recebido.

---

## 79. Arquivo preso como `RUNNING`

Consulta:

```sql
SELECT *
FROM audit.loaded_files
WHERE status = 'RUNNING';
```

Pode ocorrer pela mesma interrupção abrupta.

---

## 80. Carga parcial após `--full-refresh`

Como a RAW é truncada antes do processamento, uma falha pode deixar apenas parte dos arquivos carregados.

Verifique:

```sql
SELECT *
FROM audit.load_batches
ORDER BY started_at DESC
LIMIT 1;
```

Se o status for `PARTIAL`:

1. corrija o problema;
2. execute novamente `--full-refresh`;
3. valide todas as quantidades.

---

# Parte XIII — Boas práticas aplicadas

## 81. Separação entre dado e auditoria

Dados recebidos:

```text
raw.*
```

Controle operacional:

```text
audit.*
```

---

## 82. Credenciais fora do código

O carregador usa `.env`.

---

## 83. Valores recebidos como texto

Evita rejeição prematura de dados inválidos.

---

## 84. Rastreabilidade por linha

Cada registro possui arquivo, linha, lote, horário e hash.

---

## 85. Rastreabilidade por arquivo

Cada arquivo possui hash, tamanho, modificação, status e contagem.

---

## 86. Identificação de lotes

Cada execução recebe UUID.

---

## 87. Transação por arquivo

Uma falha não deixa metade daquele arquivo carregada.

---

## 88. Carga performática

Uso de `COPY FROM STDIN`.

---

## 89. Evita recarga acidental

Verificação por:

```text
source_file + file_hash + SUCCESS
```

---

## 90. Suporte a reprocessamento

Modos:

```text
incremental
force
full refresh
recreate
```

---

## 91. SQL dinâmico seguro

Nomes de tabelas e colunas usam:

```python
psycopg.sql.Identifier
```

Isso evita concatenar identificadores diretamente em SQL.

---

# Parte XIV — Limitações e evoluções

## 92. Consumo de memória

Cada CSV é lido integralmente em um DataFrame.

Com os arquivos atuais, isso é adequado.

Para arquivos muito grandes, a evolução poderá usar:

```python
pd.read_csv(..., chunksize=100_000)
```

e carregar por blocos.

---

## 93. Full refresh não atômico para o conjunto completo

Cada arquivo possui sua transação, mas o lote inteiro não possui uma transação única.

Isso favorece a continuidade após falhas, porém permite lote parcial.

Em produção, pode ser adotada uma estratégia de troca de schemas ou tabelas.

---

## 94. Auditoria de falha antes da descoberta

Se a falha ocorre antes de `create_batch()`, nenhum lote é registrado.

Uma evolução seria criar o lote logo após a conexão e atualizar `total_files` depois da descoberta.

---

## 95. `SKIPPED` com `row_count = 0`

O registro de arquivo ignorado não recupera a contagem da carga anterior.

Uma evolução seria preencher o número conhecido do último sucesso.

---

## 96. Não existe chave estrangeira do RAW para o lote

As tabelas RAW armazenam `batch_id`, mas o DDL não cria uma `FOREIGN KEY` para `audit.load_batches`.

Isso reduz acoplamento e facilita ingestão, mas permite tecnicamente um `batch_id` sem lote caso alguém faça inserção manual.

Em uma evolução, pode ser criada a chave estrangeira, desde que isso não comprometa o fluxo operacional.

---

## 97. DDL sem ferramenta de migração

A estrutura é criada por um script SQL simples.

Evoluções possíveis:

- Alembic;
- Flyway;
- Liquibase;
- migrações SQL numeradas;
- controle de versão de schema.

---

## 98. Ausência de retenção da cópia física

A RAW armazena os valores, mas o projeto ainda não arquiva uma cópia imutável do CSV em um data lake.

Em uma arquitetura profissional, o arquivo poderia ser copiado para:

```text
landing/
archive/
object storage/
```

com nome ou caminho contendo o `batch_id`.

---

## 99. Ausência de manifesto de anomalias

A Etapa 1 sabe quais erros foram inseridos, mas não cria um manifesto JSON.

Uma evolução poderia gerar:

```text
dados/_manifest.json
```

para testes automatizados.

---

## 100. Ausência de testes automatizados

Podem ser criados testes com `pytest` para validar:

- quantidade de arquivos;
- presença dos metadados;
- repetibilidade do hash;
- comportamento incremental;
- rollback de arquivo;
- detecção de cabeçalho incorreto.

---

# Parte XV — Versionamento

## 101. Arquivos que devem entrar no Git

```text
src/load_raw.py
sql/raw/001_create_raw_tables.sql
sql/raw/002_validate_raw_load.sql
docs/etapa-02-camada-raw.md
```

Os CSVs continuam ignorados:

```gitignore
dados/*.csv
```

---

## 102. Commit sugerido

```powershell
git add src\load_raw.py
git add sql\raw\001_create_raw_tables.sql
git add sql\raw\002_validate_raw_load.sql
git add docs\etapa-02-camada-raw.md

git commit -m "feat: implementa e documenta camada raw rastreável"
git push
```

---

# Parte XVI — Reprodução completa

## 103. Fluxo desde um repositório clonado

```powershell
git clone URL_DO_REPOSITORIO
cd engenharia-dados-projeto-pratico
```

Criar o ambiente:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instalar dependências:

```powershell
python -m pip install -r requirements.txt
```

Criar o `.env`:

```powershell
Copy-Item .env.example .env
```

Editar as credenciais.

Subir o banco:

```powershell
docker compose up -d
```

Gerar os dados:

```powershell
python src\generate_data.py
```

Criar e carregar a RAW:

```powershell
python src\load_raw.py --recreate-tables
```

Validar no DBeaver:

```text
sql/raw/002_validate_raw_load.sql
```

---

# Parte XVII — Checklist final

## 104. Estrutura

- [ ] `src/load_raw.py` existe;
- [ ] `sql/raw/001_create_raw_tables.sql` existe;
- [ ] `sql/raw/002_validate_raw_load.sql` existe;
- [ ] schemas `raw` e `audit` existem.

## 105. Dados

- [ ] 363 arquivos encontrados;
- [ ] todos os tipos de arquivo foram reconhecidos;
- [ ] todos os registros foram carregados;
- [ ] valores inválidos continuam presentes.

## 106. Metadados

- [ ] todas as linhas possuem `source_file`;
- [ ] todas as linhas possuem `source_row_number`;
- [ ] todas as linhas possuem `loaded_at`;
- [ ] todas as linhas possuem `batch_id`;
- [ ] todas as linhas possuem `row_hash`.

## 107. Auditoria

- [ ] o lote foi criado;
- [ ] o lote terminou como `SUCCESS`;
- [ ] existem 363 registros de arquivos na primeira carga;
- [ ] nenhum arquivo terminou como `FAILED`;
- [ ] `total_rows` é 51.993 na configuração padrão.

## 108. Incremental

- [ ] uma segunda execução ignora os mesmos 363 arquivos;
- [ ] a quantidade da RAW não aumenta na execução incremental;
- [ ] um novo `batch_id` é criado.

## 109. Rastreabilidade

- [ ] é possível localizar uma linha pelo `raw_id`;
- [ ] é possível identificar seu arquivo;
- [ ] é possível identificar a linha do CSV;
- [ ] é possível identificar o lote;
- [ ] é possível comparar seu hash.

## 110. Regra da RAW

- [ ] nenhum valor foi corrigido manualmente;
- [ ] nenhuma duplicidade foi removida;
- [ ] nenhuma referência inválida foi apagada;
- [ ] nenhuma regra de negócio foi aplicada na ingestão.

---

## 111. Encerramento da Etapa 2

Ao concluir esta etapa, o projeto passa a possuir uma camada de ingestão rastreável.

Agora é possível responder, para qualquer linha:

```text
De qual arquivo ela veio?
Em qual linha estava?
Quando foi carregada?
Qual execução realizou a carga?
O conteúdo já apareceu antes?
O arquivo já havia sido processado?
A carga do arquivo terminou com sucesso?
```

A RAW torna-se a fonte histórica do que foi recebido.

O próximo passo natural é a criação da camada `staging`, onde serão implementados:

- conversão segura de tipos;
- padronização de textos;
- validação de domínios;
- validação de datas;
- validação de cálculos;
- integridade referencial;
- deduplicação;
- separação entre registros válidos e rejeitados;
- registro detalhado dos motivos de rejeição no schema `audit`.
