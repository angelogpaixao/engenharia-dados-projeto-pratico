-- ============================================================
-- ETAPA 3 — VALIDAÇÃO DA IDEMPOTÊNCIA
-- ============================================================

-- 1. Estado atual dos arquivos processados
SELECT
    file_name,
    file_hash,
    processed_at,
    row_count,
    status
FROM audit.processed_files
ORDER BY file_name;

-- 2. Resumo da tabela de controle
SELECT
    status,
    COUNT(*) AS arquivos,
    SUM(row_count) AS linhas_registradas
FROM audit.processed_files
GROUP BY status
ORDER BY status;

-- 3. Os dois últimos lotes devem mostrar:
--    primeiro lote: arquivos carregados;
--    segundo lote: zero carregados e todos ignorados.
SELECT
    batch_id,
    started_at,
    finished_at,
    status,
    total_files,
    loaded_files,
    skipped_files,
    failed_files,
    total_rows
FROM audit.load_batches
ORDER BY started_at DESC
LIMIT 2;

-- 4. Contagem atual das tabelas RAW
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

-- 5. Cada arquivo presente na RAW deve possuir controle SUCCESS.
WITH raw_files AS (
    SELECT source_file FROM raw.clientes
    UNION
    SELECT source_file FROM raw.produtos
    UNION
    SELECT source_file FROM raw.vendedores
    UNION
    SELECT source_file FROM raw.pedidos
    UNION
    SELECT source_file FROM raw.itens_pedido
    UNION
    SELECT source_file FROM raw.pagamentos
    UNION
    SELECT source_file FROM raw.estoque
)
SELECT
    raw_files.source_file
FROM raw_files
LEFT JOIN audit.processed_files
  ON audit.processed_files.file_name = raw_files.source_file
 AND audit.processed_files.status = 'SUCCESS'
WHERE audit.processed_files.file_name IS NULL
ORDER BY raw_files.source_file;

-- Resultado esperado da consulta acima: zero linhas.

-- 6. Nenhum controle SUCCESS deve apontar para arquivo ausente na RAW.
WITH raw_files AS (
    SELECT source_file FROM raw.clientes
    UNION
    SELECT source_file FROM raw.produtos
    UNION
    SELECT source_file FROM raw.vendedores
    UNION
    SELECT source_file FROM raw.pedidos
    UNION
    SELECT source_file FROM raw.itens_pedido
    UNION
    SELECT source_file FROM raw.pagamentos
    UNION
    SELECT source_file FROM raw.estoque
)
SELECT
    processed_files.file_name
FROM audit.processed_files AS processed_files
LEFT JOIN raw_files
  ON raw_files.source_file = processed_files.file_name
WHERE processed_files.status = 'SUCCESS'
  AND raw_files.source_file IS NULL
ORDER BY processed_files.file_name;

-- Resultado esperado da consulta acima: zero linhas.