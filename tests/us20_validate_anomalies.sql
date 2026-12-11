-- US-20: Casos de prueba unitarios mediante CTE VALUES (solo lectura)

WITH casos_caida (caso, delta_liters, capacity_liters, quality_flag, refill_detected, esperado) AS (
    VALUES
        ('caida_25pp_ok',           -2500.00, 10000.00, 'OK',               false, true),
        ('caida_normal_5pp',         -500.00, 10000.00, 'OK',               false, false),
        ('caida_con_reposicion',    -2500.00, 10000.00, 'OK',               true,  false),
        ('caida_con_gap',           -2500.00, 10000.00, 'GAP',              false, false),
        ('caida_quality_incident',  -2500.00, 10000.00, 'QUALITY_INCIDENT', false, false),
        ('caida_negative_balance',  -2500.00, 10000.00, 'NEGATIVE_BALANCE', false, false),
        ('caida_reading_conflict',  -2500.00, 10000.00, 'READING_CONFLICT', false, false),
        ('umbral_exacto_20pp',      -2000.00, 10000.00, 'OK',               false, true)
),
casos_zscore (caso, caida_pp, media_pp, desvio_pp, muestras_ok, quality_flag, refill_detected, esperado) AS (
    VALUES
        ('zscore_mayor_3_ok',       3.50, 1.05, 0.50, 100, 'OK',  false, true),
        ('zscore_normal_1_5_ok',    1.80, 1.05, 0.50, 100, 'OK',  false, false),
        ('zscore_con_reposicion',   3.50, 1.05, 0.50, 100, 'OK',  true,  false),
        ('zscore_desvio_cero',      1.05, 1.05, 0.00, 100, 'OK',  false, false)
)
SELECT
    'CAIDA_BRUSCA' AS regla,
    caso,
    esperado,
    (quality_flag = 'OK' AND refill_detected IS FALSE AND (-100.0 * delta_liters / capacity_liters) >= 20) AS obtenido,
    (esperado = (quality_flag = 'OK' AND refill_detected IS FALSE AND (-100.0 * delta_liters / capacity_liters) >= 20)) AS coincide
FROM casos_caida

UNION ALL

SELECT
    'NIVEL_CRITICO' AS regla,
    caso,
    esperado,
    (nivel_pct < 20) AS obtenido,
    (esperado = (nivel_pct < 20)) AS coincide
FROM (
    VALUES
        ('limite_19_99', 19.99, true),
        ('umbral_20_00', 20.00, false),
        ('normal_80_00', 80.00, false)
) AS casos_nivel(caso, nivel_pct, esperado)

UNION ALL

SELECT
    'DESVIO_ESTADISTICO' AS regla,
    caso,
    esperado,
    (quality_flag = 'OK' AND refill_detected IS FALSE AND muestras_ok >= 30 AND desvio_pp > 0 AND ((caida_pp - media_pp) / desvio_pp) >= 3.0) AS obtenido,
    (esperado = (quality_flag = 'OK' AND refill_detected IS FALSE AND muestras_ok >= 30 AND desvio_pp > 0 AND ((caida_pp - media_pp) / desvio_pp) >= 3.0)) AS coincide
FROM casos_zscore;
