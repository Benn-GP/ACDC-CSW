"""Carga de datos iniciales.

- Usuarios, clientes, equipos, repuestos y reacondicionados vienen del sistema anterior (Apps Script / Excel),
  migrados a datos_iniciales.json. Las contraseñas se conservan cifradas.
- Las órdenes de demostración se generan pasando por los mismos casos de uso del sistema
  (registrar → recepcionar → cotizar → aprobar → pagar → terminar → entregar), así los datos siempre son coherentes.
- Se agregan tres cuentas de demostración fáciles de recordar (ver README).
"""

import json
import os
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain import estados as E
from src.domain.catalogos import MANO_OBRA_REFERENCIAL

from .models import Cliente, Equipo, EquipoReacondicionado, Repuesto, Servicio, SolicitudReacondicionado, Usuario
from .seguridad import cifrar

RUTA = os.path.join(os.path.dirname(__file__), "datos_iniciales.json")

CUENTAS_DEMO = [
    ("admin@acdc.pe", "Admin2026", "Admin", "Recepción", "ACDC", "984000001"),
    ("tecnico@acdc.pe", "Tecnico2026", "Tecnico", "Luis", "Condori", "984000002"),
    ("cliente@acdc.pe", "Cliente2026", "Cliente", "Rosa", "Huamán", "984000003"),
]

# Órdenes adicionales para que el tablero tenga historia de 6 meses.
EXTRA = [
    (
        "Laptop",
        "HP",
        "Pavilion 15",
        "Se apaga sola a los 10 minutos de uso y el ventilador hace ruido",
        "Entregado",
        150,
        "Ventilador obstruido y pasta térmica seca",
        70,
        [(5, 1)],
    ),
    ("Televisor", "LG", "43LM6300", "Tiene sonido pero la pantalla se queda negra", "Entregado", 120, "Tiras LED quemadas en la retroiluminación", 80, [(1, 2)]),
    ("Celular", "Samsung", "A32", "No carga la batería y se calienta el puerto", "Entregado", 9, "Puerto de carga sulfatado, requiere cambio", 40, []),
    ("Refrigeradora", "Mabe", "RMA250", "No enfría la parte de abajo", "Entregado", 60, "Termostato dañado, se reemplaza", 90, []),
    ("Laptop", "Lenovo", "IdeaPad 3", "Está muy lenta y tarda en encender", "Entregado", 40, "Disco mecánico con sectores dañados; se recomienda SSD", 60, [(3, 1)]),
    ("Equipo de sonido", "Sony", "MHC-V13", "No suena un parlante", "Listo para entrega", 12, "Amplificador de canal derecho dañado", 75, []),
    ("Tablet", "Lenovo", "Tab M10", "Pantalla rota por caída", "En reparación", 6, "Cambio de táctil y vidrio", 60, []),
    ("PC de escritorio", "Ensamblada", "Ryzen 5", "No da video al encender", "Esperando aprobación", 4, "Tarjeta de video sin respuesta, memoria RAM sucia", 50, []),
    ("Lavadora", "Samsung", "WA13", "No centrifuga y hace ruido fuerte", "En diagnóstico", 2, "", 0, []),
    ("Laptop", "Asus", "Vivobook", "Teclado no responde algunas teclas", "Registrado", 1, "", 0, []),
]


def _fecha(v: str | None) -> datetime | None:
    return datetime.fromisoformat(v) if v else None


def _cargar_base(s: Session, D: dict) -> None:
    for u in D["usuarios"]:
        s.add(
            Usuario(
                id=u["id"],
                email=u["email"],
                clave_hash=u["clave_hash"],
                rol=u["rol"],
                nombres=u["nombres"],
                apellidos=u["apellidos"],
                telefono=u["telefono"],
                creado_en=_fecha(u["creado_en"]),
            )
        )
    s.flush()
    for c in D["clientes"]:
        s.add(Cliente(**{**c, "creado_en": _fecha(c["creado_en"])}))
    s.flush()
    for e in D["equipos"]:
        s.add(Equipo(**{**e, "creado_en": _fecha(e["creado_en"])}))
    for r in D["repuestos"]:
        s.add(Repuesto(**r))
    for r in D["reacondicionados"]:
        s.add(EquipoReacondicionado(**r))
    s.flush()
    for x in D["solicitudes"]:
        s.add(SolicitudReacondicionado(**{**x, "fecha": _fecha(x["fecha"])}))
    s.flush()


def _cuentas_demo(s: Session) -> dict[str, Usuario]:
    out = {}
    for email, clave, rol, nom, ape, tel in CUENTAS_DEMO:
        u = Usuario(email=email, clave_hash=cifrar(clave), rol=rol, nombres=nom, apellidos=ape, telefono=tel)
        s.add(u)
        s.flush()
        if rol == "Cliente":
            s.add(Cliente(usuario_id=u.id, documento="45678912", nombres=nom, apellidos=ape, telefono=tel, email=email, direccion="Av. de la Cultura 1020, Cusco"))
        out[rol] = u
    s.flush()
    return out


def _llevar_a(s: Session, sv: Servicio, objetivo: str, tecnico: Usuario, admin: Usuario, diag: str, mo: float, reps, inicio: datetime, idx: int) -> None:
    from src.use_cases import cotizaciones, encuestas, entregas, pagos, servicios

    if objetivo == E.REGISTRADO:
        return
    servicios.tomar_servicio(s, sv.id, tecnico)
    servicios.registrar_recepcion(s, sv.id, tecnico, "Cable de poder", "Equipo recibido sin golpes visibles")
    if objetivo == E.DIAGNOSTICO:
        return
    tipo = sv.equipo.tipo
    cotizaciones.registrar_cotizacion(
        s, sv.id, tecnico, diag or f"Revisión completa del {tipo.lower()} y cambio de componente dañado", mo or MANO_OBRA_REFERENCIAL.get(tipo, 60), reps
    )
    if objetivo == E.ESPERA:
        return
    cotizaciones.responder_cotizacion(s, sv.id, admin, True)
    metodo = ("Efectivo", "Yape", "Plin", "Transferencia")[idx % 4]
    operacion = "" if metodo == "Efectivo" else f"{48213 + idx * 37}"
    cliente_u = s.get(Usuario, sv.cliente.usuario_id) if sv.cliente.usuario_id else None
    if objetivo == E.ENTREGADO or idx % 3 == 2:
        pagos.registrar_pago(s, sv.id, admin, sv.total, metodo, operacion)
    elif idx % 3 == 0 and cliente_u is not None:
        pagos.registrar_pago(s, sv.id, cliente_u, sv.total, "Yape", f"{77120 + idx}")
    if objetivo == E.REPARACION:
        return
    entregas.terminar_reparacion(s, sv.id, tecnico, True, True, "Pruebas de encendido y funcionamiento por 30 minutos")
    if objetivo == E.LISTO:
        return
    entregas.entregar(s, sv.id, admin, hoy=(inicio + timedelta(days=4)).date())
    if sv.cliente.usuario_id:
        cli = s.get(Usuario, sv.cliente.usuario_id)
        encuestas.calificar(s, sv.id, cli, 5 if idx % 3 else 4, "Buen servicio y explicaron todo." if idx % 2 else "")


def _repartir_fechas(sv: Servicio, inicio: datetime) -> None:
    """Las órdenes de demostración se registran «hoy»; aquí se reparten sus fechas en el pasado."""
    sv.fecha_solicitud = inicio
    for i, h in enumerate(sv.historial):
        h.fecha = inicio + timedelta(days=min(i, 6), hours=i)
    for c in sv.cotizaciones:
        c.fecha = inicio + timedelta(days=1)
    for p in sv.pagos:
        p.fecha = inicio + timedelta(days=3)


def sembrar(s: Session, hoy: date | None = None) -> bool:
    """Carga los datos solo si la base está vacía. Devuelve True si sembró."""
    if s.scalar(select(func.count()).select_from(Usuario)):
        return False
    from src.use_cases import citas, servicios

    hoy = hoy or date.today()
    with open(RUTA, encoding="utf8") as f:
        D = json.load(f)
    _cargar_base(s, D)
    demo = _cuentas_demo(s)
    admin, tec_demo, cli_demo_u = demo["Admin"], demo["Tecnico"], demo["Cliente"]
    tecnicos = {u.id: u for u in s.scalars(select(Usuario).where(Usuario.rol == "Tecnico"))}
    base = datetime.combine(hoy, datetime.min.time()).replace(hour=10)

    pedidos = []
    for i, o in enumerate(D["ordenes"]):
        dias = 170 - i * 14 if o["objetivo"] in (E.ENTREGADO, E.LISTO) else 20 - i
        pedidos.append((s.get(Cliente, o["cliente_id"]), {"equipo_id": o["equipo_id"]}, o, max(dias, 1)))
    cli_demo = cli_demo_u.cliente or s.scalar(select(Cliente).where(Cliente.usuario_id == cli_demo_u.id))
    for tipo, marca, modelo, falla, objetivo, dias, diag, mo, reps in EXTRA:
        o = {
            "tipo_servicio": "Reparación",
            "falla": falla,
            "prioridad": "Alta" if "No" in falla[:3] else "Normal",
            "objetivo": objetivo,
            "tecnico_id": tec_demo.id,
            "diagnostico": diag,
            "mano_obra": mo,
            "repuestos": reps,
        }
        pedidos.append((cli_demo, {"tipo": tipo, "marca": marca, "modelo": modelo}, o, dias))

    for idx, (cli, equipo, o, dias) in enumerate(pedidos):
        datos = {
            **equipo,
            "tipo_servicio": o.get("tipo_servicio") or "Reparación",
            "prioridad": o["prioridad"],
            "falla": o["falla"] if len(o["falla"]) >= 10 else o["falla"] + " (revisar equipo)",
        }
        inicio = base - timedelta(days=dias)
        sv = servicios.registrar_solicitud(s, cli, datos, actor=None, canal="Web" if idx % 3 else "Taller")
        tecnico = tecnicos.get(o.get("tecnico_id")) or (tec_demo if idx % 2 else tecnicos.get(3, tec_demo))
        _llevar_a(s, sv, o["objetivo"], tecnico, admin, o.get("diagnostico", ""), o.get("mano_obra", 0), o.get("repuestos", []), inicio, idx)
        _repartir_fechas(sv, inicio)
        if sv.fecha_entrega:
            sv.fecha_entrega = (inicio + timedelta(days=4)).date()
    s.flush()

    # Citas próximas (lunes a sábado).
    d, puestas = hoy + timedelta(days=1), 0
    while puestas < 4:
        if d.weekday() != 6:
            citas.agendar_cita(
                s, cli_demo if puestas % 2 else s.get(Cliente, 1), d.isoformat(), ("10:00", "11:00", "15:00", "17:00")[puestas], "Dejar equipo para revisión", hoy=hoy
            )
            puestas += 1
        d += timedelta(days=1)
    s.flush()
    return True
