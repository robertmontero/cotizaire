# Cotizaire 2.0 — Gestión comercial y técnica

Cotizaire es una aplicación local para Windows para gestionar clientes, productos, inventario, servicios, cotizaciones comerciales y generación de PDF.

## Novedades 2.0
- **Cotizaire.exe**: programa de escritorio con ventana propia (maximizada y adaptable a la pantalla). Se genera con `crear_exe.bat`, ver abajo.
- **Diseño con la identidad del logo 2026**: azul noche `#0B1D30` y naranja Construaire `#F26A1E`, con el emblema de la empresa.
- **Catálogo de dos tipos, Producto y Servicio**, con **códigos de 4 dígitos** y una sola numeración para todo el catálogo (`0001`, `0002`…). Si el código se deja vacío se asigna el siguiente; "7" se guarda como `0007`; un código no se repite entre productos y servicios. Al abrir por primera vez, los códigos antiguos (SER-0001, EQ-0002…) se renumeran solos: primero servicios y luego productos. Antes se guarda un respaldo en `backups/`. Las cotizaciones ya emitidas conservan sus códigos.
- **PDF más limpio, en una hoja**: sin régimen de IVA, sin estado, sin moneda, sin bloque de firmas ni "Información legal". Totales: Subtotal, Descuento, IVA y TOTAL. "Observaciones" queda al lado de los totales; garantía y observaciones se incluyen o no con una casilla en cada cotización. Al final queda una nota breve de tratamiento de datos. Tipografía Carlito incrustada (SIL OFL), con todos los caracteres, por ejemplo µ.

## Qué incluye
- Panel principal, clientes, catálogo de productos/inventario y servicios.
- Consecutivos incrementales para productos y servicios si el código se deja vacío.
- Edición de cotizaciones no aprobadas, duplicación y eliminación con confirmación explícita.
- En una instalación nueva, se crea una base SQLite propia, con tablas vacías y sin clientes/productos/servicios de demostración.
- PDF comercial de una hoja con el logotipo de Construaire del Caribe S.A.S., datos de empresa, tablas de alto contraste y cantidades normalizadas.
- Importación y exportación Excel (.xlsx) y CSV de clientes, productos y servicios.
- Guía de apoyo dentro de la navegación.
- SQLite para operación local; los datos y PDF se guardan fuera del código dentro de `instance/`.
- Configuración con Pydantic Settings (`.env` opcional).
- Log rotativo en `logs/cotizaire.log` y registros de arranque en `logs/`.
- Scripts ocultos de inicio y un script de detención explícita.

## Cumplimiento legal
Cada cotización incluye lo que exige la normativa colombiana para una oferta comercial a consumidores y empresas. El detalle con normas y enlaces oficiales está en `CUMPLIMIENTO_LEGAL.md` del proyecto.
- IVA discriminado por tarifa y total con IVA en pesos colombianos (Ley 1480 de 2011, arts. 23 y 26).
- Garantía por escrito, opcional por cotización (equipos según fabricante; mano de obra configurable con `COTIZAIRE_WARRANTY_LABOR_MONTHS`). Recomendado incluirla cuando se vende a consumidor final.
- Vigencia, forma de pago, tiempo de ejecución y exclusiones de la oferta (Código de Comercio, arts. 845 y 846).
- Liquidación opcional por AIU para contratos de construcción (IVA sobre la utilidad, Decreto 1625 de 2016, art. 1.3.1.7.9).
- Nota breve de tratamiento de datos (Ley 1581 de 2012). Desde 2.0 el PDF ya no incluye el bloque de firmas ni la nota "no es factura", a pedido de la empresa.
- Registro de la autorización de tratamiento de datos de cada cliente: fecha y medio (Ley 1581 de 2012; Decreto 1377 de 2013).
- Las bases de datos 1.3.x se actualizan solas al iniciar (se agregan columnas, no se borra información).

## Empresa
**CONSTRUAIRE DEL CARIBE S.A.S.** · NIT 900822765-8  
Calle 9 N° 20A-05, Santa Marta, Magdalena  
311 507 0712 · 300 526 5226 · construairedelcaribe@gmail.com

## Cotizaire.exe (programa de escritorio)
1. En un equipo con Windows y conexión a internet, haz doble clic en **`crear_exe.bat`** (solo una vez; tarda de 3 a 10 minutos).
2. Al terminar se abre la carpeta `Cotizaire_programa` con **`Cotizaire.exe`**. Cópialo a cualquier equipo con Windows 10 u 11: no necesita Python ni internet.
3. Doble clic en `Cotizaire.exe`: abre en su propia ventana. "Abrir PDF" abre la cotización en el lector de PDF de Windows.
- Los datos quedan en `%LOCALAPPDATA%\Cotizaire` (clientes, catálogo, cotizaciones, PDF, registros). Para actualizar se reemplaza solo el `.exe` y los datos se conservan.
- La ventana propia usa WebView2 de Microsoft Edge (incluido en Windows 10/11). Si falta, Cotizaire abre en el navegador con una ventana pequeña para cerrarlo.
- Al no tener firma digital comercial, Windows puede mostrar "Windows protegió su PC": **Más información → Ejecutar de todas formas**.
- Para traer los datos de la versión con `.bat`: con Cotizaire cerrado, copia la carpeta `instance` dentro de `%LOCALAPPDATA%\Cotizaire`.

## Inicio en Windows (versión con .bat, sin empaquetar)
1. Descomprime el ZIP en una carpeta local con permisos de escritura.
2. Haz doble clic en **`start_app.bat`**, o en `launch_hidden.vbs` si quieres que arranque sin ventana. No hace falta nada más.

`start_app.bat` hace todo en orden, y cada paso también es un archivo independiente para resolver problemas:

| Paso | Archivo | Qué hace | Úsalo solo cuando… |
|---|---|---|---|
| 1 | *(dentro de `start_app.bat`)* | Verifica `.venv` con `herramientas/verificar_entorno.py`. Si está sano, salta al paso 4 (inicio en segundos) | — |
| 2 | `instalar_python.bat` | Busca Python 3.11+. Si falta, descarga Python 3.12.10 de python.org, verifica la firma digital y lo instala solo para el usuario (sin administrador) | Aparece "No se encontró Python" |
| 3 | `entorno_virtual.bat` | Crea o repara `.venv`; instala `requirements.txt` si faltan paquetes o si el archivo cambió | Hay errores de dependencias. Con **`entorno_virtual.bat /recrear`** se borra y reconstruye `.venv` (no toca los datos) |
| 4 | `app.bat` | Arranca el servidor en segundo plano, busca un puerto libre (8765 por defecto), reutiliza una instancia abierta y abre el navegador | La app no abre o se cierra. Con **`app.bat /consola`** el servidor corre en la ventana y muestra los errores |
| — | `stop_app.bat` | Detiene el servidor, verificando que el PID sea de Cotizaire | Para cerrar la app o antes de reparar |

- Si `launch_hidden.vbs` detecta que hay que instalar o reparar algo, abre una ventana visible para mostrar el progreso.
- En la primera ejecución la aplicación crea una base SQLite nueva con los catálogos vacíos.
- Al actualizar Cotizaire, si cambió `requirements.txt`, el paso 3 instala lo nuevo automáticamente en el siguiente inicio.
- Registros: `logs/instalacion.log` (pasos 2 y 3) y `logs/startup.log` (paso 4).

Se requiere Python 3.11 o superior y conexión a internet durante la instalación inicial si las dependencias no están disponibles en caché. Una vez instaladas, la operación y base de datos son locales y no necesitan internet. No se usa una CDN para CSS/JS; se conserva el frontend local para mejorar la disponibilidad offline.

Los registros del servidor están en `logs/server.stdout.log` y `logs/server.stderr.log`. La aplicación también rota `logs/cotizaire.log`.

## Configuración
Opcionalmente copia `.env.example` como `.env` y personaliza variables `COTIZAIRE_*`. Pydantic Settings valida los tipos al iniciar. No compartas un `.env` con datos privados.
- `COTIZAIRE_INSTANCE_DIR`: ubicación de datos y PDF.
- `COTIZAIRE_LOG_LEVEL`: nivel de registro.
- `COTIZAIRE_COMPANY_*` y `COTIZAIRE_BRAND_*`: identidad de la empresa.

El inicio gráfico usa `127.0.0.1` para que el servidor no quede expuesto por defecto a la red.

## Importación / exportación
Desde **Guía de apoyo**:
- Exporta catálogos como Excel con encabezados y filtros; también se admite CSV.
- Descarga plantillas Excel y rellena los encabezados exactos.
- Importa `.xlsx` o `.csv`. Para actualizar productos y servicios se usa el código; para clientes, la identificación si está informada.
- Revisa los resultados de insertados/actualizados/omitidos tras cada importación.
- Haz respaldo antes de actualizaciones masivas.

## Arquitectura
- `routers/`: HTTP, formularios y respuestas.
- `services/`: reglas de negocio, cálculos, PDF, importaciones/exportaciones.
- `repositories/`: operaciones de persistencia SQLite.
- `models/`: esquemas Pydantic para validar clientes, productos y servicios.
- `templates/` y `static/`: interfaz y estilos locales.
- `instance/`: SQLite y PDF.
- `backups/`, `logs/`: operación y diagnóstico.

## Limitaciones de alcance
- Es una aplicación local de un solo equipo, no multiusuario en red.
- SQLite opera offline; la sincronización automática SQLite/PostgreSQL no está implementada.
- No es software de facturación electrónica ni determina el tratamiento tributario de cada producto/servicio. La configuración fiscal debe validarse con el responsable contable.
- Las existencias iniciales se registran en productos. Un flujo completo de compras, reservas, salidas y conciliación de inventario sigue siendo necesario antes de operación de bodega en producción.
- Las actualizaciones de cotizaciones aprobadas están bloqueadas; duplica la propuesta para crear una nueva.
- Antes de uso en producción, valida la base de datos existente y aplica una política de respaldos.

## Desarrollo y pruebas
```powershell
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

El botón **Eliminar cotización** solicita confirmación antes de borrar la cotización, sus conceptos y el PDF generado. La eliminación es permanente; exporta o respalda la información antes de limpiar datos comerciales.

Para crear el ZIP limpio del código (genera `dist/Cotizaire_v2_3_0.zip`):
```powershell
python build_release.py
```
