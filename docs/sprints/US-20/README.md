# US-20 — Detección de Anomalías y Predicción de Consumo Diario

## 1. Alcance y Arquitectura

Esta historia incorpora un módulo analítico de **solo lectura** sobre la capa **Gold** (`analytics`), sin modificar tablas productivas ni afectar la infraestructura desplegada en AWS:

1. **Módulo Predictivo en Python (`scripts/ml/`):** Estima el consumo diario esperado por tanque mediante **regresión lineal simple** (`LinearRegression`) sobre días calendario reales, calibra un umbral heurístico mediante el **percentil 95 ($P_{95}$)** de los errores absolutos y señala desviaciones inusuales en el conjunto de prueba.
2. **Monitoreo Operativo en SQL / Metabase (`database/scripts/06_detect_anomalies.sql`):** Complementa el análisis con reglas de negocio (nivel crítico $< 20\%$, caída brusca $> 20\text{ pp}$) y desvíos estadísticos individuales por tanque ($Z \ge 3$) ejecutables directamente en PostgreSQL/Metabase.

> **Nota de alcance:** Se trabaja sobre datos sintéticos. Una alerta señala una desviación estadística para priorizar inspección operativa; **no confirma automáticamente una fuga, robo ni falla mecánica**.

## 2. Estructura de Archivos

* `scripts/ml/consumo_diario.sql`: Consulta parametrizada de solo lectura que agrega el consumo diario de un tanque exigiendo exactamente 4 intervalos válidos (`quality_flag = 'OK'`, continuidad de 6 h en horarios `00:00`, `06:00`, `12:00` y `18:00` hora Córdoba).
* `scripts/ml/train_us20.py`: Carga datos desde Gold, realiza la partición cronológica (`70%` entrenamiento / `15%` calibración / `15%` prueba), entrena la regresión, evalúa métricas frente a referencia ingenua, ejecuta un ensayo controlado en memoria y exporta CSV, JSON y PNG.
* `scripts/ml/test_us20.py`: Prueba autónoma reproducible con serie sintética en memoria (sin dependencia de Docker ni PostgreSQL).
* `scripts/ml/requirements-us20.txt`: Dependencias aisladas del módulo (`psycopg[binary]`, `python-dotenv`, `pandas`, `numpy`, `scikit-learn`, `matplotlib`).
* `database/scripts/06_detect_anomalies.sql` y `tests/us20_validate_anomalies.sql`: Consulta analítica de alertas en tiempo real para Metabase y suite de validación unitaria.

## 3. Instrucciones de Ejecución y Reproducibilidad (`CA-06` y `CA-07`)

### Requisitos previos
* Contenedor PostgreSQL activo con la capa Gold cargada (`docker compose up -d postgres`).
* Usuario de solo lectura (`us20_reader` o `metabase_reader`) con `SELECT` únicamente sobre `analytics.fact_measurements` y `analytics.dim_tank`.
* Variables configuradas en `.env` local (no versionado; ver plantilla en `.env.example`):
  * `US20_DB=smart_fuel_db`
  * `US20_DB_USER=us20_reader`
  * `US20_DB_PASSWORD=<clave_local>`

### Ejecución paso a paso
1. Crear entorno virtual aislado e instalar dependencias:
   `python -m venv .venv-us20 && .venv-us20/Scripts/python.exe -m pip install -r scripts/ml/requirements-us20.txt`
2. Ejecutar prueba autónoma sin base de datos:
   `.venv-us20/Scripts/python.exe scripts/ml/test_us20.py`
3. Ejecutar entrenamiento y evaluación sobre Gold para `tank_id = 1`:
   `.venv-us20/Scripts/python.exe scripts/ml/train_us20.py --tank-id 1`

## 4. Resultados Obtenidos (`tank_id = 1` — `LOC01-T1-NS`)

| Métrica / Parámetro | Valor obtenido | Interpretación |
| :--- | :--- | :--- |
| **Días válidos completos (`CA-01`)** | `364` días | 100% de días con 4 intervalos `OK` de 6 h |
| **Partición cronológica (`CA-02`)** | `254` train / `55` cal / `55` test | Sin mezcla aleatoria (`2026-08-12` / `2026-10-06` / `2026-10-07..2026-11-30`) |
| **MAE del modelo (`CA-03`)** | `61,99 L` | Error absoluto medio en el conjunto de prueba |
| **MAE de referencia (promedio train)** | `62,33 L` | La regresión supera levemente al modelo ingenuo |
| **RMSE del modelo** | `75,99 L` | Penaliza desvíos puntuales en el tramo de prueba |
| **$R^2$** | `-0,0194` | Consumo estacionario sin tendencia lineal marcada |
| **Umbral calibrado ($P_{95}$, `CA-04`)** | `153,01 L` | Calculado exclusivamente sobre el 15% de calibración |
| **Alertas detectadas en prueba** | `1` alerta | Observación puntual que excede la banda $[P - 153{,}01,\; P + 153{,}01]$ |
| **Predicción día siguiente (`2026-12-01`)** | `1.832,18 L` | Proyección lineal para el cierre posterior a Gold |

## 5. Limitaciones Declaradas

* **Linealidad simple:** No captura estacionalidad semanal (fines de semana/feriados), promociones ni cambios bruscos de demanda; un $R^2$ cercano a cero es consistente con una demanda diaria estacionaria alrededor de la media.
* **Umbral heurístico:** El percentil 95 de calibración actúa como banda exploratoria de monitoreo, no como intervalo de confianza probabilístico.
* **Ausencia de etiquetas reales (*ground truth*):** Al tratarse de datos sintéticos sin historial verificado de incidentes reales, las alertas no pueden validarse como anomalías verdaderas confirmadas.
* **Alcance por tanque:** La ejecución es local por lotes para un tanque por invocación; la extensión multi-tanque y modelos estacionales quedan planteados como evolución futura.

## 6. Evidencias

* `01-consulta-gold.png`: Verificación de días válidos en Gold para `tank_id = 1`.
* `02-metricas.json`: Métricas completas, fechas de corte y umbral calibrado.
* `03-consumo-y-anomalias.png`: Serie temporal de prueba con consumo observado, recta esperada, banda de alerta y anomalía señalada.
* `04-prueba-controlada.png`: Ejecución exitosa de `test_us20.py` y validación de particiones.
* `01-validacion-y-ejecucion.png` y `02-metabase-alertas.png`: Evidencias complementarias de las reglas SQL en Metabase.
