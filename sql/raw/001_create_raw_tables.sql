CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS audit.load_batches (
    batch_id UUID PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL CHECK (
        status IN ('RUNNING', 'SUCCESS', 'PARTIAL', 'FAILED')
    ),
    total_files INTEGER NOT NULL DEFAULT 0,
    loaded_files INTEGER NOT NULL DEFAULT 0,
    skipped_files INTEGER NOT NULL DEFAULT 0,
    failed_files INTEGER NOT NULL DEFAULT 0,
    total_rows BIGINT NOT NULL DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS audit.loaded_files (
    file_load_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES audit.load_batches(batch_id),
    source_file TEXT NOT NULL,
    target_table TEXT NOT NULL,
    file_hash CHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    file_modified_at TIMESTAMPTZ NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL CHECK (
        status IN ('RUNNING', 'SUCCESS', 'SKIPPED', 'FAILED')
    ),
    row_count BIGINT NOT NULL DEFAULT 0,
    error_message TEXT,
    UNIQUE (batch_id, source_file)
);

CREATE INDEX IF NOT EXISTS idx_loaded_files_lookup
    ON audit.loaded_files (source_file, file_hash, status);

CREATE INDEX IF NOT EXISTS idx_loaded_files_batch
    ON audit.loaded_files (batch_id);

CREATE TABLE IF NOT EXISTS raw.clientes (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cliente_id TEXT,
    nome TEXT,
    cpf_cnpj TEXT,
    tipo_pessoa TEXT,
    cidade TEXT,
    estado TEXT,
    data_cadastro TEXT,
    situacao TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.produtos (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    produto_id TEXT,
    descricao TEXT,
    categoria TEXT,
    fornecedor TEXT,
    unidade TEXT,
    preco_custo TEXT,
    preco_venda TEXT,
    estoque_minimo TEXT,
    situacao TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.vendedores (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vendedor_id TEXT,
    nome TEXT,
    equipe TEXT,
    cidade_base TEXT,
    data_admissao TEXT,
    percentual_comissao TEXT,
    situacao TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.pedidos (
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

CREATE TABLE IF NOT EXISTS raw.itens_pedido (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pedido_id TEXT,
    sequencia TEXT,
    produto_id TEXT,
    quantidade TEXT,
    valor_unitario TEXT,
    valor_bruto TEXT,
    valor_desconto TEXT,
    valor_liquido TEXT,
    custo_unitario TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.pagamentos (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pagamento_id TEXT,
    pedido_id TEXT,
    numero_parcela TEXT,
    data_vencimento TEXT,
    data_pagamento TEXT,
    valor_parcela TEXT,
    valor_pago TEXT,
    forma_pagamento TEXT,
    status TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.estoque (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    produto_id TEXT,
    data_estoque TEXT,
    local_id TEXT,
    local_descricao TEXT,
    quantidade_disponivel TEXT,
    quantidade_reservada TEXT,
    quantidade_total TEXT,
    custo_medio TEXT,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    batch_id UUID NOT NULL,
    row_hash CHAR(64) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_raw_clientes_batch
    ON raw.clientes (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_produtos_batch
    ON raw.produtos (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_vendedores_batch
    ON raw.vendedores (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_pedidos_batch
    ON raw.pedidos (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_itens_batch
    ON raw.itens_pedido (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_pagamentos_batch
    ON raw.pagamentos (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_estoque_batch
    ON raw.estoque (batch_id, source_file);

CREATE INDEX IF NOT EXISTS idx_raw_clientes_hash
    ON raw.clientes (row_hash);

CREATE INDEX IF NOT EXISTS idx_raw_pedidos_hash
    ON raw.pedidos (row_hash);
