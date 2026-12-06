"""App GenteFit -> Odoo.

Coge los XML que exporta la aplicación .NET (consola opciones 5 y 8, o la web) y los pasa a Odoo:
  - <clientes>     -> contactos (res.partner), app Contactos
  - <actividades>  -> productos de tipo servicio (product.template), app Ventas

Uso:
    python app_a_odoo.py                      # el último clientes_*.xml y el último actividades_*.xml de xml/salida
    python app_a_odoo.py fichero.xml [...]     # uno o varios ficheros concretos
    python app_a_odoo.py --lote CLI-20261202-185058   # el fichero de un lote concreto
    python intercambio.py                      # lo mismo, desde un menú

Mapeo de clientes (app -> res.partner):
    @dni                -> ref    (Referencia; es la clave para saber si ya existe)
    apellidos + nombre  -> name   ("Apellidos, Nombre", para poder separarlos a la vuelta)
    email / telefono    -> email / phone
    activo              -> active (false = contacto archivado)

Mapeo de actividades (app -> product.template):
    @codigo             -> default_code (Referencia interna; clave del intercambio)
    nombre              -> name
    tipo, intensidad, duracionMinutos, descripcion -> description_sale (texto de venta)
    activa              -> active
    (siempre type=service, se puede vender y no se compra)
"""
import sys
import xmlrpc.client
from pathlib import Path

# defusedxml en vez de xml.etree: se usa igual, pero rechaza DTD y entidades, que es por donde
# entran los ataques XXE (leer ficheros del servidor) y el "billion laughs" (reventar la memoria)
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from conexion_odoo import conectar_o_salir

RAIZ_REPO = Path(__file__).resolve().parent.parent
CARPETA_SALIDA = RAIZ_REPO / "xml" / "salida"


def texto(elemento, etiqueta):
    """Texto de una etiqueta hija ya limpio. Si no está o está vacía, None (y así es fácil ver qué falta)."""
    hijo = elemento.find(etiqueta)
    if hijo is None or hijo.text is None or not hijo.text.strip():
        return None
    return hijo.text.strip()


# <activo>false</activo> -> False. Si la etiqueta no viene, damos el registro por activo.
def es_verdadero(valor, por_defecto=True):
    return por_defecto if valor is None else valor.lower() != "false"


def ultimo(patron):
    """El último fichero que cumple el patrón. Como el nombre lleva fecha y hora, ordenar por nombre ya vale."""
    ficheros = sorted(CARPETA_SALIDA.glob(patron))
    return ficheros[-1] if ficheros else None


def listar_lotes(carpeta=CARPETA_SALIDA):
    """Lista de ficheros de xml/salida, del más nuevo al más viejo, con lo que pone en su raíz
    (lote, fecha y total). Solo lee la cabecera, no carga nada en Odoo.
    Si un fichero está roto no peta: lo marca con su error y sigue con los demás.
    """
    lotes = []
    for ruta in sorted(carpeta.glob("*.xml"), reverse=True):
        dato = {"ruta": ruta, "tipo": "?", "lote": "-", "exportado": "-", "total": "-", "error": None}
        try:
            raiz = leer_xml(ruta)
            dato.update(tipo=raiz.tag, lote=raiz.get("lote", "-"),
                        exportado=raiz.get("exportado", "-").replace("T", " "),
                        total=raiz.get("total", str(len(raiz))))
        except ValueError as ex:
            dato["error"] = str(ex)
        lotes.append(dato)
    return lotes


def fichero_de_lote(codigo, carpeta=CARPETA_SALIDA):
    """Busca el fichero de un lote por su código (CLI-20261202-185058...). None si no está."""
    codigo = codigo.strip().upper()
    for dato in listar_lotes(carpeta):
        if dato["lote"].upper() == codigo:
            return dato["ruta"]
    return None


def leer_xml(ruta):
    """Abre el XML de forma segura y devuelve la raíz. Los tres problemas posibles (no existe,
    mal formado o con construcciones peligrosas) se convierten en ValueError con una frase clara."""
    try:
        return ElementTree.parse(ruta).getroot()
    except FileNotFoundError:
        raise ValueError(f"no existe el fichero {ruta}")
    except ElementTree.ParseError as ex:
        raise ValueError(f"el XML está mal formado ({ex}); no se importa nada")
    except DefusedXmlException as ex:
        raise ValueError(f"el XML contiene construcciones peligrosas (DTD/entidades) y se rechaza: {ex}")


# ---------- Conversión de cada registro a los valores de Odoo ----------

# Cliente del XML -> valores de res.partner. Devuelve también la clave (el DNI) para el upsert.
# El nombre va como "Apellidos, Nombre": la coma nos deja separarlo bien a la vuelta.
def cliente_a_partner(cli):
    dni = (cli.get("dni") or "").strip().upper()
    nombre, apellidos, email = texto(cli, "nombre"), texto(cli, "apellidos"), texto(cli, "email")
    faltan = [c for c, v in (("dni", dni), ("nombre", nombre), ("apellidos", apellidos), ("email", email)) if not v]
    if faltan:
        raise ValueError(f"faltan campos obligatorios: {', '.join(faltan)}")
    return dni, {
        "ref": dni,
        "name": f"{apellidos}, {nombre}",
        "email": email,
        "phone": texto(cli, "telefono") or False,  # ojo: en Odoo False vacía el campo, None daría error
        "is_company": False,
        "active": es_verdadero(texto(cli, "activo")),
    }


# Actividad del XML -> producto de tipo servicio. El precio no se envía a propósito:
# lo pone la cooperativa en Odoo y no queremos pisarlo en cada carga.
def actividad_a_producto(act):
    codigo = (act.get("codigo") or "").strip().upper()
    nombre = texto(act, "nombre")
    faltan = [c for c, v in (("codigo", codigo), ("nombre", nombre)) if not v]
    if faltan:
        raise ValueError(f"faltan campos obligatorios: {', '.join(faltan)}")
    detalles = [f"{e}: {texto(act, e)}" for e in ("tipo", "intensidad", "duracionMinutos") if texto(act, e)]
    descripcion = " · ".join(detalles)
    if texto(act, "descripcion"):
        descripcion += f"\n{texto(act, 'descripcion')}"
    return codigo, {
        "default_code": codigo,
        "name": nombre,
        "type": "service",
        "sale_ok": True,
        "purchase_ok": False,
        "description_sale": descripcion or False,
        "active": es_verdadero(texto(act, "activa")),
    }


# Según la raíz del XML sabemos qué toca: (etiqueta, modelo de Odoo, campo clave, conversor, plural).
# Añadir otro tipo (por ejemplo, las reservas) sería añadir una línea aquí y su conversor.
TIPOS = {
    "clientes": ("cliente", "res.partner", "ref", cliente_a_partner, "clientes"),
    "actividades": ("actividad", "product.template", "default_code", actividad_a_producto, "actividades"),
}


def importar_detalle(odoo, ruta):
    """El corazón de la carga. Para cada registro: calcula su clave, pregunta a Odoo si ya existe
    y entonces actualiza (write) o crea (create). Es lo que llamamos upsert, y es lo que permite
    cargar el mismo lote dos veces sin duplicar nada.

    No imprime nada, devuelve un diccionario con el resultado. Así lo aprovechan igual el menú de
    consola, la línea de órdenes y la web.
    """
    resultado = {"fichero": Path(ruta).name, "tipo": None, "lote": None, "leidos": 0,
                 "creados": 0, "actualizados": 0, "descartados": [], "error": None}
    try:
        raiz = leer_xml(ruta)
    except ValueError as ex:
        resultado["error"] = str(ex)
        return resultado
    if raiz.tag not in TIPOS:
        resultado["error"] = f"la raíz es <{raiz.tag}> y debería ser <clientes> o <actividades>."
        return resultado

    etiqueta, modelo, campo_clave, convertir, plural = TIPOS[raiz.tag]
    resultado["tipo"] = raiz.tag
    if not odoo.ejecutar("ir.model", "search_count", [("model", "=", modelo)]):
        resultado["error"] = (f"Odoo no tiene el modelo {modelo}. Instala la app "
                              f"{'Contactos' if modelo == 'res.partner' else 'Ventas'}.")
        return resultado

    registros = raiz.findall(etiqueta)
    resultado["lote"] = raiz.get("lote")
    resultado["leidos"] = len(registros)

    vistos = set()
    for posicion, registro in enumerate(registros, start=1):
        try:
            clave, valores = convertir(registro)
            if clave in vistos:
                raise ValueError(f"{campo_clave} {clave} está repetido en el fichero")
            vistos.add(clave)

            # active_test=False: que busque también los archivados. Si no, un cliente dado de baja
            # (archivado en Odoo) no aparecería y lo volveríamos a crear duplicado.
            ids = odoo.ejecutar(modelo, "search", [(campo_clave, "=", clave)],
                                limit=1, context={"active_test": False})
            if ids:
                odoo.ejecutar(modelo, "write", ids, valores)
                resultado["actualizados"] += 1
            else:
                odoo.ejecutar(modelo, "create", valores)
                resultado["creados"] += 1
        except ValueError as ex:
            resultado["descartados"].append(f"{etiqueta.capitalize()} {posicion}: {ex}")
        except xmlrpc.client.Fault as ex:
            # Si Odoo rechaza este registro, se apunta el motivo y seguimos con el resto del lote
            resultado["descartados"].append(f"{etiqueta.capitalize()} {posicion}: Odoo lo ha rechazado: "
                                            f"{ex.faultString.strip().splitlines()[-1]}")
    return resultado


def importar(odoo, ruta):
    """Versión para consola: carga el fichero y pinta el resultado. Devuelve los descartados
    (o 1 si el fichero ni se pudo leer), que main() usa para el código de salida."""
    print(f"\n== {ruta}")
    r = importar_detalle(odoo, ruta)
    if r["error"]:
        print(f"ERROR: {r['error']}")
        return 1
    print(f"Leyendo {r['leidos']} {TIPOS[r['tipo']][4]}" + (f" del lote {r['lote']}" if r["lote"] else ""))
    print(f"Hecho: {r['creados']} creados, {r['actualizados']} actualizados, {len(r['descartados'])} descartados.")
    for d in r["descartados"]:
        print(f"  Descartado. {d}")
    return len(r["descartados"])


def main():
    # Tres formas de llamarlo: --lote CÓDIGO, una lista de ficheros, o nada (los últimos de cada tipo)
    if len(sys.argv) == 3 and sys.argv[1] == "--lote":
        ruta = fichero_de_lote(sys.argv[2])
        if not ruta:
            sys.exit(f"ERROR: no hay ningún fichero del lote {sys.argv[2]} en {CARPETA_SALIDA}.")
        ficheros = [ruta]
    elif len(sys.argv) > 1:
        ficheros = [Path(a) for a in sys.argv[1:]]
    else:
        ficheros = [f for f in (ultimo("clientes_*.xml") or ultimo("clientes.xml"),
                                ultimo("actividades_*.xml")) if f]
        if not ficheros:
            sys.exit(f"ERROR: no hay ficheros en {CARPETA_SALIDA}. Exporta antes desde la app "
                     "(GenteFit.Demo, opciones 5 y 8).")

    odoo = conectar_o_salir()
    errores = sum(importar(odoo, f) for f in ficheros)
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
