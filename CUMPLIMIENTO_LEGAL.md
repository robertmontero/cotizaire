# Cotizaire: cumplimiento legal en Colombia

Revisión del 31 de octubre de 2026 de Cotizaire y la web corporativa frente a la normativa colombiana que aplica a cotizaciones de suministro, instalación, mantenimiento y reparación de aire acondicionado.
Todas las normas se verificaron en fuentes oficiales (enlaces al final de cada fila). **Este documento es una guía técnica, no una asesoría jurídica ni tributaria.** Los puntos marcados como "Validar" deben confirmarse con el contador o un abogado.

## Cambios de la versión 2.0 (decisión de la empresa)
Para simplificar el PDF, la empresa decidió quitar el régimen de IVA del encabezado, la moneda, el bloque de firmas de aceptación y la nota "no es factura de venta". Ninguno de esos elementos es obligatorio en una cotización. La garantía y las observaciones (exclusiones) pasan a ser **opcionales por cotización**. Se mantienen el precio total con IVA y el IVA separado (arts. 23 y 26 de la Ley 1480), la vigencia de la oferta y una nota breve de tratamiento de datos. **Recomendación:** al vender a un consumidor final, incluir la garantía por escrito; si no se informa término, para productos nuevos aplica un año (Ley 1480, art. 8).

## 1. Matriz de cumplimiento (revisión 1.4.0)

| # | Requisito | Norma | Estado en Cotizaire 1.4.0 | Acción de la empresa |
|---|---|---|---|---|
| 1 | La oferta debe tener los elementos esenciales del negocio y, una vez comunicada, **es irrevocable**. Por eso necesita vigencia y salvedades claras | Código de Comercio, arts. 845, 846 y 847 | ✅ Fecha "Válida hasta", y aviso de que después de esa fecha precios y disponibilidad quedan sujetos a confirmación. Exclusiones y forma de pago en el PDF | Usar vigencias cortas (15–30 días) para equipos importados |
| 2 | Informar el **precio total en pesos colombianos, con impuestos incluidos** | Ley 1480 de 2011, art. 26 | ✅ "TOTAL CON IVA (COP)" | — |
| 3 | Información **clara, veraz y suficiente** en español | Ley 1480 de 2011, art. 23 | ✅ IVA discriminado por tarifa, alcance, tiempo de ejecución y moneda | Describir bien el alcance técnico: marca, BTU, metros de tubería, soportes |
| 4 | **Garantía legal**: si no se indica término, un año para productos nuevos, contado desde la entrega. Sin costo para el consumidor | Ley 1480 de 2011, arts. 7, 8, 10 y 11 | ✅ Campo "Garantía" obligatorio y precargado (equipos según fabricante; mano de obra con meses configurables) | **Decidir** los meses de garantía de la mano de obra (`COTIZAIRE_WARRANTY_LABOR_MONTHS`, hoy 6) |
| 5 | Casos en que la garantía no aplica: solo fuerza mayor, hecho de un tercero, uso indebido o no seguir las instrucciones | Ley 1480 de 2011, art. 16 | ✅ El texto de garantía usa solo esas causales | No agregar exclusiones de garantía distintas a las de la ley |
| 6 | Equipos recibidos para reparar: **recibo con la fecha de recepción**; custodia del bien | Ley 1480 de 2011, art. 18 | ⚠️ No aplica a la cotización. Está en la Guía de apoyo | Entregar un recibo cuando un equipo se lleve al taller |
| 7 | Régimen frente al IVA y **IVA del 19%** separado del valor neto | Estatuto Tributario, arts. 437 y 468 | ✅ Régimen en el encabezado (`COTIZAIRE_COMPANY_TAX_REGIME`) e IVA por tarifa | **Validar** con el RUT que la empresa figure como responsable de IVA |
| 8 | **AIU**: en contratos de construcción de inmuebles el IVA se liquida sobre la utilidad, que debe pactarse por escrito | Decreto 1625 de 2016, art. 1.3.1.7.9; Oficio DIAN 4761 de 2019 | ✅ Modo "AIU" opcional con A, I y U por separado e IVA sobre U | **Validar** cada caso con el contador. La venta de equipos con instalación va con IVA sobre el valor total |
| 9 | La cotización **no es factura**; la factura electrónica se expide aparte | Resolución DIAN 000165 de 2023 | ✅ Nota "no es una factura de venta" en el PDF | Facturar desde el sistema de facturación electrónica |
| 10 | **Datos personales**: autorización previa del titular, finalidades informadas; el silencio no es autorización | Ley 1581 de 2012; Decreto 1377 de 2013, arts. 5 y 7 | ✅ Casilla de autorización con fecha y medio en Clientes, aviso en el PDF y alerta si falta | Pedir la autorización antes de registrar a cada persona natural |
| 11 | **Política de tratamiento de datos** escrita y publicada; aviso de privacidad | Decreto 1377 de 2013, arts. 13, 14 y 15 | ✅ `politica-datos.html` en la web, enlazada desde el formulario y el pie de página | **Validar** la política con un abogado antes de publicar |
| 12 | Contacto comercial a consumidores: canales autorizados, lunes a viernes 7:00–19:00 y sábados 8:00–15:00, una vez por semana; consultar el **Registro de Números Excluidos (RNE)** | Ley 2300 de 2023, arts. 3 y 5 | ⚠️ Está en la Guía de apoyo | Aplicar a la lista de clientes potenciales antes de llamar o escribir |
| 13 | Instalaciones térmicas nuevas: **RETSIT**, con declaración de cumplimiento del diseñador y del constructor | Resolución MinEnergía 40773 de 2023 (vigente desde finales de 2024) | ⚠️ Fuera del alcance del software | **Validar** desde qué tamaño de instalación aplica (anexo técnico, sección 1.2) |
| 14 | Instalación eléctrica del equipo: **RETIE** | Resolución 40117 de 2024, modificada por 40304 de 2025 y 40284 de 2026 | ⚠️ Fuera del alcance del software | El circuito dedicado debe hacerlo un técnico electricista habilitado. Por eso está en las exclusiones predeterminadas |
| 15 | Trabajo en alturas desde 2 m: capacitación certificada y medidas de protección | Resolución MinTrabajo 4272 de 2021 | ⚠️ Fuera del alcance del software | Técnicos con curso vigente; afiliación a ARL |
| 16 | Manejo de refrigerantes: buenas prácticas, recuperación, no liberar a la atmósfera | Programa de la Unidad Técnica Ozono, MinAmbiente | ⚠️ Fuera del alcance del software | Certificar a los técnicos en la norma de competencia SENA de buenas prácticas (ver nota 2.3) |

## 2. Correcciones al documento de referencia recibido

1. **"RITE" es un reglamento de España, no de Colombia.** El equivalente colombiano es el **RETSIT** (Resolución 40773 de 2023 del MinEnergía). Las guías ASHRAE y ACAIRE son referencias técnicas voluntarias, no leyes.
2. **Los precios de referencia** del documento (instalación $150.000–$350.000, mantenimiento $200.000–$300.000, etc.) **no son normas**. Son valores de mercado sin fuente oficial. Cotizaire no los usa: cada tarifa se toma del catálogo propio.
3. **Certificación SENA en manejo de refrigerantes.** MinAmbiente la promueve y ha certificado más de 10.000 técnicos, pero **no encontré una norma oficial que la declare obligatoria** para todos los técnicos. Es muy recomendable y la exigen muchos contratos empresariales y públicos.
4. **"Régimen No Responsable de IVA"** solo aplica a ciertas personas naturales. Una S.A.S. que vende bienes y servicios gravados es responsable de IVA. Validar con el RUT.
5. **Tiempos de respuesta de 24–48 horas (SLA)** y **pagos 50/50 o 70/30** son prácticas comerciales, no obligaciones de la Ley 1480. Cotizaire los permite en "Forma de pago" y "Tiempo de entrega o ejecución".
6. **ARL "riesgo 4 o 5"**: la clase de riesgo depende de la actividad registrada ante la ARL. No la verifiqué para este caso; consultar con la ARL.
7. La Ley 1480 protege al **consumidor final**. Con empresas que compran para su actividad (hoteles, industria) rige principalmente el Código de Comercio. Las condiciones del PDF sirven para ambos casos.

## 3. Cambios técnicos en Cotizaire 1.4.0

- Base de datos: columnas nuevas en `quotes` (garantía, exclusiones, tiempo de ejecución y AIU) y en `clients` (autorización de datos). La migración es automática, no borra información y se puede ejecutar varias veces.
- PDF: régimen de IVA, condiciones comerciales completas, IVA por tarifa o AIU, garantía, exclusiones, información legal y bloque de aceptación con firma. Una cotización típica cabe en una hoja.
- Formulario: secciones "Condiciones de la oferta" y "Liquidación de impuestos", con cálculo en vivo de IVA o AIU.
- Clientes: autorización de datos con fecha y medio, columna de estado e importación y exportación de esos campos.
- Guía de apoyo: tarjeta "Cumplimiento legal" con las reglas operativas.
- Configuración nueva en `.env`: `COTIZAIRE_COMPANY_TAX_REGIME`, `COTIZAIRE_COMPANY_WEBSITE`, `COTIZAIRE_WARRANTY_LABOR_MONTHS`, `COTIZAIRE_DEFAULT_PAYMENT_TERMS`, `COTIZAIRE_DEFAULT_DELIVERY_TIME`.

## 4. Pendientes de la empresa

- [x] Correo oficial confirmado con el portafolio: `construairedelcaribe@gmail.com` (corregido en la app y la web).
- [ ] Definir los meses de garantía de la mano de obra.
- [ ] Revisar el RUT (régimen de IVA) y el uso de AIU con el contador.
- [ ] Hacer revisar la política de tratamiento de datos por un abogado y publicarla.
- [ ] Consultar el RNE antes de contactar la lista de clientes potenciales.

## 5. Fuentes oficiales

- Ley 1480 de 2011, Estatuto del Consumidor: https://normas.cra.gov.co/gestor/docs/ley_1480_2011.htm
- Código de Comercio, arts. 845 y siguientes: https://normativa.colpensiones.gov.co/colpensiones/docs/codigo_comercio_pr026.htm
- Ley 1581 de 2012, protección de datos: https://www.saludcapital.gov.co/Normo/gsp/ley_1581_de_2012.pdf
- Decreto 1377 de 2013: https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=53646
- Oficio DIAN 4761 de 2019 (AIU y base gravable del IVA en construcción): https://normograma.dian.gov.co/dian/compilacion/docs/oficio_dian_4761_2019.htm
- Resolución DIAN 000165 de 2023 (factura electrónica): https://normograma.dian.gov.co/dian/compilacion/docs/resolucion_dian_0165_2023.htm
- Ley 2300 de 2023, alcance según la CRC: https://crcom.gov.co/sites/default/files/normatividad/2024514107.pdf y https://www.crcom.gov.co/sites/default/files/normatividad/2024537299.pdf
- RETSIT, Resolución 40773 de 2023: https://www.minenergia.gov.co/es/misional/energia-electrica-2/reglamentos-tecnicos/reglamento-t%C3%A9cnico-de-sistemas-e-instalaciones-t%C3%A9rmicas-retsit/ y texto completo en https://gestornormativo.creg.gov.co/gestor/entorno/docs/resolucion_minminas_40773_2023.htm
- RETIE, Resolución 40117 de 2024: https://normograma.dian.gov.co/dian/compilacion/docs/resolucion_minminas_40117_2024.htm; modificaciones: https://gestornormativo.creg.gov.co/gestor/entorno/docs/resolucion_minminas_40304_2025.htm y https://gestornormativo.creg.gov.co/gestor/entorno/docs/resolucion_minminas_40284_2026.htm
- Resolución 4272 de 2021, trabajo en alturas: https://normativa.colpensiones.gov.co/colpensiones/compilacion/docs/resolucion_mtra_4272_2021.htm
- MinAmbiente, Unidad Técnica Ozono, sector de refrigeración y aire acondicionado: https://www.minambiente.gov.co/asuntos-ambientales-sectorial-y-urbana/sector-de-refrigeracion-y-acondicionamiento-de-aire/
- MinAmbiente, boletín sobre certificación de técnicos: https://www.minambiente.gov.co/wp-content/uploads/2021/10/Boletin-4-2017_Certificacion_tecnicos_RAC.pdf
