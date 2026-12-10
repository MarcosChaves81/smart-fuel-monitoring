import csv
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Busca el .env subiendo desde la carpeta del script hasta la raíz del repo.
load_dotenv()


def insertar(cur, consulta, insercion, clave, litros):
    """Inserta solo si la clave de negocio no existe. Devuelve 1 si insertó, 0 si no."""

    # Evitar redondeos silenciosos.
    if litros != litros.quantize(Decimal('0.01')):
        raise ValueError('Litros con precision superior a dos decimales')

    cur.execute(consulta, clave)
    anterior = cur.fetchone()

    if anterior is not None:
        # Mismo evento con distinto valor: conflicto.
        if Decimal(str(anterior[0])) != litros:
            raise ValueError('Evento existente con litros diferentes')

        # Mismo evento y mismo valor: no duplicar.
        return 0

    cur.execute(insercion, (*clave, litros))
    return 1

def cargar(cur, carpeta):
    nm, nr = 0, 0

    # Primero las reposiciones.
    with open(carpeta / 'refueling_events.csv',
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
    with open(carpeta / 'measurements.csv',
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

def cargar_incidencias(cur, carpeta, batch_id):
    # Contador de incidencias nuevas.
    ni = 0

    # Leer las incidencias generadas por US-10.
    with open(carpeta / 'incidencias_gold.csv',
              encoding='utf-8-sig', newline='') as f:

        for r in csv.DictReader(f):

            # Identificar unívocamente la incidencia.
            clave = (
                batch_id,
                r['event_type'],
                int(r['source_row'])
            )

            # Preparar los datos, respetando los valores nulos.
            datos = (
                int(r['source_id']) if r['source_id'] else None,
                int(r['tank_id']) if r['tank_id'] else None,
                datetime.fromisoformat(r['event_at'])
                if r['event_at'] else None,
                r['reason']
            )

            # Comprobar si la incidencia ya existe.
            cur.execute(
                'SELECT source_id, tank_id, event_at, reason '
                'FROM public.quality_incidents '
                'WHERE batch_id=%s AND event_type=%s AND source_row=%s',
                clave
            )

            anterior = cur.fetchone()

            if anterior is not None:
                # Rechazar una incidencia existente con datos diferentes.
                if anterior != datos:
                    raise ValueError(f'Incidencia en conflicto: {clave}')

                # Si es idéntica, continuar sin duplicarla.
                continue

            # Insertar la nueva incidencia.
            cur.execute(
                'INSERT INTO public.quality_incidents '
                '(batch_id, event_type, source_row, source_id, '
                'tank_id, event_at, reason) '
                'VALUES (%s,%s,%s,%s,%s,%s,%s)',
                (*clave, *datos)
            )

            ni += 1

    return ni
def main():
    # Obtener la configuracion del entorno.
    dbname = os.getenv('US08_DB') or os.environ['POSTGRES_DB']
    carpeta = Path(os.getenv('US08_INPUT_DIR', 'datasets/validated'))
    batch_id = os.getenv('US08_BATCH_ID', '').strip()

    if not batch_id:
        raise ValueError('Debe configurar US08_BATCH_ID')

    # Conectar a PostgreSQL.
    with psycopg.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.environ['POSTGRES_PORT'],
        dbname=dbname,
        user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD']
    ) as con:

        # Ejecutar toda la carga en una sola transaccion.
        with con.cursor() as cur:

            # Establecer la zona horaria.
            cur.execute("SET LOCAL TIME ZONE 'America/Argentina/Cordoba'")

            # Proteger las tres tablas durante la carga.
            cur.execute('LOCK TABLE public.measurements, '
                        'public.refueling_events, '
                        'public.quality_incidents '
                        'IN SHARE ROW EXCLUSIVE MODE')

            # Cargar los eventos aceptados.
            nm, nr = cargar(cur, carpeta)

            # Cargar las incidencias de calidad.
            ni = cargar_incidencias(cur, carpeta, batch_id)

    # Mostrar los resultados despues del commit.
    print(f'Mediciones nuevas: {nm}; '
          f'Reposiciones nuevas: {nr}; '
          f'Incidencias nuevas: {ni}')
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