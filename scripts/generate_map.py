"""Smart Fuel Monitoring - Grupo 13. Genera el mapa HTML a partir de Gold."""
import argparse
import csv
import html
import io
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

import folium
from folium.plugins import MarkerCluster
from branca.element import MacroElement, Template

# Umbrales de demostracion, modificables si el equipo acuerda otros.
CRITICAL = 20
WARNING = 80
COLORS = {"Critico": "#dc2626", "Seguimiento": "#eab308", "Adecuado": "#16a34a", "Sin datos completos": "#808080"}

# Una fila por tanque; conserva los tanques sin medicion valida.
SQL = """
SELECT t.location_id, t.location_name, t.latitude, t.longitude,
       t.tank_id, t.tank_code, t.capacity_liters,
       m.level_liters, m.level_pct,
       to_char(m.measured_at AT TIME ZONE 'America/Argentina/Buenos_Aires',
               'DD/MM/YYYY HH24:MI') AS measured_local,
       m.measured_at
FROM analytics.dim_tank AS t
LEFT JOIN LATERAL (
    SELECT f.level_liters, f.level_pct, f.measured_at
    FROM analytics.fact_measurements AS f
    WHERE f.tank_id = t.tank_id
      AND f.quality_flag IN ('OK', 'FIRST_READING')
      AND f.level_liters BETWEEN 0 AND t.capacity_liters
      AND f.level_pct BETWEEN 0 AND 100
    ORDER BY f.measured_at DESC, f.measurement_id DESC
    LIMIT 1
) AS m ON TRUE
ORDER BY t.location_id, t.tank_code;
"""


def read_gold(args):
    # psql se ejecuta dentro del contenedor existente. No se guardan claves.
    cmd = ["docker", "exec", "-e", "PGCLIENTENCODING=UTF8", args.container,
           "psql", "-X", "-q", "-w", "--csv", "-v", "ON_ERROR_STOP=1",
           "-U", args.user, "-d", args.database, "-c", SQL]
    result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", check=True)
    return list(csv.DictReader(io.StringIO(result.stdout)))


def number(value, digits=0):
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def escape(value):
    return html.escape(str(value), quote=True)


def tank_status(row):
    if not row["level_pct"]:
        return "Sin datos completos"
    pct = float(row["level_pct"])
    if pct < CRITICAL:
        return "Critico"
    if pct < WARNING:
        return "Seguimiento"
    return "Adecuado"


def station_status(rows):
    states = {tank_status(row) for row in rows}
    # Un tanque critico tiene prioridad, incluso con datos faltantes en otros.
    for state in ("Critico", "Sin datos completos", "Seguimiento", "Adecuado"):
        if state in states:
            return state


# Fuente oficial: Georef / IGN. Solo se guarda la geometria de Corrientes.
BOUNDARY_URLS = (
    "https://apis.datos.gob.ar/georef/api/v2.0/provincias.geojson",
    "https://apis.datos.gob.ar/georef/api/provincias.geojson",
)


def province_geometry(data):
    features = data.get("features", []) if data.get("type") == "FeatureCollection" else [data]
    for feature in features:
        properties = feature.get("properties") or {}
        if str(properties.get("id", "")) == "18" or str(properties.get("nombre", "")).casefold() == "corrientes" or str(properties.get("nam", "")).casefold() == "corrientes":
            geom = feature.get("geometry") or {}
            if geom.get("type") in ("Polygon", "MultiPolygon") and geom.get("coordinates"):
                return geom
    raise ValueError("No se encontro el poligono de Corrientes en Georef.")


def load_boundary(path):
    if path.exists():
        return province_geometry(json.loads(path.read_text(encoding="utf-8")))
    print("Descargando limite oficial de Corrientes (solo la primera vez)...")
    errors = []
    for url in BOUNDARY_URLS:
        try:
            req = Request(url, headers={"User-Agent": "SmartFuelMonitoring/1.0 (proyecto academico Devlights)"})
            with urlopen(req, timeout=20) as response:
                geom = province_geometry(json.load(response))
            path.parent.mkdir(parents=True, exist_ok=True)
            feature = {"type": "Feature", "properties": {"id": "18", "nombre": "Corrientes", "fuente": url}, "geometry": geom}
            path.write_text(json.dumps(feature, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            return geom
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(str(exc))
    raise SystemExit("No se pudo descargar el limite oficial de Corrientes. " + " | ".join(errors) + "\nNo se modifico el HTML anterior.")


def province_layers(mapa, geom):
    # GeoJSON usa [longitud, latitud]. Leaflet dibuja los huecos con evenodd.
    polygons = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    # Una mascara opaca tapa el mapa exterior y deja visible solo la provincia.
    outer = [[-179.99, -85], [179.99, -85], [179.99, 85], [-179.99, 85], [-179.99, -85]]
    mask = [[outer] + [poly[0] for poly in polygons]]
    mask.extend([ring] for poly in polygons for ring in poly[1:])
    folium.GeoJson({"type": "MultiPolygon", "coordinates": mask},
                   style_function=lambda _: {"stroke": False, "fillColor": "#e8eef5", "fillOpacity": 1, "fillRule": "evenodd", "interactive": False}).add_to(mapa)
    folium.GeoJson(geom, style_function=lambda _: {"color": "#004b96", "weight": 2.5, "fillOpacity": 0, "interactive": False}).add_to(mapa)
    coords = [point for poly in polygons for point in poly[0]]
    return [[min(p[1] for p in coords), min(p[0] for p in coords)], [max(p[1] for p in coords), max(p[0] for p in coords)]]


def popup(rows, status):
    valid = [r for r in rows if r["level_pct"] and r["level_liters"]]
    capacity = sum(float(r["capacity_liters"]) for r in rows)
    stock = sum(float(r["level_liters"]) for r in valid)
    complete = len(valid) == len(rows)
    occupancy = number(100 * stock / capacity, 1) + "%" if complete and capacity else "Sin datos completos"
    stock_label = number(stock) + " L" if valid else "Sin datos"
    if valid and not complete:
        stock_label += " (parcial)"
    items = []
    for r in rows:
        value = float(r["level_pct"]) if r["level_pct"] else None
        pct = number(value, 1) + "%" if value is not None else "Sin datos"
        color = COLORS[tank_status(r)]
        level = number(float(r["level_liters"])) + " L" if r["level_liters"] else "—"
        width = max(0, min(100, value or 0))
        items.append(f'''<div style="margin:10px 0">
          <div style="display:flex;justify-content:space-between;gap:8px;font-size:12px">
          <b>{escape(r['tank_code'])}</b><span>{level} &nbsp; <b style="color:{'#926600' if color == '#eab308' else color}">{pct}</b></span></div>
          <div style="height:9px;background:#e8edf3;border-radius:8px;margin:5px 0;overflow:hidden"><div style="height:100%;width:{width}%;background:{color};border-radius:8px"></div></div>
          <div style="font-size:10px;color:#64748b">{escape(r['measured_local'] or 'Sin medición válida')}</div></div>''')
    label = {"Critico": "Atención prioritaria", "Seguimiento": "Requiere seguimiento", "Adecuado": "Nivel adecuado", "Sin datos completos": "Información incompleta"}[status]
    def metric(label, val):
        return f'<div style="background:#f1f5f9;padding:9px;border-radius:8px"><div style="font-size:10px;color:#475569">{label}</div><b style="font-size:16px;color:#003b83">{val}</b></div>'
    return f'''<div class="sfm-station-popup" style="font:13px Arial,sans-serif;color:#172b45;width:min(320px,70vw);max-height:65vh;overflow:auto">
      <div style="background:#003b83;color:white;padding:13px;border-radius:9px">
        <div style="font-size:10px;color:#d6e6ff;letter-spacing:.4px">SMART FUEL MONITORING · GRUPO 13</div>
        <h3 style="font-size:16px;line-height:1.25;margin:8px 0">{escape(rows[0]['location_name'])}</h3>
        <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{COLORS[status]};margin-right:5px"></span>{label}
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:10px 0">
      {metric('Stock registrado', stock_label)}{metric('Ocupación ponderada', occupancy)}
      {metric('Capacidad total', number(capacity) + ' L')}{metric('Tanques informados', f'{len(valid)} de {len(rows)}')}</div>
      <b style="color:#003b83">Estado de los tanques</b>{''.join(items)}
      <div style="border-top:1px solid #e2e8f0;padding-top:8px;font-size:10px;color:#64748b">Datos sintéticos · Horario argentino</div></div>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--container", default="postgres")
    parser.add_argument("--database", default="smart_fuel_us08_review")
    parser.add_argument("--user", default="fuel_user")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent.parent / "portal" / "mapa_operativo.html")
    parser.add_argument("--boundary", type=Path, default=Path(__file__).resolve().parent / "corrientes.geojson")
    args = parser.parse_args()
    try:
        rows = read_gold(args)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"No se pudo consultar Gold:\n{exc.stderr}") from exc
    if not rows:
        raise SystemExit("Gold no contiene tanques.")
    stations = defaultdict(list)
    for row in rows:
        stations[row["location_id"]].append(row)
    points = []
    counts = dict.fromkeys(COLORS, 0)
    geom = load_boundary(args.boundary)
    polygons = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    coords_all = [point for poly in polygons for point in poly[0]]
    south, north = min(p[1] for p in coords_all), max(p[1] for p in coords_all)
    west, east = min(p[0] for p in coords_all), max(p[0] for p in coords_all)
    mapa = folium.Map(location=[(south+north)/2, (west+east)/2], tiles="OpenStreetMap",
                      control_scale=True, zoom_start=7, min_zoom=5, max_zoom=19,
                      max_bounds=True, min_lat=south-3, max_lat=north+3,
                      min_lon=west-5, max_lon=east+5, max_bounds_viscosity=1.0)
    bounds = province_layers(mapa, geom)
    cluster = MarkerCluster(show_coverage_on_hover=False, spiderfy_on_max_zoom=True,
        max_cluster_radius=36, icon_create_function="""function(cluster) {
          return L.divIcon({html: '<div style="background:#003b83;border:3px solid white;border-radius:50%;width:34px;height:34px;line-height:28px;text-align:center;color:white;font-weight:bold;box-shadow:0 2px 6px #0004">'+cluster.getChildCount()+'</div>',className:'sfm-cluster',iconSize:[34,34]});
        }""").add_to(mapa)
    for group in stations.values():
        coords = [float(group[0]["latitude"]), float(group[0]["longitude"])]
        if not (-90 <= coords[0] <= 90 and -180 <= coords[1] <= 180):
            raise SystemExit(f"Coordenadas invalidas: {group[0]['location_name']}")
        points.append(coords)
        status = station_status(group)
        counts[status] += 1
        color = COLORS[status]
        folium.Marker(coords, icon=folium.DivIcon(icon_size=(18, 18), icon_anchor=(9, 9),
            class_name="sfm-dot", html=f'<div style="width:18px;height:18px;border-radius:50%;background:{color};border:2px solid white;box-shadow:0 1px 5px #0005"></div>'),
            tooltip=folium.Tooltip(escape(group[0]["location_name"]) + " · " + status),
            popup=folium.Popup(popup(group, status), max_width=355)).add_to(cluster)
    mapa.fit_bounds(bounds, padding=(35, 35), max_zoom=12)
    latest = max((r for r in rows if r["measured_at"]), key=lambda r: r["measured_at"], default=None)
    latest_label = escape(latest["measured_local"]) if latest else "Sin datos"
    labels = {"Critico": "Críticas", "Seguimiento": "En seguimiento", "Adecuado": "Adecuadas", "Sin datos completos": "Datos incompletos"}
    legends = "".join(f'<div class="sfm-stat"><span><i style="background:{c}"></i>{labels[s]}</span><b>{counts[s]}</b></div>' for s, c in COLORS.items())
    legend = f'''<style>
    .sfm-panel{{position:fixed;top:16px;right:16px;z-index:1000;background:#fff;border-radius:13px;box-shadow:0 4px 20px #102b4d30;font:13px Arial,sans-serif;color:#172b45;width:250px;max-width:calc(100vw - 70px);max-height:calc(100vh - 42px);overflow:auto}}
    .sfm-head{{background:#003b83;color:#fff;padding:15px 16px;border-radius:13px 13px 0 0}}
    .sfm-body{{padding:14px 16px}} .sfm-stat{{display:flex;justify-content:space-between;align-items:center;margin:9px 0}}
    .sfm-stat i{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px}}
    .sfm-small{{font-size:11px;color:#475569;line-height:1.5}}
    .sfm-toggle{{display:none}}
    .sfm-back{{position:fixed;top:10px;left:10px;z-index:1001;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:8px 13px;box-sizing:border-box;border-radius:9px;background:#003b83;color:white!important;text-decoration:none!important;font:600 13px Arial,sans-serif;box-shadow:0 2px 8px #102b4d30}}
    .sfm-back:hover{{background:#0755a0}} .sfm-back:focus-visible{{outline:3px solid #1874cf;outline-offset:3px}}
    .leaflet-top.leaflet-left .leaflet-control-zoom{{margin-top:64px}}
    @media(max-width:600px){{
      .sfm-panel{{top:auto;bottom:calc(30px + env(safe-area-inset-bottom, 0px));left:0;right:0;margin-inline:auto;width:245px;max-width:calc(100vw - 24px);max-height:calc(100dvh - 55px)}}
      .sfm-head{{padding:0;border-radius:13px;}}
      .sfm-head-desktop{{display:none}}
      .sfm-toggle{{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;border:0;background:transparent;color:white;text-align:left;padding:10px 12px;font:inherit;cursor:pointer}}
      .sfm-toggle strong{{display:block;font-size:13px}} .sfm-toggle small{{display:block;color:#d6e6ff;font-size:11px;margin-top:3px}}
      .sfm-toggle:focus-visible{{outline:2px solid #fff;outline-offset:-4px}}
      .sfm-body{{display:none;padding:12px;max-height:55dvh;overflow:auto}}
      .sfm-panel.sfm-expanded .sfm-body{{display:block}}
      .sfm-panel.sfm-expanded .sfm-head{{border-radius:13px 13px 0 0}}
      .sfm-station-popup{{max-height:calc(100dvh - 160px) !important}}
    }}
    </style>
    <a class="sfm-back" href="./index.html"><span aria-hidden="true">←</span> Volver al portal</a>
    <div class="sfm-panel" id="sfm-panel"><div class="sfm-head"><div class="sfm-head-desktop"><div style="font-size:10px;letter-spacing:1px;color:#d6e6ff">GRUPO 13 · CORRIENTES</div><b style="font-size:19px;display:block;margin:5px 0">Smart Fuel Monitoring</b>Mapa operativo</div>
    <button type="button" class="sfm-toggle" id="sfm-toggle" aria-expanded="false" aria-controls="sfm-body"><span><strong>Smart Fuel Monitoring</strong><small>{len(stations)} estaciones · {len(rows)} tanques</small><small id="sfm-toggle-label">Ver indicadores</small></span><span aria-hidden="true" id="sfm-toggle-arrow">▴</span></button></div>
    <div class="sfm-body" id="sfm-body"><div style="display:flex;gap:16px;margin-bottom:12px"><div><b style="font-size:25px;color:#003b83">{len(stations)}</b><br>Estaciones</div><div><b style="font-size:25px;color:#003b83">{len(rows)}</b><br>Tanques</div></div>
    <b>Estado de la red</b>{legends}<hr style="margin:11px 0">
    <details><summary style="cursor:pointer;color:#003b83">Cómo leer el mapa</summary><div class="sfm-small" style="margin-top:6px">Rojo: tanque &lt; {CRITICAL}%<br>Amarillo: tanque desde {CRITICAL}% hasta menos de {WARNING}% sin críticos ni datos faltantes.<br>Verde: todos &ge; {WARNING}%<br>Gris: datos incompletos sin crítico conocido.<br>Círculo azul: grupo de estaciones, no estado. Hacé clic para ampliar.</div></details>
    <hr style="margin:11px 0"><div class="sfm-small">Último registro válido<br><b>{latest_label}</b><br>Datos sintéticos · No monitoreo en vivo.<br>Límite: Georef / IGN.</div></div></div>'''
    mapa.get_root().html.add_child(folium.Element(legend))
    # En celular, el panel empieza plegado y el mapa aprovecha el ancho.
    # El ajuste de zoom y encuadre se ejecuta despues de crear las capas.
    mobile = MacroElement()
    mobile._name = "MobileLayout"
    mobile.bounds = bounds
    mobile.cluster_name = cluster.get_name()
    mobile._template = Template("""{% macro script(this, kwargs) %}
    (function() {
      var map = {{ this._parent.get_name() }};
      var cluster = {{ this.cluster_name }};
      var panel = document.getElementById('sfm-panel');
      var toggle = document.getElementById('sfm-toggle');
      var media = window.matchMedia('(max-width: 600px)');
      function setExpanded(expanded) {
        panel.classList.toggle('sfm-expanded', expanded);
        toggle.setAttribute('aria-expanded', String(expanded));
        document.getElementById('sfm-toggle-label').textContent = expanded ? 'Ocultar indicadores' : 'Ver indicadores';
        document.getElementById('sfm-toggle-arrow').textContent = expanded ? '▾' : '▴';
      }
      toggle.addEventListener('click', function() {setExpanded(!panel.classList.contains('sfm-expanded'));});
      function layout() {
        setExpanded(false);
        map.invalidateSize({pan: false});
        map.options.zoomSnap = media.matches ? 0.25 : 1;
        // Reservar espacio para el panel inferior al abrir una estacion.
        cluster.eachLayer(function(marker) {
          var popup = marker.getPopup();
          if (popup) {
            popup.options.autoPanPaddingTopLeft = media.matches ? L.point(8, 64) : null;
            popup.options.autoPanPaddingBottomRight = media.matches ? L.point(8, panel.offsetHeight + 42) : null;
          }
        });
        if (media.matches) {
          map.fitBounds({{ this.bounds | tojson }}, {paddingTopLeft: [12, 64], paddingBottomRight: [12, panel.offsetHeight + 42], maxZoom: 12});
        } else {
          map.fitBounds({{ this.bounds | tojson }}, {padding: [35, 35], maxZoom: 12});
        }
      }
      if (media.matches) layout();
      media.addEventListener('change', layout);
      map.on('popupopen', function() {if (media.matches) setExpanded(false);});
    })();
    {% endmacro %}""")
    mobile.add_to(mapa)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    mapa.save(str(args.output))
    print(f"Mapa generado: {args.output.resolve()}")
    print(f"Estaciones: {len(stations)} | Tanques: {len(rows)}")
    print(" | ".join(f"{state}: {count}" for state, count in counts.items()))


if __name__ == "__main__":
    main()
