-- Solo lectura: consumo de los cuatro intervalos de 6 h de un tanque.
-- Se conserva date_key de Gold: fecha local de cierre del intervalo.
WITH lecturas AS (
    SELECT date_key, measured_at, quality_flag,
           estimated_consumption_liters,
           LAG(measured_at) OVER (ORDER BY measured_at) AS anterior_at
    FROM analytics.fact_measurements
    WHERE tank_id = %s
), diarios AS (
    SELECT date_key,
           SUM(estimated_consumption_liters)::double precision AS consumo_litros
    FROM lecturas
    GROUP BY date_key
    HAVING COUNT(*) = 4
       AND COUNT(*) FILTER (
           WHERE quality_flag = 'OK'
             AND estimated_consumption_liters IS NOT NULL
             AND measured_at - anterior_at = interval '6 hours'
             AND (measured_at AT TIME ZONE 'America/Argentina/Cordoba')::time
                 IN (TIME '00:00', TIME '06:00', TIME '12:00', TIME '18:00')
       ) = 4
)
SELECT date_key, consumo_litros,
       (SELECT MAX(date_key) FROM lecturas) AS ultima_fecha_gold
FROM diarios
ORDER BY date_key;
