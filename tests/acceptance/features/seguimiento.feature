# language: es
# PBI-04 · Seguimiento de la orden (ATDD opcional)
Característica: Seguimiento de la orden sin cuenta
  Como cliente que dejó su equipo en el taller
  Quiero consultar el estado con el código de mi ticket y mi teléfono
  Para no tener que llamar ni ir al taller

  Antecedentes:
    Dado una orden registrada para un cliente con teléfono "984123456"

  Escenario: Consultar con el código y los últimos 4 dígitos del teléfono
    Cuando consulta el seguimiento con su código y los dígitos "3456"
    Entonces ve que su orden está en estado "Registrado"

  Escenario: Un teléfono que no coincide no muestra la orden
    Cuando consulta el seguimiento con su código y los dígitos "0000"
    Entonces el sistema responde "No encontramos una orden con ese código y teléfono"
