"""Publica el escenario ficticio como HTML estático; no modifica Gold.
Sin argumentos: genera la página. --activar: cambia solo el enlace del portal.
--revertir: recupera el enlace a la US-20 original.
"""
import argparse
import base64
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/us20_5anios'
PORTAL = ROOT / 'portal'
OLD = 'href="inteligencia_predictiva.html"'
NEW = 'href="inteligencia_predictiva_5anios.html"'


def n(value, decimals=0):
    return f'{float(value):,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def esc(v):
    return html.escape(str(v), quote=True)


def imagen(name, alt):
    data = base64.b64encode((OUT/name).read_bytes()).decode('ascii')
    return f'<img src="data:image/png;base64,{data}" alt="{esc(alt)}">'


def tarjetas(items):
    return '<div class="grid">' + ''.join(
        f'<article><small>{esc(label)}</small><strong>{esc(value)}</strong><p>{esc(note)}</p></article>'
        for label, value, note in items) + '</div>'


def tabla(name, columns, alert_only=False):
    with (OUT/name).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    if alert_only:
        rows = [r for r in rows if r['alerta_p95'] == 'True' or r['alerta_z'] == 'True']
    def cell(r, key):
        v = r[key]
        if v in ('True','False'):
            return 'Sí' if v == 'True' else 'No'
        if key == 'fecha':
            return esc(v)
        return n(v, 2 if key == 'z_score' else 0)
    return '<div class="tablewrap"><table><thead><tr>' + ''.join(f'<th>{esc(label)}</th>' for _, label in columns) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join(f'<td>{cell(r,key)}</td>' for key,_ in columns)+'</tr>' for r in rows) + '</tbody></table></div>'


def render(m):
    stats = tarjetas([('Media diaria', n(m['media_litros'])+' L','Histórico 2021–2025'),
        ('Mediana',n(m['mediana_litros'])+' L','Valor central'),
        ('Desviación estándar',n(m['desviacion_litros'])+' L','Dispersión muestral del consumo'),
        ('Percentil 95 del consumo',n(m['p95_consumo_litros'])+' L','95% aproximadamente por debajo'),
        ('Varianza',n(m['varianza_litros2'])+' L²','Dispersión al cuadrado')])
    quality = tarjetas([('MAE', n(m['mae_litros'],2)+' L','Modelo con calendario'),
        ('RMSE',n(m['rmse_litros'],2)+' L','Penaliza errores grandes'),('R²',n(m['r2'],3),'Sobre prueba temporal'),
        ('MAE base',n(m['mae_base_litros'],2)+' L','Promedio de entrenamiento'),
        ('MAE regresión simple',n(m['mae_lineal_simple'],2)+' L','Solo día calendario'),
        ('P95 error absoluto',n(m['umbral_litros'],2)+' L','Calibrado sin usar prueba')])
    alerts = tarjetas([('Alertas P95',str(m['alertas_prueba']),'Días de prueba de 2026'),('Alertas Z-score',str(m['alertas_z']),'|Z| ≥ 3, residuos de calibración'),
        ('Eventos inyectados',str(m['eventos_inyectados']),'Desviaciones ficticias conocidas'),
        ('Eventos detectados P95 / Z',f"{m['eventos_detectados_p95']} / {m['eventos_detectados_z']}",'Cada regla se evalúa por separado'),
        ('Alertas P95 sin inyección',str(m['alertas_p95_sin_inyeccion']),'No equivalen a incidentes reales'),
        ('Desviación de residuos',n(m['sd_error_cal'],2)+' L','Solo calibración; distinta de la del consumo')])
    future = tarjetas([('Consumo anual predicho',n(m['total_2026_predicho'])+' L','Pronóstico congelado antes de 2026'),('Consumo anual simulado',n(m['total_2026_simulado'])+' L','Comparación ficticia, no datos reales'),('Error anual con signo',n(m['error_total_pct'],2)+' %','Diferencia relativa respecto de la simulación')])
    return f'''<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Inteligencia predictiva | Smart Fuel Monitoring</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#eff4fa;color:#09294c;font:16px/1.55 system-ui,sans-serif}}.wrap{{width:min(1120px,calc(100% - 32px));margin:auto}}header{{background:#fff;padding:16px 0}}nav{{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}}a{{color:#0753a0}}.button{{background:#063b80;color:white;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:bold}}.hero{{background:#063b80;color:white;padding:32px 0}}h1{{font-size:clamp(28px,4vw,46px);margin:0}}h2{{font-size:clamp(21px,3vw,28px)}}section{{margin:26px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px}}article,.chart{{background:white;border:1px solid #d9e3ee;border-radius:14px;padding:18px;min-width:0}}small{{color:#53677d}}strong{{display:block;color:#063b80;font-size:clamp(22px,3vw,31px);overflow-wrap:anywhere}}article p{{font-size:13px;color:#53677d;margin:5px 0 0}}img{{display:block;width:100%;height:auto}}.chart{{margin:14px 0}}.notice{{background:#fff;border-left:4px solid #d29a16;padding:14px}}.tablewrap{{overflow-x:auto;background:white;border-radius:10px}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:10px;text-align:left;border-bottom:1px solid #d9e3ee;white-space:nowrap}}footer{{padding:20px 0;color:#53677d}}@media(max-width:600px){{article,.chart{{padding:12px}}}} </style></head><body><header><nav class="wrap"><b>Smart Fuel Monitoring · Grupo 13</b><a class="button" href="index.html">← Volver al portal</a></nav></header><div class="hero"><div class="wrap"><small style="color:#cbe2ff">US-20 · ESTACIÓN PILOTO · SIMULACIÓN</small><h1>Inteligencia predictiva</h1><p>Santa Lucía — escenario completamente ficticio, Historial 2021–2025 y prueba anual 2026.</p><p>4 tanques · 1.826 días históricos + 365 de prueba · 35.056 registros totales.</p></div></div><main class="wrap"><p class="notice">Demostración académica independiente de Gold. Ejercicio retrospectivo ficticio al cierre de 2025; todo 2026 es simulado, incluso fechas futuras. No demuestra desempeño comercial real.</p>
<section><h2>01 · Cinco años de historia</h2><div class="chart">{imagen('historico.png','Consumo mensual simulado durante 60 meses')}</div></section>
<section><h2>02 · Estadística descriptiva</h2>{stats}<div class="chart">{imagen('distribucion.png','Histograma de consumo diario con media y una desviación estándar')}</div></section>
<section><h2>03 · Evaluación de Machine Learning</h2><p>Entrenamiento: {m['dias_entrenamiento']} días hasta {m['fin_entrenamiento']}. Calibración: {m['dias_calibracion']} días hasta {m['fin_calibracion']}. Prueba: {m['dias_prueba']} días desde {m['inicio_prueba']}. Regresión con calendario, sin usar consumos del futuro.</p>{quality}<div class="chart">{imagen('prueba.png','Consumo simulado y estimado en prueba con alertas P95')}</div><p>La banda P95 es heurística, no un intervalo de confianza ni garantía de cobertura futura.</p></section>
<section><h2>04 · Detección de desviaciones</h2>{alerts}<p>Alertas por error absoluto superior al P95 o por Z-score absoluto ≥ 3. Un día puede aparecer en ambas reglas. No prueban fugas ni robos.</p>{tabla('predicciones_prueba.csv',[('fecha','Fecha'),('consumo_litros','Simulado (L)'),('predicho_litros','Estimado (L)'),('z_score','Z-score'),('alerta_p95','P95'),('alerta_z','Z'),('evento_inyectado','Inyectado')],True)}</section>
<section><h2>05 · Apoyo a la planificación</h2>{future}<div class="chart">{imagen('pronostico.png','Comparación mensual del pronóstico 2026 y consumo simulado')}</div>{tabla('pronostico_2026_mensual.csv',[('fecha','Mes'),('predicho_litros','Predicho (L)'),('consumo_litros','Simulado (L)')])}<p>La reposición requiere conocer inventario, capacidad, stock de seguridad y plazo de entrega. No calculamos una orden de compra.</p></section><p><a href="inteligencia_predictiva.html">Consultar US-20 original (datos de Gold)</a></p></main><footer class="wrap">Grupo 13 · Devlights 5.0 · Datos sintéticos</footer></body></html>'''


def cambiar_enlace(origen, destino):
    path = PORTAL/'index.html'
    text = path.read_text(encoding='utf-8-sig')
    if text.count(destino) == 1 and text.count(origen) == 0:
        return
    if text.count(origen) != 1 or text.count(destino) != 0:
        raise ValueError('Enlace inesperado en index.html; no se modificó.')
    path.write_text(text.replace(origen,destino), encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    flags = p.add_mutually_exclusive_group()
    flags.add_argument('--activar',action='store_true')
    flags.add_argument('--revertir',action='store_true')
    args = p.parse_args()
    if args.revertir:
        cambiar_enlace(NEW, OLD)
        print('OK: enlace original restaurado.')
        return
    m = json.loads((OUT/'metricas.json').read_text(encoding='utf-8'))
    PORTAL.mkdir(exist_ok=True)
    (PORTAL/'inteligencia_predictiva_5anios.html').write_text(render(m),encoding='utf-8')
    if args.activar:
        cambiar_enlace(OLD, NEW)
    print('OK: página generada; enlace activado.' if args.activar else 'OK: página generada; index intacto.')


if __name__ == '__main__':
    main()
