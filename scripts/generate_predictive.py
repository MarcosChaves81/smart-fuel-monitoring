"""US-20: publica los resultados existentes del modelo y consulta alertas Gold.
Ejecutar desde el repositorio. No entrena ni modifica PostgreSQL.
"""
import argparse
import base64
import csv
import html
import io
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def esc(value):
    return html.escape(str(value), quote=True)


def num(value, decimals=0):
    if value is None:
        return 'No disponible'
    return f'{float(value):,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def fecha(value):
    parts = str(value).split('-')
    return '/'.join(reversed(parts)) if len(parts) == 3 else esc(value)


def consultar_alertas(root, args):
    sql = (root / 'database/scripts/06_detect_anomalies.sql').read_text(encoding='utf-8-sig')
    result = subprocess.run([
        'docker', 'exec', '-e', 'PGCLIENTENCODING=UTF8',
        '-e', 'PGOPTIONS=-c default_transaction_read_only=on', args.container,
        'psql', '-X', '-q', '-w', '--csv', '-v', 'ON_ERROR_STOP=1',
        '-U', args.user, '-d', args.database, '-c', sql,
    ], capture_output=True, encoding='utf-8', check=True)
    rows = csv.DictReader(io.StringIO(result.stdout))
    if not {'estacion', 'tanque', 'fecha', 'alerta', 'valor_pct'}.issubset(rows.fieldnames or []):
        raise ValueError('La consulta de alertas no devolvio las columnas esperadas.')
    return list(rows)


def render(m, image, alerts):
    counts = Counter(r['alerta'] for r in alerts)
    baseline = m['mae_base_litros']
    improvement = (baseline - m['mae_litros']) / baseline * 100 if baseline else None
    cards = [
        ('Consumo diario estimado', num(m['prediccion_litros'], 2)+' L', 'Fecha estimada: '+fecha(m['fecha_prediccion'])),
        ('Error absoluto medio', num(m['mae_litros'], 2)+' L', 'MAE · conjunto de prueba'),
        ('Umbral de desviación', num(m['umbral_litros'], 2)+' L', 'Percentil 95 de calibración'),
        ('Desviaciones del modelo', num(m['alertas_prueba']), f"En {m['dias_prueba']} días de prueba · tanque {m['tank_id']}"),
    ]
    card_html = ''.join(f'<article class="card metric"><p>{esc(t)}</p><strong>{esc(v)}</strong><small>{esc(d)}</small></article>' for t,v,d in cards)
    rules = [('NIVEL_CRITICO','Nivel crítico','Menor al 20% · última lectura'),('CAIDA_BRUSCA','Caída brusca','Caída de al menos 20 puntos porcentuales'),('DESVIO_ESTADISTICO','Desvío estadístico','Z-score ≥ 3 por tanque')]
    rule_html = ''.join(f'<article class="card metric"><p>{label}</p><strong>{counts[key]}</strong><small>{desc}</small></article>' for key,label,desc in rules)
    if alerts:
        rows = ''.join('<tr>'+''.join(f'<td>{esc(r[k])}</td>' for k in ('estacion','tanque','fecha','alerta','valor_pct'))+'</tr>' for r in alerts[:20])
        alert_html = f'<p>{len(alerts)} alertas SQL. Se muestran hasta las primeras 20, por fecha descendente. Una medición puede activar más de una regla.</p><div class="tablewrap"><table><thead><tr><th>Estación</th><th>Tanque</th><th>Fecha</th><th>Alerta</th><th>Valor (%) / pp</th></tr></thead><tbody>{rows}</tbody></table></div>'
    else:
        alert_html = '<p class="notice">No se encontraron alertas operativas con las reglas SQL de la US-20 en los datos consultados. Esto no demuestra ausencia de incidentes reales.</p>'
    total = m['dias_validos']
    split = ''.join(f'<div class="segment s{i}" style="flex:{m[key]}" title="{label}: {m[key]} días"></div>' for i,(key,label) in enumerate([('dias_entrenamiento','Entrenamiento'),('dias_calibracion','Calibración'),('dias_prueba','Prueba')]))
    return f'''<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#063b80"><title>Inteligencia predictiva | Smart Fuel Monitoring</title>
<style>
:root{{--navy:#063b80;--dark:#09294c;--muted:#50647b;--line:#dce5ef;--bg:#f1f5fa}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--dark);font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}.wrap{{width:min(1180px,100% - 48px);margin-inline:auto}}header,footer{{background:white;border-block-end:1px solid var(--line)}}.nav{{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-block:16px;flex-wrap:wrap}}.brand{{font-weight:750}}small{{display:block;color:var(--muted);font-size:13px}}.back{{display:inline-flex;align-items:center;min-height:44px;padding:8px 15px;background:var(--navy);border-radius:9px;color:white;text-decoration:none;font-weight:700;font-size:14px}}.back:focus-visible{{outline:3px solid #eab308;outline-offset:3px}}.hero{{background:linear-gradient(120deg,#062b60,#0753a0);color:white;padding:36px 0}}.eyebrow{{font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:#b9d9fc;font-weight:700}}h1{{font-size:clamp(30px,4vw,48px);line-height:1.1;margin:8px 0 12px;letter-spacing:-.035em}}.hero p{{margin:8px 0 0;color:#e0efff}}main{{padding:26px 0 40px}}h2{{font-size:clamp(21px,3vw,27px);margin:0 0 12px;line-height:1.25}}h3{{margin:0 0 8px;font-size:19px}}.grid{{display:grid;gap:14px;grid-template-columns:repeat(4,minmax(0,1fr))}}.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}.card{{min-width:0;background:white;border:1px solid var(--line);border-radius:15px;padding:20px;box-shadow:0 4px 15px #102b4d08}}.metric p{{font-size:14px;color:var(--muted);margin:0 0 8px}}.metric strong{{font-size:clamp(24px,3vw,34px);line-height:1.15;display:block;color:var(--navy);margin-bottom:8px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}}section+section{{margin-top:26px}}.chart{{width:100%;height:auto;display:block}}.chart-note{{font-size:13px;color:var(--muted);margin:8px 0 0}}.two{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;margin-top:14px}}.bar{{display:flex;height:12px;border-radius:8px;overflow:hidden;margin:18px 0 12px}}.s0{{background:#063b80}}.s1{{background:#3895d3}}.s2{{background:#159b83}}.legend{{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:13px;color:var(--muted)}}.dot{{width:9px;height:9px;display:inline-block;margin-right:6px;border-radius:2px}}dl{{display:grid;grid-template-columns:1fr auto;gap:8px 14px;margin:12px 0}}dt{{color:var(--muted);font-size:14px}}dd{{margin:0;font-weight:700;text-align:right;font-variant-numeric:tabular-nums}}.notice{{background:#eaf2fd;border-left:3px solid #1166ba;padding:14px 16px;border-radius:5px;font-size:14px}}.note{{color:var(--muted);font-size:13px}}.tablewrap{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:13px}}td,th{{text-align:left;padding:10px;border-bottom:1px solid var(--line)}}footer{{padding:18px 0;color:var(--muted);font-size:13px}}@media(max-width:850px){{.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}}}@media(max-width:600px){{.wrap{{width:calc(100% - 32px)}}.hero{{padding:26px 0}}.grid,.three,.two{{grid-template-columns:1fr}}.card{{padding:16px}}.nav{{align-items:flex-start}}.brand{{font-size:14px}}.metric strong{{font-size:30px}}}}
</style></head><body><header><div class="wrap nav"><div class="brand">Smart Fuel Monitoring<small>Grupo 13 · Devlights 5.0</small></div><a class="back" href="index.html">← Volver al portal</a></div></header><div class="hero"><div class="wrap"><div class="eyebrow">Inteligencia de datos · US-20</div><h1>Inteligencia predictiva</h1><p>Estimación del consumo y detección de desviaciones.</p><p>Demostración histórica · Datos sintéticos · Gold al {fecha(m['ultima_fecha_gold'])}</p></div></div>
<main class="wrap"><section><h2>Predicción experimental · Tanque {esc(m['tank_id'])}</h2><div class="grid">{card_html}</div></section><section><h2>Consumo observado frente al esperado</h2><article class="card"><img class="chart" alt="Gráfico generado por el modelo: consumo diario estimado en Gold, regresión, banda de alerta y posibles anomalías" src="data:image/png;base64,{image}"><p class="chart-note">Gráfico original del modelo sobre el conjunto de prueba, desde {fecha(m['inicio_prueba'])}. La banda es un umbral heurístico, no un intervalo de confianza.</p></article><div class="two"><article class="card"><h3>Evaluación cronológica</h3><p>{total} días completos y válidos.</p><div class="bar" aria-hidden="true">{split}</div><div class="legend"><span><i class="dot s0"></i>Entrenamiento: {m['dias_entrenamiento']}</span><span><i class="dot s1"></i>Calibración: {m['dias_calibracion']}</span><span><i class="dot s2"></i>Prueba: {m['dias_prueba']}</span></div><p class="note">La regresión se entrena con los días más antiguos; los últimos días se reservan para evaluación.</p></article><article class="card"><h3>Calidad del modelo</h3><dl><dt>MAE de referencia</dt><dd>{num(baseline,2)} L</dd><dt>RMSE</dt><dd>{num(m['rmse_litros'],2)} L</dd><dt>R²</dt><dd>{num(m['r2'],4)}</dd><dt>Mejora del MAE</dt><dd>{num(improvement,2)}%</dd></dl><p class="note">Modelo experimental: comparar con el promedio de entrenamiento. Un R² negativo indica ajuste predictivo limitado frente a la media del conjunto de prueba.</p></article></div></section>
<section><h2>Alertas operativas · Red de estaciones</h2><div class="grid three">{rule_html}</div>{alert_html}<p class="note">SQL consulta el histórico disponible para caídas y desvíos, y la última lectura por tanque para niveles críticos. Estos conteos son independientes de la evaluación predictiva del tanque {esc(m['tank_id'])}. En el mapa, el 20% exacto se clasifica como crítico; la regla SQL usa un límite estrictamente inferior.</p></section><section class="notice"><strong>Alcance de la demostración</strong><br>Las alertas orientan una revisión operativa; no confirman fugas, robos o fallas. Las predicciones no son actuales ni representan toda la red. Datos sintéticos de un proyecto académico independiente.</section></main><footer><div class="wrap">Smart Fuel Monitoring · Grupo 13 · Bootcamp Devlights 5.0</div></footer></body></html>'''


def activar_portal(text):
    old = '<span class="action disabled" aria-disabled="true">Próximamente</span>'
    new = '<a class="action" href="inteligencia_predictiva.html">Abrir inteligencia predictiva <span aria-hidden="true">→</span></a>'
    if 'href="inteligencia_predictiva.html"' in text:
        return text
    if text.count(old) != 1 or text.count('class="module pending-card"') != 1:
        raise ValueError('El index.html no coincide con la version esperada; no se modifico.')
    return (text.replace(old,new).replace('class="module pending-card"','class="module"')
            .replace('<span class="status pending">En integración</span>','<span class="status">Disponible</span>')
            .replace('Explorá el potencial de anticipar necesidades de combustible mediante modelos de datos.','Explorá la estimación de consumo y la detección de desviaciones sobre datos sintéticos.')
            .replace('<li>Apoyo a la planificación</li>','<li>Alertas operativas y estadísticas</li>'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--container', default='postgres')
    p.add_argument('--user', default='fuel_user')
    p.add_argument('--database', default='smart_fuel_us08_review')
    p.add_argument('--tank-id', type=int, default=1)
    args = p.parse_args()
    folder = ROOT / 'outputs/us20' / f'tank_{args.tank_id}'
    metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8-sig'))
    if metrics['tank_id'] != args.tank_id:
        raise ValueError('El identificador de las metricas no coincide con el tanque solicitado.')
    image = base64.b64encode((folder/'consumo_y_anomalias.png').read_bytes()).decode('ascii')
    index = ROOT/'portal/index.html'
    new_index = activar_portal(index.read_text(encoding='utf-8-sig'))
    alerts = consultar_alertas(ROOT,args)
    page = ROOT/'portal/inteligencia_predictiva.html'
    page.write_text(render(metrics,image,alerts), encoding='utf-8')
    index.write_text(new_index,encoding='utf-8')
    print(f'Modulo generado. Alertas SQL: {len(alerts)}. Portal actualizado.')


if __name__ == '__main__':
    main()
