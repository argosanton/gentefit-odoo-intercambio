"""Conexión con Odoo por XML-RPC. La usan app_a_odoo.py, odoo_a_app.py, el menú y la web.

XML-RPC viene con Python (xmlrpc.client), no hay que instalar nada. Odoo tiene dos "puertas":
  - /xmlrpc/2/common  -> para entrar: version() y authenticate(), que devuelve el id del usuario.
  - /xmlrpc/2/object  -> para trabajar: execute_kw() llama a cualquier método del ORM de Odoo
                          (search, create, write, search_read...) sobre el modelo que digamos.

Nada de contraseñas en el código: la URL, la base de datos, el usuario y la clave API salen de
variables de entorno o, si no están, del fichero odoo/.env que crea el instalador.
"""
import os
import socket
import sys
import xmlrpc.client
from pathlib import Path

FICHERO_ENV = Path(__file__).resolve().parent / ".env"
VARIABLES = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_KEY")


def leer_env(ruta=FICHERO_ENV):
    """Lee el .env (líneas CLAVE=valor) y lo devuelve como diccionario. Se salta comentarios y líneas vacías."""
    valores = {}
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def guardar_env(valores, ruta=FICHERO_ENV):
    """Guarda la configuración en odoo/.env con permisos 600, o sea, que solo la lee el usuario del ordenador."""
    lineas = ["# Configuración del intercambio con Odoo. NO se sube a Git (.gitignore)."]
    lineas += [f"{k}={valores.get(k, '')}" for k in VARIABLES]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    try:
        os.chmod(ruta, 0o600)
    except OSError:
        pass  # en Windows no hay permisos de este tipo


def cargar_configuracion():
    """Manda lo que haya en las variables de entorno; lo que falte se coge del .env."""
    fichero = leer_env()
    for clave in VARIABLES:
        if not os.environ.get(clave) and fichero.get(clave):
            os.environ[clave] = fichero[clave]


class ErrorOdoo(Exception):
    """Nuestro error para "no puedo hablar con Odoo". Así el menú y la web enseñan un mensaje
    entendible en vez de una traza de Python enorme."""


class Odoo:
    # Al crear el objeto ya se conecta y se autentica: si algo va mal, salta ErrorOdoo con el motivo
    # (Odoo apagado, base de datos que no existe o clave incorrecta), que son los tres fallos típicos.
    def __init__(self):
        cargar_configuracion()
        faltan = [v for v in ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_KEY") if not os.environ.get(v)]
        if faltan:
            raise ErrorOdoo(f"Faltan variables de entorno: {', '.join(faltan)}. Ejecuta el instalador (python instalar.py) o la opción 4 del menú (python intercambio.py).")

        self.url = os.environ["ODOO_URL"].rstrip("/")
        self.db = os.environ["ODOO_DB"]
        self.usuario = os.environ["ODOO_USER"]
        self.clave = os.environ["ODOO_KEY"]  # clave API 

        common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common", allow_none=True)
        try:
            self.version = common.version()["server_version"]
            self.uid = common.authenticate(self.db, self.usuario, self.clave, {})
        except (ConnectionError, socket.error) as ex:
            raise ErrorOdoo(f"No se puede conectar con Odoo en {self.url}: {ex}. ¿Está arrancado? (docker compose up -d)")
        except xmlrpc.client.Fault as ex:
            # Pasa, por ejemplo, si la base de datos no existe
            raise ErrorOdoo(f"Odoo ha rechazado la conexión: {ex.faultString.strip().splitlines()[-1]}")
        if not self.uid:
            raise ErrorOdoo("Usuario o clave API incorrectos (authenticate ha devuelto False).")

        self._object = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object", allow_none=True)

    def ejecutar(self, modelo, metodo, *args, **kwargs):
        """Atajo para execute_kw, que pide la bd, el uid y la clave en cada llamada.
        Ejemplo: ejecutar('res.partner', 'search', [('ref', '=', dni)], limit=1)"""
        return self._object.execute_kw(self.db, self.uid, self.clave, modelo, metodo, list(args), kwargs)


def conectar_o_salir():
    """Para los scripts sueltos: si no conecta, explica por qué y sale con código 1
    (así una tarea programada sabe que algo ha ido mal)."""
    try:
        odoo = Odoo()
    except ErrorOdoo as ex:
        print(f"ERROR: {ex}", file=sys.stderr)
        sys.exit(1)
    print(f"Conectado a Odoo {odoo.version} · base de datos '{odoo.db}' · uid {odoo.uid}")
    return odoo
