-- Últimos lotes executados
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

-- Arquivos processados no lote mais recente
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

-- Quantidade total em cada tabela RAW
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

-- Quantidade por arquivo de origem
SELECT
    source_file,
    COUNT(*) AS quantidade,
    MIN(loaded_at) AS primeira_carga,
    MAX(loaded_at) AS ultima_carga,
    COUNT(DISTINCT batch_id) AS lotes
FROM raw.pedidos
GROUP BY source_file
ORDER BY source_file;

-- Exemplo de rastreabilidade de uma linha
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

-- Linhas idênticas detectadas pelo conteúdo recebido
SELECT
    row_hash,
    COUNT(*) AS ocorrencias,
    ARRAY_AGG(source_file ORDER BY source_file) AS arquivos
FROM raw.pedidos
GROUP BY row_hash
HAVING COUNT(*) > 1
ORDER BY ocorrencias DESC;

-- Conferência de metadados obrigatórios
SELECT 'clientes' AS tabela, COUNT(*) AS linhas_sem_rastreabilidade
FROM raw.clientes
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'produtos', COUNT(*)
FROM raw.produtos
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'vendedores', COUNT(*)
FROM raw.vendedores
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'pedidos', COUNT(*)
FROM raw.pedidos
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'itens_pedido', COUNT(*)
FROM raw.itens_pedido
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'pagamentos', COUNT(*)
FROM raw.pagamentos
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL
UNION ALL
SELECT 'estoque', COUNT(*)
FROM raw.estoque
WHERE source_file IS NULL
   OR source_row_number IS NULL
   OR loaded_at IS NULL
   OR batch_id IS NULL
   OR row_hash IS NULL;
