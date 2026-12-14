"""Prueba autónoma: no necesita Docker ni PostgreSQL."""
import numpy as np
import pandas as pd
from train_us20 import entrenar, exportar

# Generar una serie artificial reproducible; NO representa datos del proyecto.
rng = np.random.default_rng(20)
fechas = pd.date_range('2025-12-02', periods=364)
y = 700 + 2 * np.arange(len(fechas)) + rng.normal(0, 25, len(fechas))
y[-5] += 1000  # anomalía deliberada en la partición de prueba

serie = pd.DataFrame({
    'fecha': fechas,
    'consumo_litros': y,
    'ultima_fecha_gold': fechas[-1],
})

resultado, metricas = entrenar(serie)
assert resultado.loc[resultado['fecha'] == fechas[-5], 'posible_anomalia'].item()
assert metricas['fin_entrenamiento'] < metricas['inicio_prueba']
assert metricas['mae_litros'] < metricas['mae_base_litros']
assert not resultado['predicho_litros'].lt(0).any()

exportar(resultado, metricas, 'demo')
print('OK: prueba sintética independiente; Gold no fue consultado.')
