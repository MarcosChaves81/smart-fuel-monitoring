import csv
import os
from datetime import datetime
from decimal import Decimal

import psycopg
from dotenv import load_dotenv

# Busca el .env subiendo desde la carpeta del script hasta la raíz del repo.
load_dotenv()


def insertar(cur, consulta, insercion, clave, litros):
    """Inserta solo si la clave de negocio no existe. Devuelve 1 si insertó, 0 si no."""
    cur.execute(consulta, clave)
    anterior = cur.fetchone()
    if anterior is not None:
        # Mismo evento con distinto valor: conflicto, no se sobreescribe.
        if Decimal(str(anterior[0])) != litros:
            raise ValueError('Evento existente con litros diferentes')
        # Mismo evento y mismo valor: reintento, no se duplica.
        return 0
    cur.execute(insercion, (*clave, litros))
    return 1


def cargar(cur):
    nm, nr = 0, 0

    # Primero las reposiciones.
    with open('datasets/incremental/refueling_events.csv',
            encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            clave = (int(r['tank_id']),
                    datetime.fromisoformat(r['refueled_at']))
            litros = Decimal(r['liters_added'])
            if not litros.is_finite() or litros <= 0:
                raise ValueError('Reposición inválida')
            nr += insertar(
                cur,
                'SELECT liters_added FROM public.refueling_events '
                'WHERE tank_id=%s AND refueled_at=%s',
                'INSERT INTO public.refueling_events '
                '(tank_id,refueled_at,liters_added) VALUES (%s,%s,%s)',
                clave, litros)

    # Después las mediciones.
    with open('datasets/incremental/measurements.csv',
            encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            clave = (int(r['sensor_id']),
                    datetime.fromisoformat(r['measured_at']))
            litros = Decimal(r['level_liters'])
            cur.execute(
                'SELECT t.capacity_liters FROM public.sensors s '
                'JOIN public.tanks t ON t.tank_id=s.tank_id '
                'WHERE s.sensor_id=%s', (clave[0],))
            cap = cur.fetchone()
            if (cap is None or not litros.is_finite() or litros < 0
                    or litros > Decimal(str(cap[0]))):
                raise ValueError('Sensor o nivel inválido')
            nm += insertar(
                cur,
                'SELECT level_liters FROM public.measurements '
                'WHERE sensor_id=%s AND measured_at=%s',
                'INSERT INTO public.measurements '
                '(sensor_id,measured_at,level_liters) VALUES (%s,%s,%s)',
                clave, litros)

    return nm, nr


def main():
    dbname = os.getenv('US08_DB') or os.environ['POSTGRES_DB']
    with psycopg.connect(host=os.getenv('POSTGRES_HOST', 'localhost'),
                        port=os.environ['POSTGRES_PORT'],
                        dbname=dbname,
                        user=os.environ['POSTGRES_USER'],
                        password=os.environ['POSTGRES_PASSWORD']) as con:
        # Una sola transacción: confirma al salir bien, revierte si hay excepción.
        with con.cursor() as cur:
            cur.execute('LOCK TABLE public.measurements, '
                        'public.refueling_events IN SHARE ROW EXCLUSIVE MODE')
            nm, nr = cargar(cur)
    print(f'Mediciones nuevas: {nm}; reposiciones nuevas: {nr}')


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        # Mensajes propios del script: no contienen credenciales.
        print(f'Carga cancelada: {exc}')
        raise SystemExit(1) from None
    except Exception as exc:
        # Para el resto solo el tipo de error, nunca la cadena de conexión.
        print(f'Carga cancelada: {type(exc).__name__}')
        raise SystemExit(1) from None