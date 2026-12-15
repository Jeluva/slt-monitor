#!/usr/bin/env python3
"""slt-monitor: analiza un CSV exportado del monitor de replicacion de SAP SLT (LTRC)."""
import argparse
import csv
import sys
from dataclasses import dataclass
from datetime import datetime

ESTADOS_MALOS = {"error", "stopped"}
COLUMNAS = ["tabla", "estado", "latencia_seg", "registros_pendientes", "ultimo_cambio"]


@dataclass
class Tabla:
    nombre: str
    estado: str
    latencia: int
    pendientes: int
    ultimo_cambio: datetime


def cargar(ruta):
    """Lee el CSV y devuelve una lista de Tabla. Falla con ValueError si el formato no es el esperado."""
    with open(ruta, newline="", encoding="utf-8") as f:
        lector = csv.DictReader(f)
        faltan = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
        if faltan:
            raise ValueError("faltan columnas: " + ", ".join(faltan))
        filas = []
        for n, r in enumerate(lector, start=2):
            try:
                filas.append(Tabla(
                    r["tabla"].strip().upper(), r["estado"].strip(),
                    int(r["latencia_seg"]), int(r["registros_pendientes"]),
                    datetime.fromisoformat(r["ultimo_cambio"].strip())))
            except (ValueError, AttributeError) as e:
                raise ValueError(f"linea {n}: {e}") from e
    return filas


def resumen(tablas):
    por_estado = {}
    for t in tablas:
        por_estado[t.estado] = por_estado.get(t.estado, 0) + 1
    activas = [t.latencia for t in tablas if t.estado.lower() == "replicating"]
    return {
        "total": len(tablas),
        "por_estado": por_estado,
        "latencia_prom": round(sum(activas) / len(activas), 1) if activas else 0,
        "latencia_max": max(activas) if activas else 0,
        "pendientes": sum(t.pendientes for t in tablas),
    }


def alertas(tablas, max_latencia=300, max_pendientes=50000, ahora=None, max_inactividad_min=None):
    """Devuelve (tabla, motivo) por cada problema detectado."""
    out = []
    for t in tablas:
        if t.estado.lower() in ESTADOS_MALOS:
            out.append((t.nombre, f"estado {t.estado}"))
        if t.latencia > max_latencia:
            out.append((t.nombre, f"latencia {t.latencia}s > {max_latencia}s"))
        if t.pendientes > max_pendientes and t.estado.lower() == "replicating":
            out.append((t.nombre, f"{t.pendientes} registros pendientes > {max_pendientes}"))
        if ahora and max_inactividad_min is not None:
            mins = (ahora - t.ultimo_cambio).total_seconds() / 60
            if mins > max_inactividad_min:
                out.append((t.nombre, f"sin cambios hace {int(mins)} min"))
    return out


def reporte_md(tablas, al):
    r = resumen(tablas)
    l = ["# Reporte de replicacion SLT", "",
         f"- Tablas: {r['total']}", f"- Latencia promedio (replicando): {r['latencia_prom']}s",
         f"- Latencia maxima: {r['latencia_max']}s", f"- Registros pendientes: {r['pendientes']}", "",
         "## Estados", ""]
    l += [f"- {e}: {n}" for e, n in sorted(r["por_estado"].items())]
    l += ["", "## Alertas", ""]
    l += [f"- **{n}**: {m}" for n, m in al] or ["- Sin alertas"]
    return "\n".join(l) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archivo")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("resumen")
    a = sub.add_parser("alertas")
    a.add_argument("--max-latencia", type=int, default=300)
    a.add_argument("--max-pendientes", type=int, default=50000)
    a.add_argument("--ahora", help="fecha ISO de referencia para detectar inactividad")
    a.add_argument("--max-inactividad-min", type=int)
    t = sub.add_parser("tabla")
    t.add_argument("nombre")
    sub.add_parser("reporte")
    args = p.parse_args(argv)
    try:
        tablas = cargar(args.archivo)
    except (OSError, ValueError) as e:
        print("error:", e, file=sys.stderr)
        return 2
    if args.cmd == "resumen":
        r = resumen(tablas)
        print(f"Tablas: {r['total']}  Pendientes: {r['pendientes']}")
        print(f"Latencia prom/max: {r['latencia_prom']}s / {r['latencia_max']}s")
        for e, n in sorted(r["por_estado"].items()):
            print(f"  {e}: {n}")
    elif args.cmd == "alertas":
        ahora = datetime.fromisoformat(args.ahora) if args.ahora else None
        al = alertas(tablas, args.max_latencia, args.max_pendientes, ahora, args.max_inactividad_min)
        for n, m in al:
            print(f"{n}: {m}")
        return 1 if al else 0
    elif args.cmd == "tabla":
        m = [x for x in tablas if x.nombre == args.nombre.upper()]
        if not m:
            print("tabla no encontrada", file=sys.stderr)
            return 3
        x = m[0]
        print(f"{x.nombre}: {x.estado}, latencia {x.latencia}s, pendientes {x.pendientes}, ultimo cambio {x.ultimo_cambio}")
    else:
        print(reporte_md(tablas, alertas(tablas)), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
