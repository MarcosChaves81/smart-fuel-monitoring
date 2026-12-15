"""US-20: regresión lineal por tanque; no modifica PostgreSQL."""
import argparse
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use('Agg')  # Permite generar imágenes también en EC2 sin pantalla.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[2]
SQL = Path(__file__).with_name('consumo_diario.sql')


def cargar_gold(tank_id):
    # Credenciales locales; nunca se incluyen en código ni en resultados.
    import psycopg
    from dotenv import load_dotenv

    load_dotenv(ROOT / '.env')
    with psycopg.connect(
        host=os.getenv('POSTGRES_HOST') or 'localhost',
        port=os.getenv('POSTGRES_PORT') or '5432',
        dbname=os.environ['US20_DB'],
        user=os.environ['US20_DB_USER'],
        password=os.environ['US20_DB_PASSWORD'],
        options='-c default_transaction_read_only=on',
    ) as con:
        with con.cursor() as cur:
            # Parámetro SQL: no concatenar entradas del usuario.
            cur.execute(SQL.read_text(encoding='utf-8'), (tank_id,))
            filas = cur.fetchall()
    return pd.DataFrame(filas, columns=['fecha', 'consumo_litros', 'ultima_fecha_gold'])


def detectar_anomalia(observado, esperado, umbral):
    # Misma regla para la prueba histórica y la prueba controlada.
    return abs(observado - esperado) > umbral


def entrenar(datos):
    # Orden cronológico y controles básicos del histórico.
    df = datos.copy()
    df['fecha'] = pd.to_datetime(df['fecha'])
    df['consumo_litros'] = pd.to_numeric(df['consumo_litros'])
    df = df.sort_values('fecha').reset_index(drop=True)

    if len(df) < 60:
        raise ValueError('Se requieren al menos 60 días completos y válidos.')
    if df['fecha'].duplicated().any() or df['fecha'].isna().any():
        raise ValueError('Fechas inválidas o repetidas.')
    if not np.isfinite(df['consumo_litros']).all() or (df['consumo_litros'] < 0).any():
        raise ValueError('Consumo inválido.')

    inicio = df['fecha'].min()
    # Usar días calendario reales, sin comprimir los huecos del histórico.
    df['dia'] = (df['fecha'] - inicio).dt.days
    n = len(df)
    a, b = int(n * 0.70), int(n * 0.85)
    train, cal, test = df.iloc[:a], df.iloc[a:b], df.iloc[b:]

    # Entrenar únicamente con el primer 70 %.
    modelo = LinearRegression()
    modelo.fit(train[['dia']], train['consumo_litros'])

    # El consumo no puede ser negativo; aplicar el mismo límite en todas las etapas.
    pred_cal = np.maximum(0, modelo.predict(cal[['dia']]))
    errores_cal = np.abs(cal['consumo_litros'].to_numpy() - pred_cal)
    umbral = float(np.quantile(errores_cal, 0.95))

    # Evaluar una sola vez sobre el último 15 %, sin recalibrar con la prueba.
    resultado = test[['fecha', 'consumo_litros']].copy()
    resultado['predicho_litros'] = np.maximum(0, modelo.predict(test[['dia']]))
    resultado['residuo_litros'] = resultado['consumo_litros'] - resultado['predicho_litros']
    resultado['posible_anomalia'] = detectar_anomalia(
        resultado['consumo_litros'], resultado['predicho_litros'], umbral
    )
    resultado['limite_inferior'] = (resultado['predicho_litros'] - umbral).clip(lower=0)
    resultado['limite_superior'] = resultado['predicho_litros'] + umbral

    y = resultado['consumo_litros']
    p = resultado['predicho_litros']

    # Referencia mínima: predecir siempre el promedio del entrenamiento.
    base = np.full(len(test), train['consumo_litros'].mean())
    ultima_gold = pd.to_datetime(df['ultima_fecha_gold']).max()
    fecha_futura = ultima_gold + pd.Timedelta(days=1)
    x_futuro = pd.DataFrame({'dia': [(fecha_futura - inicio).days]})
    pred_futura = float(max(0, modelo.predict(x_futuro)[0]))

    # Ensayo controlado: dato ficticio, únicamente en memoria; no altera Gold.
    observado_simulado = float(p.iloc[-1] + umbral + 1000)
    assert detectar_anomalia(observado_simulado, float(p.iloc[-1]), umbral)
    assert not detectar_anomalia(float(p.iloc[-1]), float(p.iloc[-1]), umbral)

    metricas = {
        'dias_validos': n,
        'dias_entrenamiento': len(train),
        'dias_calibracion': len(cal),
        'dias_prueba': len(test),
        'fin_entrenamiento': str(train['fecha'].max().date()),
        'fin_calibracion': str(cal['fecha'].max().date()),
        'inicio_prueba': str(test['fecha'].min().date()),
        'mae_litros': float(mean_absolute_error(y, p)),
        'rmse_litros': float(np.sqrt(mean_squared_error(y, p))),
        'r2': float(r2_score(y, p)) if y.nunique() > 1 else None,
        'mae_base_litros': float(mean_absolute_error(y, base)),
        'umbral_litros': umbral,
        'alertas_prueba': int(resultado['posible_anomalia'].sum()),
        'ultima_fecha_gold': str(ultima_gold.date()),
        'ultimo_dia_completo': str(df['fecha'].max().date()),
        'fecha_prediccion': str(fecha_futura.date()),
        'prediccion_litros': pred_futura,
        'prueba_controlada_detectada': True,
    }
    return resultado, metricas


def exportar(resultado, metricas, tank_id):
    carpeta = ROOT / 'outputs' / 'us20' / f'tank_{tank_id}'
    carpeta.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(carpeta / 'predicciones_prueba.csv', index=False)
    (carpeta / 'metricas.json').write_text(
        json.dumps(metricas, indent=2, ensure_ascii=False, allow_nan=False),
        encoding='utf-8',
    )

    # Gráfico del conjunto de prueba, no de los datos de entrenamiento.
    fig, ax = plt.subplots(figsize=(11, 5))
    fechas = resultado['fecha'].to_numpy()
    ax.plot(fechas, resultado['consumo_litros'], label='Observado (estimado en Gold)')
    ax.plot(fechas, resultado['predicho_litros'], '--', label='Esperado (regresión)')
    ax.fill_between(
        fechas,
        resultado['limite_inferior'].to_numpy(),
        resultado['limite_superior'].to_numpy(),
        alpha=0.15,
        label='Banda de alerta',
    )
    alertas = resultado[resultado['posible_anomalia']]
    ax.scatter(
        alertas['fecha'],
        alertas['consumo_litros'],
        marker='x',
        label='Posible anomalía',
        zorder=5,
    )
    ax.set(
        title=f'Tanque {tank_id} — evaluación temporal (datos sintéticos)',
        xlabel='Fecha de cierre de intervalos',
        ylabel='Litros por día',
    )
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(carpeta / 'consumo_y_anomalias.png', dpi=140)
    plt.close(fig)
    return carpeta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tank-id', type=int, required=True)
    args = parser.parse_args()

    resultado, metricas = entrenar(cargar_gold(args.tank_id))
    metricas['tank_id'] = args.tank_id
    carpeta = exportar(resultado, metricas, args.tank_id)
    print(json.dumps(metricas, indent=2, ensure_ascii=False))
    print(f'Resultados: {carpeta}')


if __name__ == '__main__':
    main()
