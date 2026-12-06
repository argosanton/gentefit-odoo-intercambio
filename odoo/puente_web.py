"""Puente entre la web de GenteFit y el intercambio con Odoo.

La web no habla con Odoo por su cuenta. Lanza este script con una orden y lee lo que devuelve:
una sola línea JSON. Así no hay dos versiones de la lógica (una en C# y otra en Python):
el mapeo, el upsert y los errores siguen en app_a_odoo.py, odoo_a_app.py y conexion_odoo.py,
y los usan igual el menú de consola y la web.

Órdenes:
    python puente_web.py probar                       # prueba la conexión con Odoo
    python puente_web.py lotes                        # ficheros de xml/salida con los datos de su raíz
    python puente_web.py cargar CLI-20261206-101500   # carga en Odoo el fichero de ese lote
    python puente_web.py traer                        # Odoo -> xml/entrada/clientes_odoo.xml
    python puente_web.py parametros                   # configuración actual (la clave API, enmascarada)
    python puente_web.py guardar-parametros           # lee un JSON por la entrada estándar y lo guarda en .env

Respuesta: {"ok": true, ...datos...} o {"ok": false, "error": "motivo en lenguaje claro"}.
El código de salida es siempre 0 si se ha podido escribir el JSON: el éxito lo dice "ok".
"""
import json
import os
import sys
import xmlrpc.client

from app_a_odoo import fichero_de_lote, importar_detalle, listar_lotes
from conexion_odoo import VARIABLES, ErrorOdoo, Odoo, cargar_configuracion, guardar_env, leer_env
from odoo_a_app import FICHERO_POR_DEFECTO, traer_detalle


# Conecta y devuelve también un resumen (versión, bd, usuario) para enseñarlo en pantalla
def conexion():
    odoo = Odoo()
    return odoo, {"version": odoo.version, "db": odoo.db, "usuario": odoo.usuario, "url": odoo.url}


def probar(_args):
    _, datos = conexion()
    return datos


def lotes(_args):
    return {"lotes": [{"fichero": l["ruta"].name, "tipo": l["tipo"], "lote": l["lote"],
                       "exportado": l["exportado"], "total": l["total"], "error": l["error"]}
                      for l in listar_lotes()]}


# La web manda el código del lote, no una ruta: así no se puede pedir un fichero cualquiera
def cargar(args):
    if len(args) != 1:
        raise ValueError("Indica el código del lote, por ejemplo CLI-20261206-101500.")
    ruta = fichero_de_lote(args[0])
    if not ruta:
        raise ValueError(f"No hay ningún fichero del lote {args[0]} en xml/salida.")
    odoo, datos = conexion()
    resultado = importar_detalle(odoo, ruta)
    if resultado["error"]:
        raise ValueError(resultado["error"])
    return {"conexion": datos, **resultado}


def traer(_args):
    odoo, datos = conexion()
    return {"conexion": datos, **traer_detalle(odoo, FICHERO_POR_DEFECTO)}


# Ojo: la clave API no sale nunca de aquí, solo si está configurada o no
def parametros(_args):
    cargar_configuracion()
    valores = {k: os.environ.get(k, "") for k in VARIABLES}
    clave = valores.pop("ODOO_KEY")
    valores["clave_configurada"] = bool(clave)
    return valores


# La clave llega por la entrada estándar y no como argumento, que se vería en la lista de procesos
def guardar_parametros(_args):
    nuevos = json.loads(sys.stdin.read() or "{}")
    actuales = leer_env()
    valores = {k: (str(nuevos.get(k) or "").strip() or actuales.get(k, "")) for k in VARIABLES}
    guardar_env(valores)
    for clave, valor in valores.items():
        os.environ[clave] = valor
    _, datos = conexion()  # se prueba la conexión con los valores nuevos
    return {"guardado": True, "conexion": datos}


ORDENES = {"probar": probar, "lotes": lotes, "cargar": cargar, "traer": traer,
           "parametros": parametros, "guardar-parametros": guardar_parametros}


def main():
    # Forzamos UTF-8 para que los acentos lleguen bien a la web, también en Windows
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or sys.argv[1] not in ORDENES:
        respuesta = {"ok": False, "error": f"Orden no válida. Usa una de: {', '.join(ORDENES)}."}
    else:
        try:
            respuesta = {"ok": True, **ORDENES[sys.argv[1]](sys.argv[2:])}
        except ErrorOdoo as ex:
            respuesta = {"ok": False, "error": str(ex)}
        except ValueError as ex:
            respuesta = {"ok": False, "error": str(ex)}
        except xmlrpc.client.Fault as ex:
            respuesta = {"ok": False, "error": f"Odoo ha devuelto un error: {ex.faultString.strip().splitlines()[-1]}"}
        except (ConnectionError, OSError) as ex:
            respuesta = {"ok": False, "error": f"Se ha perdido la conexión con Odoo: {ex}"}
        except SystemExit as ex:  # guardar() de odoo_a_app sale así si no puede escribir
            respuesta = {"ok": False, "error": str(ex.code)}
    print(json.dumps(respuesta, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
