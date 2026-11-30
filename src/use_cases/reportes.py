"""PBI-11 · Indicadores del negocio, avisos y exportación de reportes."""

import csv
import io
from collections import Counter
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain import estados as E
from src.infrastructure.models import Bitacora, Cita, Cliente, Encuesta, Pago, Repuesto, Servicio, Usuario

MESES = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic")


def _uno(s: Session, q) -> float:
    return s.scalar(q) or 0


def resumen(s: Session, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    inicio_mes = date(hoy.year, hoy.month, 1)
    servicios = list(s.scalars(select(Servicio)))
    activos = [x for x in servicios if E.es_activo(x.estado)]
    por_cobrar = round(sum(x.saldo for x in servicios if x.estado in (E.REPARACION, E.LISTO)), 2)
    return {
        "activos": len(activos),
        "total_servicios": len(servicios),
        "sin_tecnico": sum(1 for x in activos if x.tecnico_id is None),
        "por_aprobar": sum(1 for x in activos if x.estado == E.ESPERA),
        "listos": sum(1 for x in activos if x.estado == E.LISTO),
        "entregados_mes": sum(1 for x in servicios if x.estado == E.ENTREGADO and x.fecha_entrega and x.fecha_entrega >= inicio_mes),
        "ingresos_mes": round(_uno(s, select(func.sum(Pago.monto)).where(Pago.estado == "Verificado", Pago.fecha >= inicio_mes)), 2),
        "ingresos_total": round(_uno(s, select(func.sum(Pago.monto)).where(Pago.estado == "Verificado")), 2),
        "por_cobrar": por_cobrar,
        "pagos_por_verificar": int(_uno(s, select(func.count()).select_from(Pago).where(Pago.estado == "Verificando"))),
        "stock_bajo": int(_uno(s, select(func.count()).select_from(Repuesto).where(Repuesto.stock <= Repuesto.stock_minimo))),
        "clientes": int(_uno(s, select(func.count()).select_from(Cliente))),
        "satisfaccion": round(_uno(s, select(func.avg(Encuesta.puntaje))), 1),
        "citas_hoy": int(_uno(s, select(func.count()).select_from(Cita).where(Cita.fecha == hoy, Cita.estado == "Confirmada"))),
    }


def servicios_por_estado(s: Session) -> dict[str, int]:
    filas = dict(s.execute(select(Servicio.estado, func.count()).group_by(Servicio.estado)).all())
    return {e: int(filas.get(e, 0)) for e in E.TODOS}


def ingresos_por_mes(s: Session, meses: int = 6, hoy: date | None = None) -> list[tuple[str, float]]:
    hoy = hoy or date.today()
    claves = []
    a, m = hoy.year, hoy.month
    for _ in range(meses):
        claves.append((a, m))
        a, m = (a, m - 1) if m > 1 else (a - 1, 12)
    claves.reverse()
    total = Counter()
    for p in s.scalars(select(Pago).where(Pago.estado == "Verificado")):
        total[(p.fecha.year, p.fecha.month)] += p.monto
    return [(f"{MESES[m - 1]} {str(a)[2:]}", round(total[(a, m)], 2)) for a, m in claves]


def equipos_mas_atendidos(s: Session, limite: int = 6) -> list[tuple[str, int]]:
    c = Counter(x.equipo.tipo for x in s.scalars(select(Servicio)))
    return c.most_common(limite)


def rendimiento_tecnicos(s: Session) -> list[dict]:
    filas = []
    for t in s.scalars(select(Usuario).where(Usuario.rol == "Tecnico").order_by(Usuario.nombres)):
        sv = list(s.scalars(select(Servicio).where(Servicio.tecnico_id == t.id)))
        notas = [x.encuesta.puntaje for x in sv if x.encuesta]
        filas.append(
            {
                "tecnico": t.nombre_completo,
                "activos": sum(1 for x in sv if E.es_activo(x.estado)),
                "entregados": sum(1 for x in sv if x.estado == E.ENTREGADO),
                "facturado": round(sum(x.pagado for x in sv), 2),
                "satisfaccion": round(sum(notas) / len(notas), 1) if notas else None,
            }
        )
    return filas


def avisos(s: Session, usuario: Usuario | None) -> list[dict]:
    """Avisos de la campana según el rol. `destino` es una clave de pantalla que la interfaz traduce."""
    if usuario is None:
        return []
    out = []
    if usuario.rol == "Cliente":
        cli = usuario.cliente
        for x in cli.servicios if cli else []:
            if x.estado == E.ESPERA:
                out.append({"tipo": "cotizacion", "titulo": "Cotización por aprobar", "mensaje": f"{x.codigo}: {x.equipo.descripcion} · S/ {x.total:.2f}", "servicio_id": x.id})
            elif x.estado == E.LISTO:
                out.append({"tipo": "listo", "titulo": "Equipo listo", "mensaje": f"{x.codigo}: pasa a recogerlo. Saldo S/ {x.saldo:.2f}", "servicio_id": x.id})
        return out
    if usuario.rol == "Tecnico":
        n = _uno(s, select(func.count()).select_from(Servicio).where(Servicio.estado == E.REGISTRADO, Servicio.tecnico_id.is_(None)))
        if n:
            out.append({"tipo": "recibir", "titulo": "Equipos por recibir", "mensaje": f"Hay {int(n)} órdenes nuevas sin técnico.", "servicio_id": None})
        m = _uno(s, select(func.count()).select_from(Servicio).where(Servicio.tecnico_id == usuario.id, Servicio.estado.in_((E.DIAGNOSTICO, E.REPARACION))))
        if m:
            out.append({"tipo": "trabajo", "titulo": "Trabajo pendiente", "mensaje": f"Tienes {int(m)} equipos en diagnóstico o reparación.", "servicio_id": None})
        return out
    r = resumen(s)
    if r["pagos_por_verificar"]:
        out.append({"tipo": "pago", "titulo": "Pagos por verificar", "mensaje": f"{r['pagos_por_verificar']} pagos esperan tu confirmación.", "servicio_id": None})
    if r["sin_tecnico"]:
        out.append({"tipo": "recibir", "titulo": "Órdenes sin técnico", "mensaje": f"{r['sin_tecnico']} órdenes no tienen técnico asignado.", "servicio_id": None})
    if r["stock_bajo"]:
        out.append({"tipo": "stock", "titulo": "Stock bajo", "mensaje": f"{r['stock_bajo']} repuestos están en su mínimo o debajo.", "servicio_id": None})
    return out


def bitacora(s: Session, texto: str = "", limite: int = 300) -> list[Bitacora]:
    q = select(Bitacora).order_by(Bitacora.id.desc()).limit(limite)
    if texto:
        p = f"%{texto.lower()}%"
        q = q.where(func.lower(Bitacora.usuario).like(p) | func.lower(Bitacora.accion).like(p))
    return list(s.scalars(q))


def exportar_servicios_csv(s: Session) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Código", "Fecha", "Cliente", "Teléfono", "Equipo", "Servicio", "Estado", "Técnico", "Total S/", "Pagado S/", "Saldo S/"])
    for x in s.scalars(select(Servicio).order_by(Servicio.fecha_solicitud)):
        w.writerow(
            [
                x.codigo,
                x.fecha_solicitud.strftime("%Y-%m-%d"),
                x.cliente.nombre_completo,
                x.cliente.telefono,
                x.equipo.descripcion,
                x.tipo_servicio,
                x.estado,
                x.tecnico.nombre_completo if x.tecnico else "",
                f"{x.total:.2f}",
                f"{x.pagado:.2f}",
                f"{x.saldo:.2f}",
            ]
        )
    return buf.getvalue()
