BEGIN;

-- Registrar las incidencias de calidad detectadas en cada lote.
CREATE TABLE IF NOT EXISTS public.quality_incidents (
    batch_id text NOT NULL,
    event_type text NOT NULL
        CHECK (event_type IN ('medicion', 'reposicion')),
    source_row bigint NOT NULL,
    source_id integer,
    tank_id integer,
    event_at timestamptz,
    reason text NOT NULL,
    PRIMARY KEY (batch_id, event_type, source_row)
);

COMMIT;