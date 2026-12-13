<div align="center">

# 🏋️ GenteFit · Intercambio con Odoo

**Reservas de clases dirigidas en .NET 10 que se entienden con el ERP Odoo 18 a través de XML y Python**

![.NET 10](https://img.shields.io/badge/.NET-10-512BD4?logo=dotnet&logoColor=white)
![ASP.NET Core MVC](https://img.shields.io/badge/ASP.NET_Core-MVC-512BD4)
![EF Core](https://img.shields.io/badge/EF_Core-10-6C3483)
![SQL Server](https://img.shields.io/badge/SQL_Server-2022-CC2927?logo=microsoftsqlserver&logoColor=white)
![Odoo 18](https://img.shields.io/badge/Odoo-18-714B67?logo=odoo&logoColor=white)
![Python](https://img.shields.io/badge/Python-XML--RPC-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-9_xUnit_·_15_unittest-2E7D32)

![Pantalla de intercambio con Odoo](docs/intercambio-odoo/img/web/07_resultado_carga_clientes.png)

</div>

---

## De qué va esto

GenteFit es una cooperativa de centros deportivos. Tiene una aplicación web para reservar clases (aforo de 16, lista de espera automática, roles…) y quiere usar **Odoo** como ERP. Este proyecto hace que las dos se pasen datos, en las dos direcciones.

- **Clientes**: de la app a Odoo y de vuelta. En Odoo son contactos (`res.partner`) y el DNI va en el campo «Referencia».
- **Actividades**: de la app a Odoo, como productos de tipo servicio con el código `GF-ACT-000N`.
- Todo pasa por **ficheros XML**, y la parte de Odoo la hacen **scripts de Python con XML-RPC**.
- Se puede hacer **desde la consola** (menú de Python y Demo de .NET) y **desde la web**, con la misma lógica por detrás.

> **Producto 5 · Odoo como ERP de la cooperativa.** La carpeta [`erp/`](erp/README.md) instala con un comando un Odoo 18 configurado para GenteFit: módulo propio de centros, salas, sesiones y reservas, usuarios con roles, contabilidad española con cierres y modelo 303, y logística con tres escenarios. Usa los mismos códigos (`GF-ACT-000N`, DNI en «Referencia») que este intercambio.

## Cómo viajan los datos

```mermaid
flowchart LR
    subgraph APP["GenteFit (.NET 10)"]
        WEB["Web MVC<br/>Intercambio con Odoo"]
        DEMO["Demo de consola"]
        NEG["ServicioIntercambio<br/>(exportar / importar XML)"]
        BD[("SQL Server<br/>+ lote_intercambio")]
        WEB --> NEG
        DEMO --> NEG
        NEG <--> BD
    end

    SAL["xml/salida/<br/>clientes_CLI-….xml<br/>actividades_ACT-….xml"]
    ENT["xml/entrada/<br/>clientes_odoo.xml"]

    subgraph PY["odoo/ (Python)"]
        A2O["app_a_odoo.py"]
        O2A["odoo_a_app.py"]
        PUENTE["puente_web.py"]
    end

    ODOO[("Odoo 18<br/>Contactos · Ventas")]

    NEG -- "1 · exportar" --> SAL
    SAL -- "2 · cargar" --> A2O
    A2O -- "XML-RPC · upsert" --> ODOO
    ODOO -- "XML-RPC" --> O2A
    O2A -- "3 · traer" --> ENT
    ENT -- "4 · importar" --> NEG
    WEB -. "lanza con una orden<br/>y lee un JSON" .-> PUENTE
    PUENTE --> A2O
    PUENTE --> O2A
```

Los cuatro pasos son los mismos en la consola y en la web:

| # | Paso | Quién lo hace | Resultado |
|:-:|---|---|---|
| 1 | Exportar clientes o actividades | `ServicioIntercambio` (C#) | XML en `xml/salida/` + fila en la tabla `lote_intercambio` |
| 2 | Cargar un lote en Odoo | `app_a_odoo.py` | Crea o actualiza (nunca duplica) contactos y productos |
| 3 | Traer los clientes de Odoo | `odoo_a_app.py` | `xml/entrada/clientes_odoo.xml` |
| 4 | Importar en la aplicación | `ServicioIntercambio` (C#) | Clientes nuevos; los que fallan se descartan diciendo por qué |

### ¿Por qué la web llama a Python y no habla con Odoo directamente?

Porque así **solo hay una versión de la lógica**. El mapeo de campos, el upsert por clave, la lectura segura del XML y los errores de conexión ya están en Python y tienen sus pruebas. Si la web lo reescribiera en C# habría dos sitios que mantener y tarde o temprano dirían cosas distintas.

```mermaid
sequenceDiagram
    actor U as Encargado/a
    participant W as IntercambioController
    participant S as ServicioPuenteOdoo
    participant P as puente_web.py
    participant O as Odoo 18

    U->>W: POST Cargar(CLI-20261206-152933)
    W->>S: CargarLote(id)
    S->>P: python puente_web.py cargar CLI-…
    P->>O: search / create / write (XML-RPC)
    O-->>P: ids
    P-->>S: {"ok": true, "creados": 0, "actualizados": 6, ...}
    S-->>W: RespuestaPuente
    W-->>U: Redirect + mensaje (patrón PRG)
```

## La pantalla web

Menú **Intercambio con Odoo** (roles administrador y encargado).

| | |
|:-:|:-:|
| ![Inicio](docs/intercambio-odoo/img/web/02_intercambio_inicio.png) | ![Confirmar carga](docs/intercambio-odoo/img/web/06_confirmar_carga_clientes.png) |
| **Inicio**: conexión, pasos 1-4 y lotes | **Confirmación** antes de mandar nada a Odoo |
| ![Traer](docs/intercambio-odoo/img/web/10_traer_clientes.png) | ![Importar](docs/intercambio-odoo/img/web/11_importar_clientes.png) |
| **Traer** los clientes de Odoo a XML | **Importar** en la app, con los descartes explicados |
| ![XML mal formado](docs/intercambio-odoo/img/web/13_error_xml_mal_formado.png) | ![Odoo apagado](docs/intercambio-odoo/img/web/14_error_odoo_apagado.png) |
| XML mal formado: no se importa nada (X-02) | Odoo apagado: aviso claro, la web no se cae |

![Parámetros de conexión](docs/intercambio-odoo/img/web/16_parametros.png)

*Parámetros de conexión: se guardan en `odoo/.env`. La clave API nunca vuelve a la pantalla.*

## Decisiones que vale la pena explicar

| Decisión | Por qué | Lo que se descartó |
|---|---|---|
| **Upsert por clave**: DNI (`ref`) en clientes y `GF-ACT-000N` (`default_code`) en actividades | Cargar dos veces el mismo lote no duplica nada: lo que existe se actualiza | Buscar por nombre (dos «Ana García» se pisarían) o por id interno (cambia entre bases de datos) |
| **Archivar en vez de borrar** (`active = false`) | Odoo guarda el histórico de ventas y facturas de ese contacto | Borrar: rompería registros relacionados |
| **Lotes registrados** en `lote_intercambio` | Saber qué se exportó, cuándo, cuántos y quién | Ficheros sueltos sin rastro |
| **`defusedxml`** en Python y `DtdProcessing.Prohibit` en .NET | Un XML con entidades externas (XXE) podría leer ficheros del servidor | El parser por defecto |
| **Escritura atómica** (fichero `.tmp` y luego `os.replace`) | Si algo falla a medias, no queda un XML cortado | Escribir directamente el fichero final |
| **Clave API en `odoo/.env`** (fuera de Git) y por stdin al script | No aparece ni en el código, ni en el repo, ni en la lista de procesos | Ponerla en el código o como argumento |
| **Patrón PRG** en la web (POST → Redirect → GET) | Recargar la página no repite la exportación ni la carga | Devolver la vista desde el POST |
| **Lista blanca de ficheros** en «Importar» | Solo se aceptan nombres que están en `xml/entrada/`: nadie puede pedir otra ruta del servidor | Aceptar una ruta libre |

## Errores comunes y cómo reacciona

| Situación | Qué pasa |
|---|---|
| Odoo apagado o URL mal | «No se puede conectar con Odoo…» con el motivo y la pista de arrancarlo. No se toca nada |
| Usuario o clave API incorrectos | Mensaje claro; se cambian en «Parámetros de conexión» |
| Falta configuración | Indica qué variables faltan y que se ejecute el instalador |
| XML que no existe (X-01), mal formado o con DTD (X-02) o con otro formato (X-03) | No se importa nada |
| Un cliente con datos malos o DNI repetido | Se descarta ese, con su línea, y se importan los demás |
| Contacto de Odoo sin DNI | Se avisa y no se exporta |
| SQL Server caído | Pantalla 503 con botón «Reintentar» |
| Falta Python o `defusedxml` | Mensaje que manda al instalador |

## Puesta en marcha

> 📘 Paso a paso y con capturas: **[Manual de instalación](docs/MANUAL_INSTALACION.md)** (Odoo e intercambio) y **[INSTALACION.md](docs/INSTALACION.md)** (la app y SQL Server en Windows, macOS y Linux).

Hace falta: SDK de .NET 10, Docker y Python 3.

**1 · Base de datos y web** (en la raíz del proyecto)

```bash
export GENTEFIT_BD="Server=localhost,1433;Database=GenteFitDB;User Id=sa;Password=<tu-contraseña>;TrustServerCertificate=True"
export GENTEFIT_ADMIN_PASSWORD="<contraseña-de-8-o-más>"
dotnet run --project src/GenteFit.Web
```

En Windows, si no defines `GENTEFIT_BD`, se usa LocalDB. La web aplica las migraciones y, si no hay usuarios, crea `admin` con la contraseña de `GENTEFIT_ADMIN_PASSWORD`.

**2 · Odoo y el intercambio** (en la carpeta `odoo/`)

```bash
./instalar.sh          # Windows: instalar.bat
```

El instalador levanta Odoo 18 + PostgreSQL 16 en Docker, crea la base de datos con Contactos y Ventas, crea el entorno `.venv` con lo necesario y guarda la conexión en `odoo/.env`.

**3 · Usarlo**

- Web: entra como `admin` → **Intercambio con Odoo**.
- Consola: `./intercambio.sh` (Windows: `intercambio.bat`) para el lado de Odoo y `dotnet run --project src/GenteFit.Demo` para exportar e importar.

## Documentación

| Documento | Para quién | Qué tiene |
|---|---|---|
| 📗 [Manual de usuario](docs/MANUAL_USUARIO.md) | Administración de la cooperativa | Procesos de trabajo paso a paso (consola y web), menú, mensajes y preguntas frecuentes |
| 📘 [Manual de instalación](docs/MANUAL_INSTALACION.md) | Quien instala | Instalador automático, comprobación, uso diario y problemas frecuentes |
| 🛠️ [Instalación de la app](docs/INSTALACION.md) | Quien instala | .NET, SQL Server y la web en Windows, macOS y Linux |
| 🔧 [Guía técnica del intercambio](docs/intercambio-odoo/MANUAL_intercambio_odoo.md) | Desarrollo | Instalación manual de Odoo, mapeo de campos, errores controlados, ficheros |
| 🗄️ [Persistencia y XML](docs/persistencia/PERSISTENCIA_Y_XML.md) | Desarrollo | Capa de datos con EF Core, traducción de errores SQL, lectura XML tolerante a errores |

## Estructura

```
GenteFit/
├── src/
│   ├── GenteFit.Datos/       Entidades, Fluent API, DbContext, migraciones, traducción de errores SQL
│   ├── GenteFit.Negocio/     Servicios: reservas, clientes, actividades, usuarios, login,
│   │                         ServicioIntercambio (XML) y ServicioPuenteOdoo (llama a Python)
│   ├── GenteFit.Web/         MVC con roles; IntercambioController + vistas Intercambio/
│   ├── GenteFit.Demo/        Consola: CRUD de clientes, exportar/importar XML, lotes, errores
│   ├── GenteFit.Pruebas/     xUnit
│   └── GenteFit.PruebasOrm/  Comparativa EF Core, Dapper, ADO.NET y NHibernate (prototipos)
├── odoo/
│   ├── docker-compose.yml    Odoo 18 + PostgreSQL 16
│   ├── instalar.*            Instalador automático
│   ├── intercambio.*         Menú de consola
│   ├── app_a_odoo.py         App → Odoo (upsert)
│   ├── odoo_a_app.py         Odoo → xml/entrada
│   ├── puente_web.py         Lo que llama la web (responde una línea JSON)
│   ├── conexion_odoo.py      Conexión, configuración y errores
│   ├── tests/                15 pruebas con Odoo simulado (mock)
│   └── pruebas/              XML de prueba: mal formado, XXE…
├── erp/                      Producto 5: Odoo 18 como ERP (módulo gentefit_erp, OCA, scripts, instalador)
├── xml/entrada/              Ficheros para importar (sí van a Git)
├── xml/salida/               Exportaciones (fuera de Git)
└── docs/                     Manuales, guías técnicas y capturas
```

## Pruebas

```bash
dotnet test src/GenteFit.Pruebas                               # en la raíz
../.venv/bin/python -m unittest discover -s tests -v           # en odoo/
```

Las de Python usan un Odoo simulado, así que no hace falta tenerlo levantado. Cubren el mapeo de campos, el upsert (crear, actualizar y descartar), XML mal formado, inexistente y con XXE, DNI repetido, la configuración y Odoo apagado.

## Autor

**Argos Anton Panchón** · ArgosDev · FP.452, UOC 2026-1
