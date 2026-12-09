SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_schema IN ('public', 'analytics')
ORDER BY table_schema, table_name;

SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'analytics'
ORDER BY table_name, ordinal_position;

SELECT conrelid::regclass AS tabla, pg_get_constraintdef(oid) AS regla
FROM pg_constraint
WHERE connamespace = 'analytics'::regnamespace
ORDER BY tabla, regla;

SELECT c.conname, n.nspname AS destino
FROM pg_constraint AS c
JOIN pg_class AS t ON t.oid = c.confrelid
JOIN pg_namespace AS n ON n.oid = t.relnamespace
WHERE c.contype = 'f'
  AND c.connamespace = 'analytics'::regnamespace
  AND n.nspname <> 'analytics';
