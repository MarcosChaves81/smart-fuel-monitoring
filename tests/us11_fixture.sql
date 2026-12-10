-- Ejecutar SOLO en smart_fuel_us11_test, con las migraciones aplicadas.
-- Una estacion ficticia, dos tanques y un sensor por tanque.
\set ON_ERROR_STOP on
BEGIN;
INSERT INTO public.locations (name,address,latitude,longitude)
VALUES ('Estacion prueba US11','Direccion ficticia',-27.4692,-58.8306);
INSERT INTO public.tanks (tank_code,capacity_liters,location_id)
VALUES ('T-001',10000,1), ('T-002',10000,1);
INSERT INTO public.sensors (tank_id,sensor_code,sensor_type,status)
VALUES (1,'SENS-001','ULTRASONIC_LEVEL','ACTIVE'),
       (2,'SENS-002','ULTRASONIC_LEVEL','ACTIVE');
-- Las marcas explicitan el horario argentino; no dependen del servidor.
INSERT INTO public.measurements (sensor_id,measured_at,level_liters) VALUES
(1,'2026-01-01 18:00:00-03',8000), -- Primera lectura.
(1,'2026-01-02 00:00:00-03',8500), -- Consumo 1500 con reposicion.
(1,'2026-01-02 06:00:00-03',8000), -- Reposicion rechazada.
(1,'2026-01-02 18:00:00-03',7500), -- Hueco de 12 h.
(1,'2026-01-03 00:00:00-03',7900), -- Balance negativo.
(1,'2026-01-03 06:00:00-03',7800), -- Conflicto tardio.
(1,'2026-01-03 12:00:00-03',7600), -- Intervalo afectado por anterior.
(1,'2026-01-03 18:00:00-03',7400), -- Consumo 200.
(2,'2026-01-01 22:00:00-03',5000); -- Dia local 1, UTC dia 2.
INSERT INTO public.refueling_events (tank_id,refueled_at,liters_added)
VALUES (1,'2026-01-01 21:00:00-03',2000);
-- Simular el contrato de salida US10 persistido por US08.
INSERT INTO public.quality_incidents
(batch_id,event_type,source_row,source_id,tank_id,event_at,reason) VALUES
('demo_us11','reposicion',1,1,1,'2026-01-02 03:00:00-03','Q01_NULO'),
('demo_us11','medicion',2,1,1,'2026-01-03 06:00:00-03','Q02_CONFLICTO_SILVER');
COMMIT;
