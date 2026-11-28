# Cotizaire — Design System 2.0

## Identidad de la empresa (logo 2026)
Logo de **Construaire del Caribe S.A.S.**: media luna naranja que abraza seis franjas de aire en degradé de azul claro a azul negro. Archivos maestros en vector (SVG) con el texto convertido a trazos: versiones vertical, horizontal, sobre fondo oscuro, horizontal con letras blancas, emblema solo e ícono de app.
- Naranja Construaire: `#F26A1E` — logo, superficies grandes, líneas y acentos.
- Naranja botón: `#C94F0C` — botones con texto blanco (contraste AA 4.6:1). El naranja de marca con texto blanco no alcanza AA (3.06:1).
- Azul noche: `#0B1D30` — textos, encabezados de tabla, pie de página, fondos oscuros.
- Azul profundo: `#1F5E8C` — enlaces, íconos, fila de total del PDF (blanco encima: 6.9:1).
- Franjas de aire: `#A9BFD3` `#7896B2` `#4D6E8F` `#2D4C6C` `#18324D` `#0A1A2B`.
- Tipografía del logo: Lora SemiBold y Lora (SIL OFL). Alternativa aprobable: Poppins.
- Escribir el nombre como en el logo: **Construaire del Caribe S.A.S.**

## Interfaz de Cotizaire (2.0)
Desde 2.0 la interfaz usa la identidad de la empresa: barra lateral azul noche `#0B1D30` con el emblema del logo, indicador activo y botones en naranja (`#C94F0C` para botones con texto blanco), enlaces y encabezados de tabla en azul (`#1F5E8C` / `#0B1D30`), fondo `#F3F6F9`. La capa de estilos "2.0" va al final de `app.css`.

## Principios
1. Contraste explícito: encabezado de tabla oscuro con texto blanco; texto oscuro sobre superficies claras.
2. Jerarquía clara: una acción primaria por sección, acciones secundarias neutrales.
3. Espaciado consistente y tarjetas discretas, sin exceso de sombras o gradientes.
4. Formularios con etiquetas claras y foco visible.
5. Responsive layout, navegación usable en escritorio y móvil.
6. No usar CDN externo para estilos o scripts: la interfaz debe continuar disponible sin internet una vez instalada.
7. La cotización PDF es un documento comercial de la empresa, no una copia de la vista HTML.

## Tablas
- Interfaz: encabezados fondo `#303942`, texto `#FFFFFF`, tipografía pequeña semibold.
- PDF comercial: encabezados azul noche `#0B1D30`, total en azul profundo `#1F5E8C`, líneas en naranja `#F26A1E`. Tipografía Carlito incrustada. Una hoja: Observaciones al lado de los totales; garantía y observaciones opcionales.
- Filas alternadas: blanco / gris muy claro.
- Hover: azul claro.
- Nunca depender de `TEXTCOLOR` en celdas de ReportLab para colorear el texto dentro de un `Paragraph`; los estilos de párrafo deben declarar explícitamente `textColor`.

## Capas técnicas
- Routers: HTTP y presentación, sin SQL directo.
- Services: reglas de negocio y orquestación.
- Repositories: operaciones SQL.
- Settings: configuración tipada y cargada por Pydantic Settings.
- Logging: registro rotativo para aplicación; salida/error de servidor a archivos separados.

## Identidad del producto y de la empresa
- La aplicación se llama **Cotizaire** y se presenta con el emblema de Construaire del Caribe en la barra lateral.
- Los PDF comerciales y la web corporativa usan el logotipo de **Construaire del Caribe S.A.S.** y su paleta (naranja y azul noche).
- Catálogo: solo Producto y Servicio; códigos de 4 dígitos con una sola numeración.

## Operaciones destructivas
La eliminación de una cotización exige confirmación explícita en la interfaz. La operación elimina la cabecera, sus conceptos relacionados y el PDF generado; no hay papelera ni recuperación automática.
