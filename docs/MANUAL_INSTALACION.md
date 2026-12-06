# 📘 Manual de instalación · Intercambio GenteFit ↔ Odoo

> **La instalación es automática.** Un solo programa, `instalar.py`, prepara todo y deja la configuración hecha, sin abrir Odoo ni editar ficheros a mano.

**Contenido:** [Qué se instala](#1-qué-se-instala) · [Requisitos](#2-requisitos-previos) · [Paso a paso](#3-instalación-paso-a-paso) · [Comprobación](#4-comprobación) · [Uso diario](#5-uso-diario-parada-y-desinstalación) · [Problemas](#6-problemas-frecuentes)

> La aplicación GenteFit (web y base de datos SQL Server) se instala aparte: [INSTALACION.md](INSTALACION.md). Este manual es para la parte de Odoo y el intercambio.

---

## 1. Qué se instala

| Componente | Versión | Para qué sirve |
|---|---|---|
| **Odoo** | 18 (Docker) | El ERP de la cooperativa. Se instala con las apps Contactos y Ventas, en español y con la empresa GenteFit. |
| **PostgreSQL** | 16 (Docker) | Base de datos de Odoo. Sus datos van en un volumen y no se pierden al apagar. |
| **Scripts de intercambio** | Python 3.10 o superior | Menú `intercambio.py` y scripts `app_a_odoo.py` y `odoo_a_app.py`, en un entorno virtual propio (`.venv`). |
| **Configuración** | `odoo/.env` | URL, base de datos, usuario y clave API de Odoo. La genera el instalador y no se sube a Git. |
| **Pantalla web** | GenteFit.Web (.NET 10) | *Intercambio con Odoo*, para administrador y encargado. Usa los mismos scripts y la misma configuración. |

## 2. Requisitos previos

| Requisito | Cómo comprobarlo |
|---|---|
| Docker Desktop instalado y abierto | En una terminal, `docker info` responde sin errores. |
| Python 3.10 o superior | `python3 --version` (macOS y Linux) o `py --version` (Windows). |
| La aplicación GenteFit instalada | Con su base de datos SQL Server, como explica [INSTALACION.md](INSTALACION.md). Es la que genera los XML. |
| Puerto 8069 libre, 4 GB de RAM y 4 GB de disco | Si el puerto está ocupado, el instalador deja elegir otro. |

## 3. Instalación paso a paso

1. Descarga o clona el repositorio.
2. Abre una terminal en la carpeta `odoo/`.
3. Ejecuta el instalador: `./instalar.sh` en macOS y Linux, o doble clic en `instalar.bat` en Windows.
4. Responde a las preguntas. Pulsa **Intro** para aceptar el valor entre corchetes y escribe la contraseña que tendrá el administrador de Odoo (8 caracteres como mínimo).
5. Espera al mensaje **Instalación terminada**. La primera vez tarda entre 5 y 10 minutos, porque descarga las imágenes de Docker.

![Instalación completa](img/instalador.png)

*El instalador avanza en siete pasos y al final dice cómo abrir el intercambio.*

Estos son los siete pasos que hace solo:

| Paso | Qué hace |
|---|---|
| **1. Requisitos** | Comprueba la versión de Python y que Docker está instalado y arrancado. Si falta algo, explica qué hacer. |
| **2. Parámetros** | Pregunta el nombre de la base de datos, el usuario administrador y el puerto, con valores por defecto. |
| **3. Python** | Crea el entorno virtual `.venv` e instala las dependencias de `requirements.txt` (`defusedxml`). |
| **4. PostgreSQL** | Levanta el contenedor de la base de datos y espera a que acepte conexiones. |
| **5. Odoo** | Crea la base de datos en español, sin datos de demostración, con Contactos y Ventas. |
| **6. Configuración** | Pone la contraseña del administrador, llama GenteFit a la empresa (España) y genera una clave API válida durante un año. |
| **7. Arranque** | Arranca Odoo, guarda la configuración en `odoo/.env` y prueba la conexión antes de terminar. |

> ✅ **Se puede repetir sin miedo.** Si la base de datos ya existe, el instalador no la toca: solo renueva la clave API y vuelve a comprobar la conexión. Es la forma más rápida de arreglar una clave caducada.

## 4. Comprobación

Al terminar, abre <http://localhost:8069> y entra con el usuario `admin` y la contraseña que elegiste. Verás Odoo en español con Contactos y Ventas. Después, desde `odoo/`, abre el menú con `./intercambio.sh` (o `intercambio.bat`) y elige **5. Probar la conexión con Odoo**. El [manual de usuario](MANUAL_USUARIO.md) explica el resto.

Para comprobar el código sin necesidad de Odoo, se pueden pasar las 15 pruebas unitarias (desde `odoo/`):

```bash
../.venv/bin/python -m unittest discover -s tests -v
```

![Pruebas unitarias](img/pruebas_python.png)

**Desde la web.** Arranca la web desde la raíz del proyecto con `dotnet run --project src/GenteFit.Web`, entra como administrador o encargado y abre **Intercambio con Odoo**. Arriba tiene que salir «Conectado» con la versión de Odoo. La web usa la misma configuración (`odoo/.env`) y el Python del entorno `.venv` que deja el instalador, así que no hay que configurar nada más.

![Pantalla web conectada](intercambio-odoo/img/web/02_intercambio_inicio.png)

## 5. Uso diario, parada y desinstalación

| Acción | Orden (desde la carpeta `odoo/`) |
|---|---|
| Parar Odoo sin perder datos | `docker compose stop` |
| Volver a arrancarlo | `docker compose start` |
| Ver qué está pasando | `docker compose logs -f odoo` |
| Desinstalar y **borrar todos los datos** de Odoo | `docker compose down -v` y borrar `.venv` y `odoo/.env` ⚠️ no se puede deshacer |

## 6. Problemas frecuentes

| Mensaje | Solución |
|---|---|
| *no se encuentra Docker* / *Docker no está arrancado* | Instala Docker Desktop, ábrelo y espera a que diga que está en marcha. Vuelve a lanzar el instalador. |
| *hace falta Python 3.10 o superior* | Instala Python desde python.org (en Windows, marca «Add Python to PATH»). |
| *port is already allocated* | El puerto 8069 lo usa otro programa. Vuelve a lanzar el instalador y elige otro, por ejemplo 8070. |
| *Odoo no responde* | Mira el motivo con `docker compose logs odoo`. Suele ser falta de memoria en Docker Desktop: dale al menos 4 GB. |
| *Usuario o clave API incorrectos* | La clave ha caducado o se ha borrado en Odoo. Vuelve a ejecutar el instalador: genera una nueva. |
| *No se encuentra Python* (en la web) | La web no encuentra el entorno `.venv`. Ejecuta el instalador, que lo crea, y recarga la página. |
| *falta la librería defusedxml* | El entorno de Python está incompleto. Vuelve a ejecutar el instalador. |

¿Instalación manual, paso a paso y con capturas de Odoo? Está en la [guía técnica del intercambio](intercambio-odoo/MANUAL_intercambio_odoo.md).
