# Projeto Prático de Engenharia de Dados

## 1. Visão geral

Este repositório contém um projeto prático de Engenharia de Dados criado para estudo. O objetivo inicial é construir um ambiente local reproduzível, importar arquivos CSV com erros intencionais, organizar os dados em camadas e preparar a base para processos posteriores de limpeza, validação, transformação e análise.

Nesta etapa inicial foram configurados:

- repositório Git local;
- repositório remoto no GitHub;
- ambiente virtual Python;
- arquivo `requirements.txt`;
- PostgreSQL executado em Docker;
- configuração com Docker Compose;
- arquivo `.env` para credenciais;
- schemas `raw`, `staging`, `mart` e `audit`;
- importação dos arquivos CSV para o schema `raw`;
- teste de conexão com o banco usando Python;
- práticas básicas de segurança e organização do projeto.

## 2. Objetivo da Etapa 0

A Etapa 0 representa a preparação da infraestrutura local do projeto.

Ela é considerada concluída quando:

1. o PostgreSQL inicia com `docker compose up -d`;
2. o banco pode ser acessado pelo DBeaver, pelo terminal ou pelo Python;
3. os schemas `raw`, `staging`, `mart` e `audit` existem;
4. as dependências Python estão isoladas em um ambiente virtual;
5. o projeto está versionado com Git;
6. nenhuma senha está salva diretamente em scripts ou arquivos versionados;
7. os CSVs foram importados para a camada `raw`.

## 3. Arquitetura inicial

```text
Arquivos CSV
    |
    v
Pasta dados/
    |
    v
Docker Desktop
    |
    v
Container PostgreSQL
    |
    +--> schema raw
    +--> schema staging
    +--> schema mart
    +--> schema audit
    |
    v
DBeaver / Python / SQL
```

| Componente | Função |
|---|---|
| Git | Controlar o histórico de alterações |
| GitHub | Armazenar o repositório remoto |
| Python | Executar cargas, validações e transformações |
| Ambiente virtual | Isolar as bibliotecas Python do projeto |
| Docker | Executar o PostgreSQL em ambiente isolado |
| Docker Compose | Descrever e iniciar o serviço |
| PostgreSQL | Armazenar e consultar os dados |
| DBeaver | Acessar o banco graficamente |
| `.env` | Armazenar credenciais e configurações locais |
| `raw` | Receber os dados exatamente como chegaram |
| `staging` | Armazenar dados limpos, tipados e validados |
| `mart` | Armazenar dados preparados para análise |
| `audit` | Armazenar rejeições, erros e controles de carga |

## 4. Pré-requisitos

Instale:

- Git;
- Python 3;
- Docker Desktop;
- WSL 2, no Windows;
- DBeaver;
- Visual Studio Code ou outra IDE;
- GitHub CLI, opcionalmente.

Verificações:

```powershell
git --version
py --version
docker --version
docker compose version
gh --version
```

## 5. Estrutura do projeto

```text
Engenharia de Dados/
├── .env
├── .env.example
├── .gitignore
├── .dockerignore
├── compose.yaml
├── requirements.txt
├── README.md
├── .venv/
├── dados/
│   ├── clientes.csv
│   ├── produtos.csv
│   ├── vendedores.csv
│   ├── pedidos_20260701.csv
│   ├── itens_pedido_20260701.csv
│   ├── pagamentos_20260701.csv
│   └── estoque_20260701.csv
├── sql/
│   ├── init/
│   │   └── 001_create_schemas.sql
│   └── 002_importar_csvs_raw.sql
└── src/
    └── test_connection.py
```

Criação das pastas:

```powershell
cd "C:\Users\angel\Desktop\Engenharia de Dados"

New-Item -ItemType Directory -Force -Path dados
New-Item -ItemType Directory -Force -Path sql
New-Item -ItemType Directory -Force -Path sql\init
New-Item -ItemType Directory -Force -Path src
```

## 6. Git e GitHub

Inicialização local:

```powershell
cd "C:\Users\angel\Desktop\Engenharia de Dados"
git init -b main
git status
```

Configuração de identidade, quando necessária:

```powershell
git config --global user.name "Seu Nome"
git config --global user.email "seu-email@exemplo.com"
```

### `.gitignore`

```gitignore
# Credenciais
.env
.env.*
!.env.example

# Ambiente virtual
.venv/
venv/

# Python
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/

# IDEs
.vscode/
.idea/

# Logs e temporários
*.log
*.tmp

# Sistema operacional
.DS_Store
Thumbs.db
```

Verificação:

```powershell
git check-ignore .env
git status
```

O `.env` não deve aparecer como arquivo a ser commitado.

### Repositório remoto

Nome do repositório:

```text
engenharia-dados-projeto-pratico
```

Remoto utilizado:

```text
https://github.com/angelogpaixao/engenharia-dados-projeto-pratico
```

Configuração:

```powershell
git remote add origin https://github.com/angelogpaixao/engenharia-dados-projeto-pratico
git remote -v
```

Primeiro commit e envio:

```powershell
git add .
git commit -m "chore: prepara ambiente inicial do projeto"
git push -u origin main
```

Se ocorrer `fetch first`:

```powershell
git pull --no-rebase --allow-unrelated-histories origin main
git push -u origin main
```

Criação pelo GitHub CLI, em projetos futuros:

```powershell
gh auth login

gh repo create engenharia-dados-projeto-pratico `
  --public `
  --source=. `
  --remote=origin `
  --push
```

## 7. Ambiente virtual Python

O ambiente virtual isola as bibliotecas deste projeto. Isso evita conflitos com outros projetos que podem utilizar versões diferentes de `pandas`, `SQLAlchemy` ou outras dependências.

Criar:

```powershell
py -m venv .venv
```

Ativar:

```powershell
.\.venv\Scripts\Activate.ps1
```

Confirmar:

```powershell
python -c "import sys; print(sys.executable)"
```

O caminho deve conter:

```text
Engenharia de Dados\.venv\Scripts\python.exe
```

Sair:

```powershell
deactivate
```

Se o PowerShell bloquear a ativação:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 8. Dependências Python

`requirements.txt`:

```text
pandas
psycopg[binary]
python-dotenv
SQLAlchemy
```

| Biblioteca | Uso |
|---|---|
| `pandas` | Leitura, limpeza e transformação |
| `psycopg[binary]` | Conexão Python/PostgreSQL |
| `python-dotenv` | Leitura do `.env` |
| `SQLAlchemy` | Abstração de conexão e execução SQL |

Instalação:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip list
```

Fixar versões:

```powershell
python -m pip freeze > requirements.txt
```

## 9. Variáveis de ambiente

### `.env`

```env
POSTGRES_USER=engenharia
POSTGRES_PASSWORD=SUA_SENHA_REAL
POSTGRES_DB=engenharia_dados
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

### `.env.example`

```env
POSTGRES_USER=engenharia
POSTGRES_PASSWORD=substitua_por_uma_senha_forte
POSTGRES_DB=engenharia_dados
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

O `.env` possui os valores reais e não entra no Git. O `.env.example` entra no Git e documenta as variáveis necessárias.

Nunca grave diretamente no código:

```python
password = "senha_real"
```

Use:

```python
password = os.getenv("POSTGRES_PASSWORD")
```

## 10. Docker e PostgreSQL

O PostgreSQL é o banco de dados. O Docker:

1. baixa a imagem oficial;
2. cria o container;
3. executa o PostgreSQL;
4. publica a porta;
5. monta as pastas de dados e SQL;
6. cria o volume persistente;
7. administra início, parada e recriação;
8. verifica a saúde do serviço.

| Conceito | Significado |
|---|---|
| Imagem | Modelo usado para criar o container |
| Container | Instância em execução |
| Volume | Armazenamento persistente |
| Porta | Canal de acesso ao serviço |
| Compose | Arquivo declarativo do ambiente |

## 11. `compose.yaml`

```yaml
services:
  postgres:
    image: postgres:18
    container_name: postgres_engenharia
    restart: unless-stopped

    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}

    ports:
      - "127.0.0.1:${POSTGRES_PORT:-5432}:5432"

    volumes:
      - postgres_data:/var/lib/postgresql
      - ./dados:/dados:ro
      - ./sql:/sql:ro
      - ./sql/init:/docker-entrypoint-initdb.d:ro

    healthcheck:
      test:
        [
          "CMD-SHELL",
          "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"
        ]
      interval: 5s
      timeout: 5s
      retries: 10

volumes:
  postgres_data:
```

### Explicação dos principais campos

- `image`: versão da imagem oficial;
- `container_name`: nome do container;
- `restart`: política de reinicialização;
- `environment`: variáveis lidas do `.env`;
- `ports`: acesso local ao PostgreSQL;
- `postgres_data`: persistência do banco;
- `./dados:/dados:ro`: CSVs disponíveis no container;
- `./sql:/sql:ro`: scripts SQL disponíveis no container;
- `docker-entrypoint-initdb.d`: scripts automáticos na primeira inicialização;
- `healthcheck`: verifica se o banco aceita conexões.

## 12. Comandos do Docker Compose

Iniciar:

```powershell
docker compose up -d
```

Status:

```powershell
docker compose ps
```

Logs:

```powershell
docker compose logs -f postgres
```

Parar sem remover:

```powershell
docker compose stop
```

Iniciar novamente:

```powershell
docker compose start
```

Remover container preservando volume:

```powershell
docker compose down
```

Recriar:

```powershell
docker compose up -d
```

Apagar container e volume:

```powershell
docker compose down -v
```

`down -v` apaga os dados. Não use sem intenção explícita.

Validar configuração:

```powershell
docker compose config
```

## 13. Inicialização após reiniciar o Windows

```powershell
cd "C:\Users\angel\Desktop\Engenharia de Dados"
docker compose up -d
docker compose ps
```

O Docker Desktop precisa estar em execução.

## 14. Schemas

Arquivo `sql/init/001_create_schemas.sql`:

```sql
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS audit;
```

Executar em volume já existente:

```powershell
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/init/001_create_schemas.sql'
```

### Responsabilidades

- `raw`: dados exatamente como chegaram;
- `staging`: dados limpos, tipados e validados;
- `mart`: dimensões, fatos e indicadores;
- `audit`: erros, rejeições e controles de carga.

Verificação:

```sql
SELECT schema_name
FROM information_schema.schemata
WHERE schema_name IN ('raw', 'staging', 'mart', 'audit')
ORDER BY schema_name;
```

## 15. Acesso ao PostgreSQL

### Terminal

```powershell
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Comandos úteis:

```text
\dn
\dt raw.*
\q
```

### DBeaver

```text
Host: localhost
Porta: 5432
Banco: engenharia_dados
Usuário: engenharia
Senha: definida no .env
```

## 16. Arquivos CSV

### Cadastros

- `clientes.csv`;
- `produtos.csv`;
- `vendedores.csv`.

### Movimentos diários

- `pedidos_20260701.csv`;
- `itens_pedido_20260701.csv`;
- `pagamentos_20260701.csv`;
- `estoque_20260701.csv`.

### Quantidades

| Arquivo | Registros |
|---|---:|
| clientes | 50 |
| produtos | 60 |
| vendedores | 30 |
| pedidos | 100 |
| itens de pedido | 326 |
| pagamentos | 226 |
| estoque | 161 |

## 17. Erros intencionais

### Clientes

- ID duplicado;
- nome vazio;
- CPF/CNPJ vazio;
- estado com três letras;
- data inválida.

### Produtos

- ID duplicado;
- preço negativo;
- estoque mínimo vazio;
- situação desconhecida.

### Vendedores

- ID duplicado;
- nome vazio;
- data inválida;
- comissão negativa;
- situação desconhecida.

### Pedidos

- ID duplicado;
- cliente inexistente;
- vendedor inexistente;
- data inválida;
- data diferente do arquivo;
- status desconhecido;
- forma de pagamento desconhecida;
- parcelas inválidas;
- total inconsistente.

### Itens

- chave composta duplicada;
- pedido inexistente;
- produto inexistente;
- quantidade negativa;
- valor bruto incorreto;
- valor líquido incorreto;
- desconto maior que o bruto;
- custos vazios permitidos.

### Pagamentos

- ID duplicado;
- pedido inexistente;
- parcela zero;
- data inválida;
- pago sem data ou valor;
- pendente com dados de pagamento;
- valor pago negativo;
- status desconhecido;
- forma desconhecida;
- pagamento anterior ao pedido;
- soma das parcelas inconsistente.

### Estoque

- chave composta duplicada;
- produto inexistente;
- data inválida;
- data diferente do arquivo;
- descrição do local vazia;
- quantidade negativa;
- total incorreto;
- custo médio negativo;
- custos vazios permitidos.

## 18. Estratégia da camada `raw`

Na camada `raw`, as colunas foram criadas como `TEXT`.

Exemplo:

```sql
CREATE TABLE raw.clientes (
    cliente_id TEXT,
    nome TEXT,
    cpf_cnpj TEXT,
    tipo_pessoa TEXT,
    cidade TEXT,
    estado TEXT,
    data_cadastro TEXT,
    situacao TEXT
);
```

Isso permite carregar uma data inválida como `2026-02-30`, preservando o conteúdo para análise posterior.

A camada `raw` não deve:

- corrigir dados silenciosamente;
- impor chaves primárias;
- impor chaves estrangeiras;
- aplicar `NOT NULL`;
- rejeitar registros apenas por tipo inválido.

## 19. Importação com `COPY`

Exemplo:

```sql
COPY raw.clientes
FROM '/dados/clientes.csv'
WITH (
    FORMAT CSV,
    HEADER TRUE,
    DELIMITER ',',
    ENCODING 'UTF8'
);
```

| Opção | Função |
|---|---|
| `FORMAT CSV` | Define o formato |
| `HEADER TRUE` | Ignora o cabeçalho |
| `DELIMITER ','` | Define a vírgula |
| `ENCODING 'UTF8'` | Mantém acentuação |

O caminho usado é o caminho interno do container:

```text
/dados/clientes.csv
```

## 20. Script de importação

O arquivo `sql/002_importar_csvs_raw.sql`:

1. cria as tabelas;
2. importa os CSVs;
3. preserva erros;
4. valida quantidades;
5. permite repetir a carga local.

Ele utiliza transação:

```sql
BEGIN;
...
COMMIT;
```

Também utiliza `DROP TABLE IF EXISTS` para recriar tabelas em ambiente de estudo. Essa estratégia não deve ser aplicada indiscriminadamente em produção.

## 21. Conferência dos arquivos no container

```powershell
docker compose exec postgres ls -l /dados
```

Se algum arquivo não aparecer:

1. confirme a pasta `dados`;
2. confira o nome;
3. confira a extensão;
4. confira o volume do Compose;
5. execute `docker compose up -d`.

## 22. Conferência das cargas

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

Amostras:

```sql
SELECT * FROM raw.clientes LIMIT 10;
SELECT * FROM raw.produtos LIMIT 10;
SELECT * FROM raw.vendedores LIMIT 10;
SELECT * FROM raw.pedidos LIMIT 10;
SELECT * FROM raw.itens_pedido LIMIT 10;
SELECT * FROM raw.pagamentos LIMIT 10;
SELECT * FROM raw.estoque LIMIT 10;
```

## 23. Teste de conexão com Python

Arquivo `src/test_connection.py`:

```python
from __future__ import annotations

import os
import sys

import psycopg
from dotenv import load_dotenv


def required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Variável obrigatória ausente: {name}")

    return value


def main() -> int:
    load_dotenv()

    try:
        with psycopg.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=required_env("POSTGRES_DB"),
            user=required_env("POSTGRES_USER"),
            password=required_env("POSTGRES_PASSWORD"),
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    '''
                    SELECT schema_name
                    FROM information_schema.schemata
                    WHERE schema_name IN (
                        'raw',
                        'staging',
                        'mart',
                        'audit'
                    )
                    ORDER BY schema_name
                    '''
                )

                schemas = [row[0] for row in cursor.fetchall()]

        print(f"Schemas encontrados: {', '.join(schemas)}")
        print("Conexão validada com sucesso.")
        return 0

    except Exception as error:
        print(f"Falha na validação: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
```

Executar:

```powershell
.\.venv\Scripts\Activate.ps1
python src\test_connection.py
```

## 24. Boas práticas aplicadas

- credenciais fora do código;
- `.env` ignorado;
- `.env.example` versionado;
- dependências isoladas;
- `requirements.txt` versionado;
- PostgreSQL reproduzível via Compose;
- dados persistentes em volume;
- porta restrita a `127.0.0.1`;
- versão da imagem definida;
- scripts SQL versionados;
- schemas com responsabilidades separadas;
- dados brutos preservados;
- commits descritivos.

## 25. Solução de problemas

### Docker não reconhecido

- abra o Docker Desktop;
- aguarde a inicialização;
- reabra o terminal;
- reinicie o computador;
- confira a instalação.

### Porta 5432 ocupada

No `.env`:

```env
POSTGRES_PORT=5433
```

Depois:

```powershell
docker compose up -d
```

Use `5433` no DBeaver.

### Arquivo não encontrado

```powershell
docker compose exec postgres ls -l /dados
```

### Alteração de senha não aplicada

As variáveis iniciais são usadas quando o volume é criado. Alterar o `.env` não muda automaticamente o usuário existente.

Recriação completa, somente quando puder apagar os dados:

```powershell
docker compose down -v
docker compose up -d
```

### Schemas não executados automaticamente

Scripts em `/docker-entrypoint-initdb.d` só executam em volume vazio.

Execute manualmente:

```powershell
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/init/001_create_schemas.sql'
```

### Ambiente virtual bloqueado

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Push rejeitado

```powershell
git pull --no-rebase --allow-unrelated-histories origin main
git push -u origin main
```

## 26. Checklist final da Etapa 0

### Git

```powershell
git status
git log --oneline
git remote -v
```

Critérios:

- repositório local criado;
- remoto configurado;
- branch `main`;
- pelo menos um commit;
- `.env` fora do histórico.

### Python

```powershell
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python -m pip list
```

Critérios:

- ambiente virtual ativo;
- dependências instaladas;
- `requirements.txt` criado.

### Docker

```powershell
docker compose up -d
docker compose ps
```

Critérios:

- container ativo;
- status saudável;
- volume persistente;
- porta acessível.

### PostgreSQL

```powershell
python src\test_connection.py
```

Critérios:

- conexão funcionando;
- banco e usuário corretos;
- quatro schemas existentes.

### Dados

Critérios:

- clientes: 50;
- produtos: 60;
- vendedores: 30;
- pedidos: 100;
- itens: 326;
- pagamentos: 226;
- estoque: 161.

### Segurança

```powershell
git check-ignore .env
```

Critérios:

- senha somente no `.env`;
- `.env` ignorado;
- `.env.example` versionado.

## 27. Reprodução do ambiente

```powershell
git clone URL_DO_REPOSITORIO
cd engenharia-dados-projeto-pratico

Copy-Item .env.example .env
# Editar a senha no .env

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

docker compose up -d
python src\test_connection.py
```

## 28. Próxima etapa

Com a Etapa 0 concluída, o projeto está pronto para:

- criação das tabelas `staging`;
- validação de tipos;
- deduplicação;
- validação de domínios;
- validação de relacionamentos;
- registro de rejeições em `audit`;
- transformação para dimensões e fatos;
- criação da camada analítica em `mart`.
