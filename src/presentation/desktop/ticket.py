"""Ticket de recepción imprimible: se genera como HTML y se abre en el navegador para imprimir."""

import html
import os
import tempfile
import webbrowser

from src.domain.catalogos import EMPRESA
from src.use_cases import servicios


def generar_html(sv) -> str:
    e = html.escape
    filas = [
        ("Orden", f"<b>{e(sv.codigo)}</b>"),
        ("Fecha", sv.fecha_solicitud.strftime("%d/%m/%Y %H:%M")),
        ("Cliente", e(sv.cliente.nombre_completo)),
        ("Teléfono", e(sv.cliente.telefono)),
        ("Equipo", e(sv.equipo.descripcion)),
        ("Servicio", e(sv.tipo_servicio)),
        ("Estado", e(sv.estado)),
    ]
    if sv.accesorios:
        filas.append(("Accesorios", e(sv.accesorios)))
    cot = ""
    if sv.cotizacion:
        c = sv.cotizacion
        lineas = "".join(f"<tr><td>{d.cantidad} × {e(d.repuesto.nombre)}</td><td align=right>S/ {d.subtotal:.2f}</td></tr>" for d in c.detalle)
        cot = f"<hr><table width=100%><tr><td>Mano de obra</td><td align=right>S/ {c.mano_obra:.2f}</td></tr>{lineas}<tr><td><b>Total</b></td><td align=right><b>S/ {c.total:.2f}</b></td></tr><tr><td>Pagado</td><td align=right>S/ {sv.pagado:.2f}</td></tr><tr><td>Saldo</td><td align=right>S/ {sv.saldo:.2f}</td></tr></table>"
    tabla = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in filas)
    return f"""<!doctype html><html lang=es><meta charset=utf-8><title>Ticket {e(sv.codigo)}</title>
<body style="font-family:Segoe UI,Arial,sans-serif;max-width:360px;margin:20px auto;font-size:14px">
<h2 style="text-align:center;margin:0">{EMPRESA["nombre"]}</h2><p style="text-align:center;margin:4px 0">{EMPRESA["direccion"]}<br>WhatsApp {EMPRESA["telefono"]}</p><hr>
<table width=100%>{tabla}</table><p><b>Falla reportada:</b> {e(sv.falla)}</p>{cot}<hr>
<p style="font-size:12px">Consulta el estado en la web con tu código y los últimos 4 dígitos de tu teléfono. Garantía de {sv.garantia_dias} días desde la entrega.</p>
<p style="text-align:center;margin-top:40px">_______________________<br>Firma del cliente</p>
<script>window.onload=function(){{window.print()}}</script></body></html>"""


def abrir_ticket(app, sid: int) -> str:
    contenido = app.consultar(lambda s, a: generar_html(servicios.obtener_servicio(s, sid)))
    ruta = os.path.join(tempfile.gettempdir(), f"ticket_acdc_{sid}.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)
    webbrowser.open(f"file://{ruta}")
    return ruta
