class ReglaError(ValueError):
    """Error de negocio con un mensaje listo para mostrar a la persona.

    `campo` indica qué dato del formulario causó el error (opcional), para que la
    interfaz pueda resaltarlo.
    """

    def __init__(self, mensaje: str, campo: str | None = None):
        super().__init__(mensaje)
        self.campo = campo


class ValidacionError(ReglaError):
    """Varios errores de formulario a la vez: {campo: mensaje}."""

    def __init__(self, errores: dict[str, str]):
        self.errores = dict(errores)
        primero = next(iter(self.errores.values()), "Revisa los datos ingresados.")
        super().__init__(primero, next(iter(self.errores), None))
