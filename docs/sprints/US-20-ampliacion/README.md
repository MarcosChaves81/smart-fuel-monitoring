# US-20 — Ampliación: estación piloto con cinco años sintéticos

Proyecto académico independiente. Santa Lucía es una ubicación de referencia, no una fuente de datos reales. Cuatro tanques ficticios (`PILOTO-T1` a `PILOTO-T4`). Historial 2021–2025 (1.826 días / 29.216 intervalos); año 2026 completo (365 días / 5.840 intervalos) reservado como prueba ficticia independiente (35.056 registros totales). No se toca PostgreSQL/Gold, Metabase, Folium ni el módulo US-20 original.

## Reproducción (desde la raíz del repositorio)

    python -m pip install -r .\scripts\ml\requirements-us20.txt
    python .\scripts\ml\us20_5anios.py
    python .\tests\test_us20_5anios.py
    python .\scripts\generate_predictive_5anios.py

Para vista previa local: abrir `http://localhost:8000/inteligencia_predictiva_5anios.html` con el servidor local activo. La activación del enlace en el portal (`--activar`) y su reversión (`--revertir`) quedan a cargo de la revisión cruzada de US-19.

## Metodología y partición cronológica

- **Generación:** consumo por intervalo generado con `semilla = 20`, tendencia y estacionalidad de calendario; agregación diaria de la estación.
- **Partición estricta:** entrenamiento `2021–2024`, calibración de umbrales `2025`, prueba reservada `2026` (sin fuga de datos hacia entrenamiento ni umbrales).
- **Modelos comparados:** promedio histórico de entrenamiento, regresión lineal simple y regresión lineal múltiple con día calendario, ciclo anual y día semanal.
- **Alertas:** umbral P95 del error absoluto y Z-score de residuos calibrados exclusivamente sobre `2025`.
- **Limitaciones:** el modelo aprende patrones diseñados en una simulación sintética; el `0,19%` corresponde al error del total anual (no a aciertos diarios), las alertas estadísticas no prueban fugas ni robos reales y las bandas no constituyen intervalos de confianza.

## Resultados obtenidos (evaluación 2026)

- **Regresión múltiple con calendario:** `MAE = 340,23 L` | `RMSE = 578,33 L` | `R2 = 0,7106`.
- **Balance anual 2026:** `3.283.316 L` estimados frente a `3.277.238 L` simulados (diferencia anual de `+0,19%`).
- **Detección de alertas:** `3` eventos inyectados detectados y `18` alertas adicionales por umbral P95 (`4` por Z-score).

## Evidencias incluidas en el repositorio

- `01-generacion.png`: consola con la generación del historial (2021–2025) y prueba reservada (2026).
- `02-pruebas.png`: consola con la ejecución de `test_us20_5anios.py` finalizada en `OK`.
- `03-modelo.png`: consumo observado simulado en 2026, predicción y alertas detectadas.
- `04-comparacion.png`: comparación de modelos y totales mensuales/anuales.
- `metricas.json`: métricas completas exportadas por la ejecución validada.

## Registro de validación

- **Fecha:** 2026-12-14
- **Commit de implementación:** `fed7fe2`
- **Autor:** Juan Esteban Martinez
- **Revisor:** Marcos Chaves
