<div align="center">

# 🏢 GenteFit · ERP Odoo (Producto 5)

**Odoo 18 configurado para la cooperativa GenteFit: estructura propia, usuarios y roles, contabilidad española y logística**

![Odoo 18](https://img.shields.io/badge/Odoo-18_Community-714B67?logo=odoo&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![OCA](https://img.shields.io/badge/OCA-8_módulos-875A7B)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Pruebas](https://img.shields.io/badge/pruebas-12_de_12-2E7D32)

FP.452 · UOC 2026-1 · Aula P59 · **ArgosDev** · Argos Anton Panchón

</div>

---

## Qué hay aquí

| Pieza | Qué hace |
|---|---|
| `addons/gentefit_erp/` | Módulo propio: centros, salas, actividades, sesiones y reservas, con aforo de 16, lista de espera automática y sin reservas duplicadas. Amplía contactos (socios) y productos (reposición). Grupos Monitor < Recepción < Encargado < Dirección, informes PDF y pantalla de cierre de periodos. |
| `addons/oca/` | Ocho módulos de la OCA, sin modificar: libro mayor, modelo 303, años fiscales, rangos de fechas y cierre del ejercicio. Licencias en [NOTICE.md](NOTICE.md). |
| `scripts/` | Carga de datos de ejemplo, contabilidad (ejercicios, cierre, reapertura, pago único, bloqueos), los tres escenarios del pedido, el modelo 303, el cierre de 2026 sin apertura y las pruebas. |
| `instalar.py` / `.sh` / `.bat` | Lo instala todo con un comando. |
| `video/` | Graba la demostración en Chrome (sin Playwright, por el protocolo de depuración) con subtítulos. |
| `herramientas/` | Genera la memoria en Word con sus figuras. |

## Puesta en marcha

Necesitas Docker Desktop arrancado y Python 3.

```bash
python3 instalar.py        # en esta carpeta (erp/). En Windows: py instalar.py o doble clic en instalar.bat
```

El instalador crea `.env` con una contraseña aleatoria de pruebas (no se sube a Git), crea la base de datos `gentefit` en español, instala el módulo con sus dependencias y carga los datos. Si la base de datos ya existe, no la vuelve a cargar. Al terminar: <http://localhost:8070>.

> El puerto escucha solo en `127.0.0.1`, porque es un entorno de pruebas. Se usa el 8070 para que no choque con el Odoo del intercambio (carpeta `odoo/`, puerto 8069).

## Usuarios de prueba

Todos comparten la contraseña de `GENTEFIT_P5_PASSWORD` del fichero `.env`.

| Login | Persona | Rol |
|---|---|---|
| `direccion@gentefit.example` | Marta Soler | Dirección + administración técnica |
| `contable@gentefit.example` | Andrea Ferrer | Dirección |
| `encargado@gentefit.example` | Pau Gimeno | Encargado de centro |
| `recepcion@gentefit.example` | Laura Vidal | Recepción |
| `monitor1@gentefit.example` | Hugo Martí | Monitor |
| `monitor2@gentefit.example` | Nerea Campos | Monitor |

Todos los nombres, DNI, CIF y correos son inventados.

## Pruebas

```bash
docker compose run --rm -T odoo odoo shell -d gentefit --no-http < scripts/pruebas.py     # en erp/
```

Comprueban, contra el propio Odoo y deshaciendo todo al final: aforo y lista de espera, promoción al cancelar, reserva duplicada, volver a reservar tras cancelar, sala ocupada, sesión cancelada, aforo 0, asiento nuevo en periodo cerrado, modificar un asiento cerrado, asiento descuadrado, regla de registro del monitor y permisos de recepción.

## Grabar el vídeo y generar la memoria

```bash
SALIDA=/ruta/salida node video/grabar.js                                   # Odoo arrancado; deja capturas, PDF, mp4 y srt
python3 herramientas/figuras_p5.py /ruta/figuras
python3 herramientas/memoria_p5.py --capturas /ruta/salida/capturas --figuras /ruta/figuras \
    --pruebas pruebas.txt --salida /ruta/docs --video URL --repo URL --sites URL --srt /ruta/salida/video/GenteFit_P5_demo.srt
```

El vídeo cambia datos (cancela una reserva, reabre y cierra ejercicios, bloquea 2026): conviene hacer una copia con `pg_dump` antes y restaurarla para repetir la toma.

## Estructura

```
erp/
├── addons/
│   ├── gentefit_erp/        models/ · views/ · security/ · report/ · data/ · static/
│   └── oca/                 módulos de la OCA (rama 18.0)
├── scripts/                 pais · cargar_datos · contabilidad · pedido · aeat · preparar_cierre_2026 · pruebas
├── video/                   navegador.js (CDP) · grabar.js (guion de la demo)
├── herramientas/            docx_gf.py · figuras_p5.py · memoria_p5.py · base_estilos/
├── docker-compose.yml
├── instalar.py · instalar.sh · instalar.bat
└── variables.ejemplo
```
