import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_map import tank_status, station_status

casos = {
    "0": "Critico",
    "19.99": "Critico",
    "20": "Seguimiento",
    "50": "Seguimiento",
    "79.99": "Seguimiento",
    "80": "Adecuado",
    "100": "Adecuado",
    "": "Sin datos completos"
}

for nivel, esperado in casos.items():
    resultado = tank_status({"level_pct": nivel})
    assert resultado == esperado, (nivel, resultado, esperado)
    print(f"OK: {nivel or 'Sin datos'} -> {resultado}")

assert station_status([
    {"level_pct": "90"},
    {"level_pct": "10"}
]) == "Critico"

assert station_status([
    {"level_pct": "90"},
    {"level_pct": ""}
]) == "Sin datos completos"

print("OK: todas las pruebas de clasificacion")
