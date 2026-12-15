# slt-monitor

Proyecto de práctica. CLI chica en Python (solo librería estándar) que analiza un CSV exportado del monitor de replicación de **SAP SLT** (SAP Landscape Transformation Replication Server, transacción LTRC).

**Qué NO hace:** no se conecta a ningún sistema SAP ni a SLT; trabaja sobre un CSV exportado. El archivo `datos/ejemplo.csv` son datos inventados.

## Formato del CSV

Columnas: `tabla,estado,latencia_seg,registros_pendientes,ultimo_cambio` (fecha ISO 8601).

## Uso

```bash
python3 slt_check.py datos/ejemplo.csv resumen     # totales, latencia promedio/máxima, estados
python3 slt_check.py datos/ejemplo.csv alertas     # tablas en Error/Stopped, latencia o backlog altos
python3 slt_check.py datos/ejemplo.csv tabla BSEG  # detalle de una tabla
python3 slt_check.py datos/ejemplo.csv reporte     # reporte en Markdown
```

Opciones de `alertas`: `--max-latencia` (300 s), `--max-pendientes` (50000), y para detectar tablas sin cambios `--ahora 2026-12-14T10:00:00 --max-inactividad-min 120`. Sale con código 1 si hay alertas (útil en cron o CI), 2 si el CSV es inválido, 3 si la tabla no existe.

## Tests

```bash
python3 -m unittest discover -s tests
```

Requiere Python 3.9+.
