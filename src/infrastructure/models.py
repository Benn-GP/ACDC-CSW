"""Modelos ORM (SQLAlchemy 2.0). Ver docs/modelo-datos.md para el diagrama entidad-relación.

Entidades principales: Cliente → Equipo → Servicio (orden de servicio).
Alrededor del servicio: Cotización (+ detalle de repuestos), Pago, HistorialEstado y Encuesta.
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def ahora() -> datetime:
    return datetime.now().replace(microsecond=0)


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    """Cuenta para ingresar al sistema (Admin, Técnico o Cliente)."""

    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    clave_hash: Mapped[str] = mapped_column(String(200))
    rol: Mapped[str] = mapped_column(String(10))
    nombres: Mapped[str] = mapped_column(String(60))
    apellidos: Mapped[str] = mapped_column(String(60), default="")
    telefono: Mapped[str] = mapped_column(String(20), default="")
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=ahora)
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    cliente: Mapped["Cliente | None"] = relationship(back_populates="usuario", uselist=False)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}".strip()


class Cliente(Base):
    """Persona o empresa que trae equipos. Puede existir sin cuenta (cliente atendido en el taller)."""

    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), unique=True, nullable=True)
    documento: Mapped[str | None] = mapped_column(String(11), unique=True, nullable=True)
    nombres: Mapped[str] = mapped_column(String(60))
    apellidos: Mapped[str] = mapped_column(String(60))
    telefono: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(120), default="")
    direccion: Mapped[str] = mapped_column(String(120))
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    usuario: Mapped[Usuario | None] = relationship(back_populates="cliente")
    equipos: Mapped[list["Equipo"]] = relationship(back_populates="cliente", cascade="all, delete-orphan")
    servicios: Mapped[list["Servicio"]] = relationship(back_populates="cliente")

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}".strip()


class Equipo(Base):
    __tablename__ = "equipos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(30))
    marca: Mapped[str] = mapped_column(String(40))
    modelo: Mapped[str] = mapped_column(String(40), default="")
    numero_serie: Mapped[str] = mapped_column(String(60), default="")
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    cliente: Mapped[Cliente] = relationship(back_populates="equipos")
    servicios: Mapped[list["Servicio"]] = relationship(back_populates="equipo")

    @property
    def descripcion(self) -> str:
        return " ".join(x for x in (self.tipo, self.marca, self.modelo) if x)


class Servicio(Base):
    """Orden de servicio técnico: el corazón del negocio."""

    __tablename__ = "servicios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    equipo_id: Mapped[int] = mapped_column(ForeignKey("equipos.id"), index=True)
    tecnico_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True, index=True)
    tipo_servicio: Mapped[str] = mapped_column(String(20), default="Reparación")
    falla: Mapped[str] = mapped_column(Text)
    prioridad: Mapped[str] = mapped_column(String(10), default="Normal")
    estado: Mapped[str] = mapped_column(String(30), default="Registrado", index=True)
    canal: Mapped[str] = mapped_column(String(10), default="Web")
    accesorios: Mapped[str] = mapped_column(String(200), default="")
    observaciones: Mapped[str] = mapped_column(Text, default="")
    diagnostico_chatbot: Mapped[str] = mapped_column(String(200), default="")
    acepta_reacondicionado: Mapped[bool] = mapped_column(Boolean, default=False)
    fecha_solicitud: Mapped[datetime] = mapped_column(DateTime, default=ahora)
    fecha_entrega: Mapped[date | None] = mapped_column(Date, nullable=True)
    garantia_dias: Mapped[int] = mapped_column(Integer, default=90)

    cliente: Mapped[Cliente] = relationship(back_populates="servicios")
    equipo: Mapped[Equipo] = relationship(back_populates="servicios")
    tecnico: Mapped[Usuario | None] = relationship(foreign_keys=[tecnico_id])
    cotizaciones: Mapped[list["Cotizacion"]] = relationship(back_populates="servicio", cascade="all, delete-orphan", order_by="Cotizacion.id")
    pagos: Mapped[list["Pago"]] = relationship(back_populates="servicio", cascade="all, delete-orphan", order_by="Pago.id")
    historial: Mapped[list["HistorialEstado"]] = relationship(back_populates="servicio", cascade="all, delete-orphan", order_by="HistorialEstado.id")
    encuesta: Mapped["Encuesta | None"] = relationship(back_populates="servicio", uselist=False, cascade="all, delete-orphan")

    @property
    def cotizacion(self) -> "Cotizacion | None":
        return self.cotizaciones[-1] if self.cotizaciones else None

    @property
    def total(self) -> float:
        c = self.cotizacion
        return c.total if c and c.estado != "Rechazada" else 0.0

    @property
    def pagado(self) -> float:
        return round(sum(p.monto for p in self.pagos if p.estado == "Verificado"), 2)

    @property
    def en_verificacion(self) -> float:
        return round(sum(p.monto for p in self.pagos if p.estado == "Verificando"), 2)

    @property
    def saldo(self) -> float:
        return round(max(self.total - self.pagado, 0), 2)


class Repuesto(Base):
    """Inventario de repuestos del taller."""

    __tablename__ = "repuestos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    descripcion: Mapped[str] = mapped_column(String(120), default="")
    categoria: Mapped[str] = mapped_column(String(30), default="General")
    stock: Mapped[int] = mapped_column(Integer, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, default=1)
    precio: Mapped[float] = mapped_column(Float, default=0)

    @property
    def stock_bajo(self) -> bool:
        return self.stock <= self.stock_minimo


class Cotizacion(Base):
    __tablename__ = "cotizaciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"), index=True)
    tecnico_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    diagnostico: Mapped[str] = mapped_column(Text)
    mano_obra: Mapped[float] = mapped_column(Float, default=0)
    total_repuestos: Mapped[float] = mapped_column(Float, default=0)
    total: Mapped[float] = mapped_column(Float, default=0)
    estado: Mapped[str] = mapped_column(String(12), default="Pendiente")  # Pendiente | Aprobada | Rechazada
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)
    respondida_en: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    servicio: Mapped[Servicio] = relationship(back_populates="cotizaciones")
    detalle: Mapped[list["DetalleRepuesto"]] = relationship(back_populates="cotizacion", cascade="all, delete-orphan")


class DetalleRepuesto(Base):
    __tablename__ = "cotizacion_repuestos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cotizacion_id: Mapped[int] = mapped_column(ForeignKey("cotizaciones.id"), index=True)
    repuesto_id: Mapped[int] = mapped_column(ForeignKey("repuestos.id"))
    cantidad: Mapped[int] = mapped_column(Integer)
    precio_unitario: Mapped[float] = mapped_column(Float)

    cotizacion: Mapped[Cotizacion] = relationship(back_populates="detalle")
    repuesto: Mapped[Repuesto] = relationship()

    @property
    def subtotal(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


class Pago(Base):
    __tablename__ = "pagos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"), index=True)
    monto: Mapped[float] = mapped_column(Float)
    metodo: Mapped[str] = mapped_column(String(15))
    numero_operacion: Mapped[str] = mapped_column(String(30), default="")
    estado: Mapped[str] = mapped_column(String(12), default="Verificando")  # Verificando | Verificado | Rechazado
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)
    verificado_por: Mapped[str] = mapped_column(String(120), default="")

    servicio: Mapped[Servicio] = relationship(back_populates="pagos")


class HistorialEstado(Base):
    """Línea de tiempo de cada orden: quién cambió qué y cuándo."""

    __tablename__ = "historial_estados"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"), index=True)
    estado_anterior: Mapped[str] = mapped_column(String(30), default="")
    estado_nuevo: Mapped[str] = mapped_column(String(30))
    usuario: Mapped[str] = mapped_column(String(120), default="Sistema")
    nota: Mapped[str] = mapped_column(Text, default="")
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    servicio: Mapped[Servicio] = relationship(back_populates="historial")


class Cita(Base):
    __tablename__ = "citas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    hora: Mapped[str] = mapped_column(String(5))
    motivo: Mapped[str] = mapped_column(String(120))
    estado: Mapped[str] = mapped_column(String(12), default="Confirmada")  # Confirmada | Atendida | Cancelada

    cliente: Mapped[Cliente] = relationship()


class Encuesta(Base):
    __tablename__ = "encuestas"
    __table_args__ = (UniqueConstraint("servicio_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"))
    puntaje: Mapped[int] = mapped_column(Integer)
    comentario: Mapped[str] = mapped_column(String(300), default="")
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    servicio: Mapped[Servicio] = relationship(back_populates="encuesta")


class EquipoReacondicionado(Base):
    """Equipos recuperados que el taller vende con garantía (economía circular)."""

    __tablename__ = "reacondicionados"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    categoria: Mapped[str] = mapped_column(String(30))
    marca: Mapped[str] = mapped_column(String(40), default="")
    modelo: Mapped[str] = mapped_column(String(40), default="")
    descripcion: Mapped[str] = mapped_column(String(300), default="")
    estado_tecnico: Mapped[str] = mapped_column(String(60), default="Operativo certificado")
    precio: Mapped[float] = mapped_column(Float)
    precio_referencial: Mapped[float] = mapped_column(Float, default=0)
    stock: Mapped[int] = mapped_column(Integer, default=1)
    garantia_dias: Mapped[int] = mapped_column(Integer, default=90)
    publicado: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    @property
    def ahorro(self) -> float:
        return round(max(self.precio_referencial - self.precio, 0), 2)


class SolicitudReacondicionado(Base):
    __tablename__ = "solicitudes_reacondicionado"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    equipo_id: Mapped[int] = mapped_column(ForeignKey("reacondicionados.id"))
    nombre: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120))
    telefono: Mapped[str] = mapped_column(String(20))
    mensaje: Mapped[str] = mapped_column(String(300), default="")
    estado: Mapped[str] = mapped_column(String(12), default="Pendiente")  # Pendiente | Atendida
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora)

    equipo: Mapped[EquipoReacondicionado] = relationship()


class Bitacora(Base):
    __tablename__ = "bitacora"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime, default=ahora, index=True)
    usuario: Mapped[str] = mapped_column(String(120))
    accion: Mapped[str] = mapped_column(String(300))
