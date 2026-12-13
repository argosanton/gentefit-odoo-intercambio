"""Carga los datos de ejemplo de GenteFit en Odoo.

Se ejecuta dentro de `odoo shell`, donde `env` ya viene creado. Es idempotente
(se puede lanzar varias veces sin duplicar): a cada registro se le pone un
identificador propio y, si ya existe, se reutiliza.
Todos los nombres, DNI y correos son inventados.
"""
import os
from datetime import date, datetime, timedelta
from odoo import Command

CLAVE = os.environ["GENTEFIT_P5_PASSWORD"]  # la contraseña nunca va escrita en el código
empresa = env.company


def uno(xid, modelo, valores):
    """Devuelve el registro 'xid'; si no existe, lo crea."""
    rec = env.ref("__gf__." + xid, raise_if_not_found=False)
    if not rec:
        rec = env[modelo].create(valores)
        env["ir.model.data"].create({"module": "__gf__", "name": xid, "model": modelo, "res_id": rec.id, "noupdate": True})
    return rec


def dni(n):
    return "%08d%s" % (n, "TRWAGMYFPDXBNJZSQVHLCKE"[n % 23])


def cif(letra, n):
    """CIF con dígito de control correcto (F = cooperativa, B = sociedad limitada, A = anónima)."""
    d = "%07d" % n
    pares = sum(int(x) for x in d[1::2])
    impares = sum(sum(divmod(int(x) * 2, 10)) for x in d[0::2])
    control = (10 - (pares + impares) % 10) % 10
    return "%s%s%d" % (letra, d, control)


def cuenta(codigo):
    return env["account.account"].search([("code", "=", codigo)], limit=1)


def diario(tipo):
    return env["account.journal"].search([("type", "=", tipo)], limit=1)


# ---------- 1. Empresa y configuración ----------
empresa.write({"vat": "ES" + cif("F", 4612345), "street": "Carrer de la Mar, 25", "city": "València",
               "zip": "46003", "email": "info@gentefit.example", "phone": "960 000 000"})
env["res.config.settings"].create({"group_multi_currency": False, "group_uom": True}).execute()
# Logo y diseño de documentos: sin esto, la primera vez que se imprime algo Odoo abre el asistente de diseño
import base64
from odoo.tools import file_open
with file_open("gentefit_erp/static/img/logo_gentefit.png", "rb") as f:
    empresa.logo = base64.b64encode(f.read())
empresa.external_report_layout_id = env.ref("web.external_layout_standard")
# wkhtmltopdf corre dentro del contenedor: tiene que pedir el CSS a Odoo por su puerto interno, no por el 8070
env["ir.config_parameter"].sudo().set_param("report.url", "http://localhost:8069")

# ---------- 2. Centros, salas y actividades ----------
centros = [uno("centro_%d" % i, "gentefit.centro", {"codigo": c, "name": n, "direccion": d}) for i, (c, n, d) in enumerate(
    [("VLC", "GenteFit Centro", "Carrer de la Mar, 25"), ("RUZ", "GenteFit Russafa", "Carrer de Cadis, 8")], 1)]
salas = [uno("sala_%d" % i, "gentefit.sala", {"name": n, "centro_id": centros[c].id, "aforo": 16}) for i, (n, c) in enumerate(
    [("Sala Turia", 0), ("Sala Albufera", 0), ("Sala Russafa", 1)], 1)]
acts = [uno("act_%d" % i, "gentefit.actividad", {"codigo": "GF-ACT-%04d" % i, "name": n, "duracion": d, "intensidad": x})
        for i, (n, d, x) in enumerate([("Yoga", 60, "baja"), ("Pilates", 55, "media"), ("Spinning", 45, "alta"),
                                       ("BodyPump", 50, "alta"), ("Zumba", 50, "media"), ("Cross Training", 45, "alta")], 1)]

# ---------- 3. Departamentos, empleados y usuarios ----------
deps = {n: uno("dep_%s" % k, "hr.department", {"name": n}) for k, n in
        [("dir", "Dirección"), ("adm", "Administración"), ("rec", "Recepción"), ("mon", "Actividades dirigidas"), ("alm", "Almacén y compras")]}
ref = lambda x: env.ref("gentefit_erp." + x)
EQUIPO = [  # clave, nombre, puesto, departamento, grupos
    ("direccion", "Marta Soler", "Gerente", "Dirección", [ref("grupo_direccion"), env.ref("base.group_system")]),
    ("contable", "Andrea Ferrer", "Responsable de administración", "Administración", [ref("grupo_direccion")]),
    ("encargado", "Pau Gimeno", "Encargado de centro", "Almacén y compras", [ref("grupo_encargado")]),
    ("recepcion", "Laura Vidal", "Recepcionista", "Recepción", [ref("grupo_recepcion")]),
    ("monitor1", "Hugo Martí", "Monitor de fitness", "Actividades dirigidas", [ref("grupo_monitor")]),
    ("monitor2", "Nerea Campos", "Monitora de yoga y pilates", "Actividades dirigidas", [ref("grupo_monitor")]),
]
usuarios, empleados = {}, {}
for clave, nombre, puesto, dep, grupos in EQUIPO:
    u = uno("user_" + clave, "res.users", {
        "name": nombre, "login": clave + "@gentefit.example", "email": clave + "@gentefit.example",
        "password": CLAVE, "lang": "es_ES", "tz": "Europe/Madrid",
        "groups_id": [Command.link(g.id) for g in grupos + [env.ref("base.group_user")]]})
    usuarios[clave] = u
    empleados[clave] = uno("emp_" + clave, "hr.employee", {"name": nombre, "job_title": puesto, "department_id": deps[dep].id, "user_id": u.id})
for c in centros:
    c.encargado_id = usuarios["encargado"]
env.ref("base.user_admin").write({"password": CLAVE, "lang": "es_ES", "tz": "Europe/Madrid"})

# ---------- 4. Clientes y proveedores, con sus categorías ----------
cat = lambda x: env.ref("gentefit_erp." + x)
NOMBRES = ["Ana Peris", "Bruno Sanchis", "Carla Ruiz", "David Llopis", "Elena Mora", "Ferran Boix", "Gemma Ribes",
           "Iván Torres", "Julia Navarro", "Kevin Pardo", "Lucía O'Donnell", "Marc Esteve", "Noa Benet", "Óscar Plá",
           "Paula Climent", "Quim Roig", "Rosa Aznar", "Sergi Vañó", "Teresa Mir", "Víctor Sáez"]
socios = []
for i, n in enumerate(NOMBRES, 1):
    socios.append(uno("socio_%02d" % i, "res.partner", {
        "name": n, "es_socio": True, "ref": dni(20000000 + i * 137), "city": "València", "country_id": env.ref("base.es").id,
        "email": "socio%02d@correo.example" % i, "centro_id": centros[i % 2].id, "fecha_alta": date(2025, 1, 1) + timedelta(days=i * 17),
        "category_id": [Command.link(cat("cat_cli_%d" % (3 if i > 17 else 1)).id)], "customer_rank": 1}))
empresas = [uno("cli_%d" % i, "res.partner", {"name": n, "is_company": True, "vat": "ES" + cif("B", num), "city": "València",
            "country_id": env.ref("base.es").id, "email": "admin@%s.example" % d, "customer_rank": 1,
            "category_id": [Command.link(cat("cat_cli_2").id)]})
            for i, (n, d, num) in enumerate([("Clínica Fisio Levante S.L.", "fisiolevante", 9800101), ("Colegio La Senda S.L.", "lasenda", 9800202)], 1)]
provs = [uno("prov_%d" % i, "res.partner", {"name": n, "is_company": True, "vat": "ES" + cif("B", num), "city": city,
         "country_id": env.ref("base.es").id, "email": "pedidos%d@proveedor.example" % i, "supplier_rank": 1,
         "category_id": [Command.link(cat("cat_pro_%d" % k).id)]})
         for i, (n, num, city, k) in enumerate([("NutriSport Distribución S.L.", 9811111, "Paterna", 1),
                                               ("FitEquip Levante S.L.", 9822222, "Torrent", 2),
                                               ("Limpiezas Turia S.L.", 9833333, "València", 3)], 1)]

# ---------- 5. Productos (uno sin existencias en cada familia) ----------
iva = lambda uso, t: env["account.tax"].search([("type_tax_use", "=", uso), ("amount", "=", t), ("company_id", "=", empresa.id),
                                                ("description", "ilike", "")], order="sequence, id", limit=1)
iva_v = env.ref("account.%d_account_tax_template_s_iva21b" % empresa.id, raise_if_not_found=False) or iva("sale", 21)
iva_vs = env.ref("account.%d_account_tax_template_s_iva21s" % empresa.id, raise_if_not_found=False) or iva_v
iva_c = env.ref("account.%d_account_tax_template_p_iva21_bc" % empresa.id, raise_if_not_found=False) or iva("purchase", 21)
PRODUCTOS = [  # código, nombre, categoría, venta, coste, stock, mínimo, máximo, proveedor
    ("SUP-001", "Barrita proteica chocolate", "pc_sup_1", 2.20, 1.05, 120, 40, 150, 0),
    ("SUP-002", "Proteína whey 1 kg", "pc_sup_1", 29.90, 17.50, 6, 10, 30, 0),
    ("SUP-003", "Bebida isotónica 500 ml", "pc_sup_2", 1.80, 0.70, 200, 60, 250, 0),
    ("SUP-004", "Bebida energética 250 ml", "pc_sup_2", 2.00, 0.85, 0, 48, 120, 0),
    ("ACC-001", "Toalla GenteFit", "pc_acc_1", 9.50, 4.00, 35, 10, 50, 1),
    ("ACC-002", "Camiseta técnica GenteFit", "pc_acc_1", 16.00, 7.20, 0, 12, 40, 1),
    ("ACC-003", "Banda elástica", "pc_acc_2", 8.00, 3.10, 40, 15, 60, 1),
    ("ACC-004", "Guantes de entrenamiento", "pc_acc_2", 14.00, 6.00, 3, 8, 25, 1),
    ("EQU-001", "Esterilla de yoga", "pc_equ_1", 22.00, 11.00, 24, 16, 40, 1),
    ("EQU-002", "Mancuernas 5 kg (par)", "pc_equ_1", 34.00, 19.00, 0, 6, 16, 1),
]
almacen = env["stock.warehouse"].search([], limit=1)
productos = {}
for code, nombre, c, pv, coste, stock, mini, maxi, pr in PRODUCTOS:
    p = uno("prod_" + code, "product.product", {
        "name": nombre, "default_code": code, "categ_id": cat(c).id, "type": "consu", "is_storable": True,
        "list_price": pv, "standard_price": coste, "taxes_id": [Command.set(iva_v.ids)], "supplier_taxes_id": [Command.set(iva_c.ids)]})
    productos[code] = p
    if not env["product.supplierinfo"].search([("product_tmpl_id", "=", p.product_tmpl_id.id)]):
        env["product.supplierinfo"].create({"partner_id": provs[pr].id, "product_tmpl_id": p.product_tmpl_id.id, "price": coste, "delay": 3})
    if not env.ref("__gf__.stock_" + code, raise_if_not_found=False):
        if stock:  # inventario inicial
            q = env["stock.quant"].with_context(inventory_mode=True).create(
                {"product_id": p.id, "location_id": almacen.lot_stock_id.id, "inventory_quantity": stock})
            q.action_apply_inventory()
        uno("stock_" + code, "stock.warehouse.orderpoint", {
            "product_id": p.id, "location_id": almacen.lot_stock_id.id, "warehouse_id": almacen.id,
            "product_min_qty": mini, "product_max_qty": maxi, "trigger": "manual"})
servicios = {}
for code, nombre, c, pv in [("CUO-MES", "Cuota mensual socio", "pc_ser_1", 39.90), ("CLA-SUE", "Clase suelta", "pc_ser_2", 9.00)]:
    servicios[code] = uno("prod_" + code, "product.product", {
        "name": nombre, "default_code": code, "categ_id": cat(c).id, "type": "service",
        "list_price": pv, "taxes_id": [Command.set(iva_vs.ids)], "invoice_policy": "order"})

# ---------- 6. Sesiones y reservas (una llena, con lista de espera) ----------
base = datetime(2026, 12, 14, 8, 0)  # lunes; Odoo guarda en UTC (08:00 UTC = 09:00 en Valencia)
HORARIO = [(0, 0, 0, "monitor2"), (0, 10, 2, "monitor1"), (1, 9, 1, "monitor2"), (2, 0, 3, "monitor1"),
           (2, 10, 4, "monitor2"), (3, 9, 5, "monitor1"), (4, 0, 0, "monitor2"), (4, 10, 2, "monitor1")]
sesiones = [uno("ses_%d" % i, "gentefit.sesion", {"actividad_id": acts[a].id, "sala_id": salas[i % 3].id,
            "inicio": base + timedelta(days=d, hours=h), "monitor_id": empleados[m].id}) for i, (d, h, a, m) in enumerate(HORARIO, 1)]
for i, s in enumerate(socios[:18], 1):  # 18 reservas en 16 plazas: 2 quedan en espera
    uno("res_1_%02d" % i, "gentefit.reserva", {"sesion_id": sesiones[0].id, "socio_id": s.id})
for i, s in enumerate(socios[:7], 1):
    uno("res_2_%02d" % i, "gentefit.reserva", {"sesion_id": sesiones[1].id, "socio_id": s.id})
env.cr.commit()
print("DATOS MAESTROS OK: socios=%d productos=%d sesion1=%d confirmadas, %d en espera" % (
    len(socios), len(productos), sesiones[0].ocupadas, sesiones[0].en_espera))
