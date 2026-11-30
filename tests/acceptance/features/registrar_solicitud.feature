# language: es
# ★ Flujo crítico 1 · PBI-03 Registrar solicitud de servicio
Característica: Registrar solicitud de servicio técnico
  Como cliente de ACDC Electronics
  Quiero registrar mi equipo con la falla que presenta
  Para que el taller lo atienda y yo pueda seguir su estado con un código

  Escenario: Registrar una solicitud válida
    Dado un cliente registrado con teléfono "984123456"
    Cuando registra un "Televisor" marca "Samsung" con la falla "Tiene sonido pero no imagen"
    Entonces el sistema crea la orden en estado "Registrado"
    Y le entrega un código con el formato "OS-AAAA-NNNN"
    Y el cliente recibe un aviso con su código

  Escenario: Rechazar una solicitud sin descripción suficiente de la falla
    Dado un cliente registrado con teléfono "984123456"
    Cuando registra un "Laptop" marca "HP" con la falla "no va"
    Entonces el sistema rechaza el registro con el mensaje "al menos 10 caracteres"
    Y no se crea ninguna orden
