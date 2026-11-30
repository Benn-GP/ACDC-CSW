"""Cuentas de usuario: registro, inicio de sesión, contraseñas y gestión del personal."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain.catalogos import ROLES
from src.domain.errores import ReglaError, ValidacionError
from src.domain.validaciones import REGLAS_CLIENTE, Campo, clave_segura, validar
from src.infrastructure.models import Cliente, Usuario, ahora
from src.infrastructure.seguridad import cifrar, verificar

from ._comun import exigir_rol, obtener, registrar_bitacora

# Al crear su propia cuenta el correo es obligatorio (en el registro en mostrador es opcional).
REGLAS_CUENTA = {**REGLAS_CLIENTE, "email": Campo("Correo", tipo="email", maximo=120)}


def buscar_por_email(s: Session, email: str) -> Usuario | None:
    return s.scalar(select(Usuario).where(func.lower(Usuario.email) == (email or "").strip().lower()))


def iniciar_sesion(s: Session, email: str, clave: str) -> Usuario:
    if not (email or "").strip() or not clave:
        raise ReglaError("Escribe tu correo y tu contraseña.")
    u = buscar_por_email(s, email)
    if u is None or not verificar(u.clave_hash, clave):
        registrar_bitacora(s, (email or "").lower(), "Intento de inicio de sesión fallido")
        raise ReglaError("El correo o la contraseña no coinciden. Revisa e intenta de nuevo.")
    if not u.activo:
        raise ReglaError("Tu cuenta está desactivada. Comunícate con el taller.")
    u.ultimo_acceso = ahora()
    registrar_bitacora(s, u, "Inició sesión")
    return u


def registrar_cuenta(s: Session, datos: dict) -> Usuario:
    """Un cliente crea su propia cuenta desde la web. Si el taller ya lo tenía registrado (mismo DNI o correo),
    se vincula la cuenta a ese cliente para que vea sus órdenes anteriores."""

    errores = {}
    try:
        v = validar(datos, REGLAS_CUENTA)
    except ValidacionError as e:
        errores, v = dict(e.errores), {}
    error_clave = clave_segura(datos.get("clave", ""))
    if error_clave:
        errores["clave"] = error_clave
    elif datos.get("clave") != datos.get("confirmar", datos.get("clave")):
        errores["confirmar"] = "Las contraseñas no coinciden."
    if not errores and buscar_por_email(s, v["email"]):
        errores["email"] = "Ese correo ya tiene una cuenta. Prueba ingresando."
    if errores:
        raise ValidacionError(errores)
    u = Usuario(
        email=v["email"].lower(),
        clave_hash=cifrar(datos["clave"]),
        rol="Cliente",
        nombres=v["nombres"],
        apellidos=v["apellidos"],
        telefono=v["telefono"],
    )
    s.add(u)
    s.flush()
    cliente = None
    if v.get("documento"):
        cliente = s.scalar(select(Cliente).where(Cliente.documento == v["documento"]))
    if cliente is None:
        cliente = s.scalar(select(Cliente).where(func.lower(Cliente.email) == u.email, Cliente.usuario_id.is_(None)))
    if cliente is not None and cliente.usuario_id is None:
        cliente.usuario_id = u.id
    else:
        s.add(
            Cliente(
                usuario_id=u.id,
                documento=v.get("documento") or None,
                nombres=v["nombres"],
                apellidos=v["apellidos"],
                telefono=v["telefono"],
                email=u.email,
                direccion=v["direccion"],
            )
        )
    registrar_bitacora(s, u, "Creó su cuenta de cliente")
    s.flush()
    return u


def cambiar_clave(s: Session, usuario: Usuario, actual: str, nueva: str) -> None:
    if not verificar(usuario.clave_hash, actual):
        raise ReglaError("La contraseña actual no es correcta.", "actual")
    err = clave_segura(nueva)
    if err:
        raise ReglaError(err, "nueva")
    usuario.clave_hash = cifrar(nueva)
    registrar_bitacora(s, usuario, "Cambió su contraseña")


def crear_personal(s: Session, admin: Usuario, datos: dict) -> Usuario:
    """El administrador registra técnicos u otros administradores."""
    exigir_rol(admin, "Admin")
    v = validar(
        datos,
        {
            "nombres": Campo("Nombres", minimo=2, maximo=60),
            "apellidos": Campo("Apellidos", minimo=2, maximo=60),
            "email": Campo("Correo", tipo="email", maximo=120),
            "telefono": Campo("Teléfono", tipo="tel"),
            "rol": Campo("Rol", tipo="opcion", opciones=ROLES),
        },
    )
    err = clave_segura(datos.get("clave", ""))
    if err:
        raise ValidacionError({"clave": err})
    if buscar_por_email(s, v["email"]):
        raise ValidacionError({"email": "Ese correo ya tiene una cuenta."})
    u = Usuario(email=v["email"].lower(), clave_hash=cifrar(datos["clave"]), rol=v["rol"], nombres=v["nombres"], apellidos=v["apellidos"], telefono=v["telefono"])
    s.add(u)
    s.flush()
    if u.rol == "Cliente":
        s.add(Cliente(usuario_id=u.id, nombres=u.nombres, apellidos=u.apellidos, telefono=u.telefono, email=u.email, direccion="Cusco"))
    registrar_bitacora(s, admin, f"Registró al usuario {u.email} ({u.rol})")
    return u


def cambiar_rol(s: Session, admin: Usuario, usuario_id: int, rol: str) -> Usuario:
    exigir_rol(admin, "Admin")
    if rol not in ROLES:
        raise ReglaError("Rol no válido.")
    u = obtener(s, Usuario, usuario_id, "Usuario no encontrado.")
    if u.id == admin.id:
        raise ReglaError("No puedes cambiar tu propio rol.")
    u.rol = rol
    if rol == "Cliente" and u.cliente is None:
        s.add(Cliente(usuario_id=u.id, nombres=u.nombres, apellidos=u.apellidos, telefono=u.telefono or "000000000", email=u.email, direccion="Cusco"))
    registrar_bitacora(s, admin, f"Cambió el rol de {u.email} a {rol}")
    return u


def cambiar_activo(s: Session, admin: Usuario, usuario_id: int, activo: bool) -> Usuario:
    exigir_rol(admin, "Admin")
    u = obtener(s, Usuario, usuario_id, "Usuario no encontrado.")
    if u.id == admin.id:
        raise ReglaError("No puedes desactivar tu propia cuenta.")
    u.activo = activo
    registrar_bitacora(s, admin, f"{'Activó' if activo else 'Desactivó'} la cuenta {u.email}")
    return u


def listar_usuarios(s: Session, rol: str | None = None) -> list[Usuario]:
    q = select(Usuario).order_by(Usuario.rol, Usuario.nombres)
    if rol:
        q = q.where(Usuario.rol == rol)
    return list(s.scalars(q))


def tecnicos(s: Session) -> list[Usuario]:
    return list(s.scalars(select(Usuario).where(Usuario.rol == "Tecnico", Usuario.activo.is_(True)).order_by(Usuario.nombres)))


def actualizar_perfil(s: Session, usuario: Usuario, datos: dict) -> Usuario:
    v = validar(
        datos,
        {
            "nombres": Campo("Nombres", minimo=2, maximo=60),
            "apellidos": Campo("Apellidos", minimo=2, maximo=60),
            "telefono": Campo("Teléfono", tipo="tel"),
            "direccion": Campo("Dirección", minimo=5, maximo=120, requerido=usuario.rol == "Cliente"),
        },
    )
    usuario.nombres, usuario.apellidos, usuario.telefono = v["nombres"], v["apellidos"], v["telefono"]
    if usuario.cliente is not None:
        c = usuario.cliente
        c.nombres, c.apellidos, c.telefono = v["nombres"], v["apellidos"], v["telefono"]
        if v["direccion"]:
            c.direccion = v["direccion"]
    registrar_bitacora(s, usuario, "Actualizó sus datos")
    return usuario
