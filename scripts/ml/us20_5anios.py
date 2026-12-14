"""US-20 ampliación: simulación de consumo, estadística y regresión.
No lee ni escribe PostgreSQL. Datos 100% ficticios, no mediciones reales.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import matplotlib
matplotlib.use('Agg')  # También funciona en EC2 sin pantalla.
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs' / 'us20_5anios'
START, END = '2021-01-01', '2026-12-31'
SEED = 20
# Los eventos se definen antes de entrenar; no se ajustan buscando un resultado.
EVENTS = {'2026-04-15': 1.70, '2026-07-20': 0.55, '2026-10-15': 1.55}
BLUE, GREEN, RED = '#1166ba', '#13866f', '#c83242'


def generar():
    """4 tanques ficticios, 4 intervalos de 6 horas por día."""
    rng = np.random.default_rng(SEED)
    fechas = pd.date_range(START, END, freq='D')
    filas = []
    for i, fecha in enumerate(fechas):
        # Tendencia moderada, ciclo anual, fin de semana y ruido diario.
        anual = 1 + 0.13 * np.cos(2 * np.pi * (fecha.dayofyear - 10) / 365.25)
        semanal = 1 + 0.09 * (fecha.dayofweek >= 4)
        tendencia = 1 + 0.03 * i / 365.25
        ruido_comun = rng.normal(0, 0.035)
        evento = fecha.strftime('%Y-%m-%d') in EVENTS
        factor = EVENTS.get(fecha.strftime('%Y-%m-%d'), 1.0)
        for tanque, base in enumerate([1800, 2100, 1600, 1900], start=1):
            diario = max(0, base * tendencia * anual * semanal *
                         (1 + ruido_comun + rng.normal(0, 0.045)) * factor)
            # Distribución horaria: los cuatro porcentajes suman 100%.
            for hora, peso in zip([0, 6, 12, 18], [.16, .24, .34, .26]):
                filas.append((fecha + pd.Timedelta(hours=hora),
                              f'PILOTO-T{tanque}', round(diario * peso, 2), evento))
    return pd.DataFrame(filas, columns=['fecha_hora', 'tanque', 'consumo_litros',
                                        'evento_inyectado'])


def agregar(intervalos):
    """Sumar consumos por fecha de la estación, no niveles de stock."""
    d = intervalos.copy()
    d['fecha'] = pd.to_datetime(d['fecha_hora']).dt.normalize()
    assert len(d) == 35056 and not d.duplicated(['fecha_hora', 'tanque']).any()
    assert d['consumo_litros'].ge(0).all()
    assert d.groupby(['fecha', 'tanque']).size().eq(4).all()
    assert d.groupby('fecha')['tanque'].nunique().eq(4).all()
    diario = d.groupby('fecha', as_index=False).agg(
        consumo_litros=('consumo_litros', 'sum'),
        evento_inyectado=('evento_inyectado', 'max'))
    assert diario['fecha'].equals(pd.Series(pd.date_range(START, END), name='fecha'))
    return diario


def variables(fechas):
    """Solo calendario conocido antes de predecir. Sin consumo futuro."""
    f = pd.DatetimeIndex(fechas)
    ang = 2 * np.pi * (f.dayofyear - 10) / 365.25
    x = pd.DataFrame({'dia': (f - pd.Timestamp(START)).days.to_numpy(),
                      'seno_anual': np.sin(ang), 'coseno_anual': np.cos(ang)})
    # Seis indicadores de día de semana; lunes es la referencia.
    for dia in range(1, 7):
        x[f'dia_semana_{dia}'] = (f.dayofweek == dia).astype(int)
    return x


def evaluar(diario):
    # División temporal: nunca barajar los días ni calibrar sobre prueba.
    n = len(diario)
    a = int((diario.fecha < '2025-01-01').sum())
    b = int((diario.fecha < '2026-01-01').sum())
    train, cal, test = diario.iloc[:a], diario.iloc[a:b], diario.iloc[b:]
    assert not train.evento_inyectado.any() and not cal.evento_inyectado.any()
    x = variables(diario.fecha)
    y = diario.consumo_litros.to_numpy()
    modelo = LinearRegression().fit(x.iloc[:a], y[:a])
    simple = LinearRegression().fit(x.iloc[:a][['dia']], y[:a])
    pred = np.maximum(0, modelo.predict(x))
    error_cal = y[a:b] - pred[a:b]
    p95 = float(np.quantile(np.abs(error_cal), .95))
    media_error, sd_error = float(error_cal.mean()), float(error_cal.std(ddof=1))
    assert sd_error > 0
    r = test.copy()
    r['predicho_litros'] = pred[b:]
    r['residuo_litros'] = y[b:] - pred[b:]
    r['z_score'] = (r.residuo_litros - media_error) / sd_error
    r['alerta_p95'] = r.residuo_litros.abs() > p95
    r['alerta_z'] = r.z_score.abs() >= 3
    r['limite_inferior'] = (r.predicho_litros - p95).clip(lower=0)
    r['limite_superior'] = r.predicho_litros + p95
    # Pronóstico de todo 2026, congelado antes de observar sus consumos.
    futuro = r.set_index('fecha')[['consumo_litros','predicho_litros']].resample('MS').sum().reset_index()
    s = diario.iloc[:b].consumo_litros
    m = dict(estacion='Santa Lucía - piloto ficticio', inicio=START, fin=END,
             dias_validos=n, dias_historicos=b, intervalos=35056, intervalos_historicos=b*16, tanques=4, semilla=SEED,
             dias_entrenamiento=a, dias_calibracion=b-a, dias_prueba=n-b,
             fin_entrenamiento=str(train.fecha.iloc[-1].date()),
             fin_calibracion=str(cal.fecha.iloc[-1].date()),
             inicio_prueba=str(test.fecha.iloc[0].date()),
             media_litros=float(s.mean()), mediana_litros=float(s.median()),
             desviacion_litros=float(s.std(ddof=1)), varianza_litros2=float(s.var(ddof=1)),
             p95_consumo_litros=float(s.quantile(.95)),
             mae_litros=float(mean_absolute_error(y[b:], pred[b:])),
             rmse_litros=float(np.sqrt(mean_squared_error(y[b:], pred[b:]))),
             r2=float(r2_score(y[b:], pred[b:])),
             mae_base_litros=float(mean_absolute_error(y[b:], np.full(n-b, y[:a].mean()))),
             mae_lineal_simple=float(mean_absolute_error(y[b:], np.maximum(0, simple.predict(x.iloc[b:][['dia']])))),
             umbral_litros=p95, media_error_cal=media_error, sd_error_cal=sd_error,
             alertas_prueba=int(r.alerta_p95.sum()), alertas_z=int(r.alerta_z.sum()),
             eventos_inyectados=int(r.evento_inyectado.sum()),
             eventos_detectados_p95=int((r.evento_inyectado & r.alerta_p95).sum()),
             eventos_detectados_z=int((r.evento_inyectado & r.alerta_z).sum()),
             alertas_p95_sin_inyeccion=int((~r.evento_inyectado & r.alerta_p95).sum()),
             fecha_prediccion='2026-01-01',
             total_2026_predicho=float(futuro.predicho_litros.sum()),
             total_2026_simulado=float(futuro.consumo_litros.sum()),
             error_total_pct=float(100*(futuro.predicho_litros.sum()/futuro.consumo_litros.sum()-1)))
    return r, futuro, m


def graficos(diario, r, futuro):
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    hist = diario[diario.fecha < '2026-01-01']
    mensual = hist.set_index('fecha').consumo_litros.resample('MS').sum()
    fig, ax = plt.subplots(figsize=(10, 3.7))
    ax.plot(mensual.index, mensual/1000, color=BLUE, lw=2)
    ax.set(ylabel='Miles de litros / mes', title='Consumo mensual · 60 meses simulados')
    ax.grid(alpha=.18); fig.tight_layout(); fig.savefig(OUT/'historico.png', dpi=140); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 3.7))
    ax.hist(hist.consumo_litros, bins=36, color=BLUE, alpha=.8)
    mu, sd = hist.consumo_litros.mean(), hist.consumo_litros.std(ddof=1)
    ax.axvline(mu, color=GREEN, lw=2, label='Media')
    ax.axvline(mu-sd, color=GREEN, ls='--', label='Media ± 1 DE')
    ax.axvline(mu+sd, color=GREEN, ls='--')
    ax.set(xlabel='Litros diarios de la estación', ylabel='Días', title='Distribución del consumo simulado')
    ax.legend(); fig.tight_layout(); fig.savefig(OUT/'distribucion.png', dpi=140); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 3.9))
    ax.plot(r.fecha, r.consumo_litros, color=BLUE, lw=1, label='Simulado')
    ax.plot(r.fecha, r.predicho_litros, color=GREEN, lw=1.5, label='Estimado')
    ax.fill_between(r.fecha, r.limite_inferior, r.limite_superior, color=GREEN, alpha=.14, label='Banda P95 heurística')
    alertas = r[r.alerta_p95]
    ax.scatter(alertas.fecha, alertas.consumo_litros, marker='x', color=RED, label='Alerta P95', zorder=5)
    ax.set(ylabel='Litros/día', title='Evaluación fuera de entrenamiento · conjunto de prueba')
    ax.legend(ncol=2); ax.grid(alpha=.15); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(OUT/'prueba.png', dpi=140); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 3.4))
    x = np.arange(len(futuro))
    ax.bar(x-.19, futuro.consumo_litros/1000, .38, color=BLUE, label='Simulado')
    ax.bar(x+.19, futuro.predicho_litros/1000, .38, color=GREEN, label='Predicho')
    ax.set(ylabel='Miles de litros/mes', title='2026 · predicción congelada frente a simulación')
    ax.set_xticks(x, ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'])
    ax.legend(); ax.grid(axis='y',alpha=.18)
    fig.tight_layout(); fig.savefig(OUT/'pronostico.png', dpi=140); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    intervalos = generar()
    diario = agregar(intervalos)
    resultado, futuro, metricas = evaluar(diario)
    for nombre, df in [('consumo_intervalos', intervalos), ('consumo_diario', diario),
                       ('predicciones_prueba', resultado), ('pronostico_2026_mensual', futuro)]:
        df.to_csv(OUT/f'{nombre}.csv', index=False)
    (OUT/'metricas.json').write_text(json.dumps(metricas, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    graficos(diario, resultado, futuro)
    print(json.dumps(metricas, ensure_ascii=False, indent=2))
    print('OK: simulación de cinco años y prueba 2026 exportada, sin consultar Gold.')


if __name__ == '__main__':
    main()
