# Product Vision Board — ACDC Service Manager

| Visión | Grupo objetivo | Necesidades | Producto | Valor para el negocio | Métricas de éxito |
|---|---|---|---|---|---|
| Que cada equipo que entra a ACDC Electronics tenga un registro, un responsable y un estado visible para el cliente, desde la recepción hasta la entrega con garantía. | Clientes del taller en Cusco (hogares, estudiantes, pequeños negocios); recepción, técnicos y administración del taller. | Dejar de perder datos de clientes y equipos; saber en qué etapa está cada orden; cotizar antes de reparar; cobrar y entregar solo lo pagado; controlar repuestos. | Sistema con web para clientes y personal (Flask) y app de escritorio para el mostrador y el taller (CustomTkinter), sobre una misma base de datos y la misma lógica. | Menos llamadas preguntando por el estado; cotizaciones claras que el cliente aprueba por escrito; ingresos y saldos por cobrar visibles; venta de reacondicionados. | 100 % de órdenes con código y técnico; tiempo de registro en mostrador < 2 min; 0 entregas con saldo pendiente; satisfacción ≥ 4/5; cobertura de pruebas ≥ 70 % y pipeline en verde. |

## Problema validado con el negocio

Stakeholder: **Elio Gutiérrez**, técnico electrónico y responsable del negocio. La versión beta fue revisada con el
taller y se aceptó como base; esta versión incorpora lo pedido: recepción en mostrador para clientes sin cuenta,
ticket imprimible, aviso por WhatsApp desde el celular del técnico y control de pagos antes de entregar.

## Fuera del alcance

Facturación electrónica SUNAT, contabilidad, compras a proveedores, pasarela de pagos e integración automática con
WhatsApp (se usa un enlace wa.me que abre el mensaje listo en el celular del técnico).
