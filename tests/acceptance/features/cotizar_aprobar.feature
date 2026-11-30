# language: es
# ★ Flujo crítico 2 · PBI-05 Diagnosticar, cotizar y aprobar la reparación
Característica: Diagnóstico, cotización y aprobación de la reparación
  Como técnico de ACDC Electronics
  Quiero registrar el diagnóstico y cotizar mano de obra y repuestos
  Para que el cliente apruebe la reparación antes de empezar

  Antecedentes:
    Dado una orden en diagnóstico asignada al técnico
    Y un repuesto "Tira LED 43" con stock 5 y precio 35

  Escenario: Cotizar con repuestos y el cliente aprueba
    Cuando el técnico cotiza mano de obra 50 y 2 unidades del repuesto
    Entonces la cotización suma S/ 120.00
    Y el stock del repuesto baja a 3
    Cuando el cliente aprueba la cotización
    Entonces la orden pasa a "En reparación"

  Escenario: El cliente rechaza y el stock se devuelve
    Cuando el técnico cotiza mano de obra 50 y 2 unidades del repuesto
    Y el cliente rechaza la cotización
    Entonces la orden pasa a "Cancelado"
    Y el stock del repuesto vuelve a 5

  Escenario: No se puede cotizar más repuestos que el stock
    Cuando el técnico cotiza mano de obra 50 y 6 unidades del repuesto
    Entonces el sistema rechaza la cotización con el mensaje "Solo quedan 5 unidades"
    Y la orden sigue en "En diagnóstico"
