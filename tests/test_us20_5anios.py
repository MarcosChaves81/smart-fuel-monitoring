"""Pruebas reproducibles de la ampliación; no usa Docker ni Gold."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/ml'))
from us20_5anios import generar, agregar, evaluar, variables, EVENTS

intervalos = generar()
pd.testing.assert_frame_equal(intervalos, generar())  # misma semilla
assert len(intervalos) == 35056
assert set(intervalos.fecha_hora.dt.hour) == {0, 6, 12, 18}
diario = agregar(intervalos)
assert len(diario) == 2191
assert np.isclose(diario.consumo_litros.sum(), intervalos.consumo_litros.sum())
r, futuro, m = evaluar(diario)
assert (m['dias_entrenamiento'], m['dias_calibracion'], m['dias_prueba']) == (1461, 365, 365)
assert m['fin_entrenamiento'] < m['fin_calibracion'] < m['inicio_prueba']
assert set(r.loc[r.evento_inyectado, 'fecha'].dt.strftime('%Y-%m-%d')) == set(EVENTS)
assert r.alerta_p95.equals(r.residuo_litros.abs() > m['umbral_litros'])
assert r.alerta_z.equals(r.z_score.abs() >= 3)
# El modelo y el umbral no pueden depender de los valores observados de prueba.
alterado = diario.copy()
alterado.loc[alterado.fecha >= pd.Timestamp(m['inicio_prueba']), 'consumo_litros'] += 1234
r2, f2, m2 = evaluar(alterado)
np.testing.assert_allclose(r.predicho_litros, r2.predicho_litros)
np.testing.assert_allclose(futuro.predicho_litros, f2.predicho_litros)
assert m['umbral_litros'] == m2['umbral_litros']
assert m['sd_error_cal'] == m2['sd_error_cal']
assert len(futuro) == 12 and futuro.predicho_litros.ge(0).all()
assert futuro.fecha.iloc[0] == pd.Timestamp('2026-01-01')
assert m['dias_historicos'] == 1826 and m['intervalos_historicos'] == 29216
assert m['fin_calibracion'] == '2025-12-31'
assert np.isclose(futuro.predicho_litros.sum(), r.predicho_litros.sum())
assert np.isfinite([m['mae_litros'], m['rmse_litros'], m['r2']]).all()
print('OK: semilla, integridad, agregación, fechas, aislamiento de prueba, alertas y pronóstico.')
