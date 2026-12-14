# US-20 — Ampliación: estación piloto con cinco años sintéticos

Proyecto académico independiente. Santa Lucía es una ubicación de referencia, no una fuente de datos reales. Cuatro tanques ficticios PILOTO-T1 a T4. Historial 2021–2025; 2026 entero como prueba ficticia independiente. No se toca PostgreSQL ni el módulo US-20 original.

## Reproducción (desde la raíz del repositorio)

```powershell
python -m pip install -r .\scripts\ml\requirements-us20.txt
python .\scripts\ml\us20_5anios.py
python .\tests\test_us20_5anios.py
python .\scripts\generate_predictive_5anios.py
```

Abrir `http://localhost:8000/inteligencia_predictiva_5anios.html` con el servidor local del portal activo. Tras revisar, ejecutar `python .\scripts\generate_predictive_5anios.py --activar`. Reversión: `python .\scripts\generate_predictive_5anios.py --revertir`.

## Metodología

Consumo por intervalo generado con semilla 20, tendencia y calendario. Agregación diaria de la estación. Regresión lineal múltiple con día calendario, ciclo anual y día semanal; comparación con promedio de entrenamiento y regresión simple. Entrenamiento 2021–2024, calibración 2025, prueba 2026. P95 del error absoluto y Z-score de residuos se calibran exclusivamente en 2025. Pronóstico anual congelado antes de observar 2026; comparación diaria y mensual con 2026 simulado. El modelo aprende patrones diseñados en la simulación: no demuestra capacidad de predecir demanda real. Las alertas no prueban fugas ni robos; las bandas no son intervalos de confianza.

## Evidencias del equipo (pendientes de completar en el repositorio)

- `01-generacion.png`: resultado de generación de 1.826 días históricos / 29.216 registros, más 365 días / 5.840 registros de prueba.
- `02-pruebas.png`: resultado de la prueba autónoma.
- `03-modulo.png`: módulo desktop, gráfico y métricas.
- `04-mobile.png`: vista móvil y navegación de regreso.
- `metricas.json`: copia del JSON generado localmente.
- Registrar commit, fecha, revisor y resultado de integración local/AWS.

No incluir `.env`, contraseñas ni datos reales. No presentar esta ampliación como requisito bloqueante de la entrega de US-19.

## Registro de validación
- **Fecha:** 2026-12-14
- **Commit base:** fed7fe2
- **Autor:** Juan Esteban Martinez
- **Revisor:** Marcos Chaves
