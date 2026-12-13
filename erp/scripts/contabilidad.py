"""Apartado de fiscalidad (F a L): año fiscal, cierre y reapertura, cuenta nueva,
asientos, facturas, pago único y bloqueo manual de periodos. Se lanza una sola vez."""
from datetime import date
from odoo import Command

empresa = env.company
ref = env.ref
gf = lambda x: env.ref("__gf__." + x)
cuenta = lambda c: env["account.account"].search([("code", "=", c)], limit=1)
diario = lambda t: env["account.journal"].search([("type", "=", t)], limit=1)
varios = env["account.journal"].search([("type", "=", "general"), ("code", "ilike", "Vario")], limit=1) or diario("general")
if env["account.fiscal.year"].search_count([]):
    raise SystemExit("La contabilidad ya está cargada.")

# F. Años fiscales y los 12 periodos mensuales de 2026
for a in (2025, 2026):
    env["account.fiscal.year"].create({"name": "Ejercicio %s" % a, "date_from": date(a, 1, 1), "date_to": date(a, 12, 31), "company_id": empresa.id})
tipo = env["date.range.type"].create({"name": "Mes fiscal", "company_id": empresa.id, "allow_overlap": False})
MESES = "Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre".split()
for m, nombre in enumerate(MESES, 1):
    fin = date(2026, 12, 31) if m == 12 else date.fromordinal(date(2026, m + 1, 1).toordinal() - 1)
    env["date.range"].create({"name": "%s 2026" % nombre, "type_id": tipo.id, "date_start": date(2026, m, 1), "date_end": fin, "company_id": empresa.id})

# H. Cuenta nueva a partir de una existente (hereda tipo e impuestos de la 623000)
base = cuenta("623000")
nueva = base.copy({"code": "623001", "name": "Servicios de monitores externos"})


def asiento(fecha, texto, lineas):
    m = env["account.move"].create({"move_type": "entry", "journal_id": varios.id, "date": fecha, "ref": texto,
        "line_ids": [Command.create({"account_id": cuenta(c).id, "name": texto, "debit": d, "credit": h}) for c, d, h in lineas]})
    m.action_post()
    return m


# Movimientos de 2025 (para que el cierre tenga contenido)
asiento(date(2025, 1, 2), "Aportación de capital de las personas socias", [("572001", 30000, 0), ("100000", 0, 30000)])
asiento(date(2025, 6, 30), "Cuotas de socios 2025", [("572001", 48000, 0), ("705000", 0, 48000)])
asiento(date(2025, 12, 15), "Alquiler y suministros 2025", [("621000", 14400, 0), ("628000", 5600, 0), ("572001", 0, 20000)])

# I. Dos asientos de 2026 con varios apuntes
asiento(date(2026, 11, 30), "Nómina de noviembre", [("640000", 6200, 0), ("642000", 1900, 0),
    ("476000", 0, 2295), ("475100", 0, 868), ("465000", 0, 4937)])
asiento(date(2026, 11, 30), "Monitores externos y limpieza", [("623001", 750, 0), ("629000", 320, 0), ("572001", 0, 1070)])


# ---------- Cierre del ejercicio 2025 (G) ----------
def configuracion(codigo, nombre, tipo_mov, fecha, mapeos=(), inversa=False, secuencia=1):
    return Command.create({"name": nombre, "code": codigo, "move_type": tipo_mov, "sequence": secuencia, "journal_id": varios.id,
        "date": fecha, "inverse": inversa, "closing_type_default": "balance",
        "mapping_ids": [Command.create({"name": nombre, "src_accounts": o, "dest_account_id": cuenta(d).id if d else False}) for o, d in mapeos]})


def cierre(anio, con_apertura):
    fin = date(anio, 12, 31)
    lineas = [configuracion("PYG", "Regularización de ingresos y gastos %s" % anio, "loss_profit", fin,
                            [("6%", "129000"), ("7%", "129000")], secuencia=1),
              configuracion("CIE", "Asiento de cierre %s" % anio, "closing", fin, [("%d%%" % g, False) for g in (1, 2, 3, 4, 5)], secuencia=2)]
    if con_apertura:
        lineas.append(configuracion("APE", "Asiento de apertura %s" % (anio + 1), "opening", date(anio + 1, 1, 1), inversa="CIE", secuencia=3))
    return env["account.fiscalyear.closing"].create({"name": "Cierre %s" % anio, "year": anio, "company_id": empresa.id,
        "check_draft_moves": True, "date_start": date(anio, 1, 1), "date_end": fin, "date_opening": date(anio + 1, 1, 1),
        "move_config_ids": lineas})


def ejecutar(c):
    r = c.button_calculate()
    assert r is True, "El cierre no cuadra: %s" % r
    c.button_post()


c = cierre(2025, con_apertura=True)
ejecutar(c)
empresa.fiscalyear_lock_date = date(2025, 12, 31)
print("2025 cerrado:", c.state, c.move_ids.mapped("name"))
# Reapertura: se quita el bloqueo, se anula el cierre (borra sus asientos) y vuelve a borrador
empresa.fiscalyear_lock_date = False
c.button_cancel()
c.button_recover()
print("2025 reabierto:", c.state, len(c.move_ids), "asientos")
ejecutar(c)  # y se cierra otra vez para que 2026 empiece con su apertura
empresa.fiscalyear_lock_date = date(2025, 12, 31)


# ---------- Facturas de cliente (para los informes) ----------
def factura(tipo_doc, partner, fecha, lineas, referencia=False):
    v = {"move_type": tipo_doc, "partner_id": partner.id, "invoice_date": fecha, "date": fecha, "ref": referencia,
         "invoice_line_ids": [Command.create({"product_id": p.id, "quantity": q, "price_unit": pu}) for p, q, pu in lineas]}
    m = env["account.move"].create(v)
    m.action_post()
    return m


cuota, suelta = gf("prod_CUO-MES"), gf("prod_CLA-SUE")
for i in range(1, 9):
    for mes in (10, 11):
        factura("out_invoice", gf("socio_%02d" % i), date(2026, mes, 3), [(cuota, 1, 39.90)])
for mes, n in ((10, 24), (11, 30)):
    factura("out_invoice", gf("cli_1"), date(2026, mes, 10), [(suelta, n, 9.00)], "Bonos de rehabilitación %02d/2026" % mes)

# J. Dos facturas de proveedor y un único pago que las concilia
banco = diario("bank")
pendiente = cuenta("572001").copy({"code": "572009", "name": "Pagos y cobros pendientes de banco", "account_type": "asset_current", "reconcile": True})
(banco.inbound_payment_method_line_ids | banco.outbound_payment_method_line_ids).write({"payment_account_id": pendiente.id})
f1 = factura("in_invoice", gf("prov_1"), date(2026, 10, 14), [(gf("prod_SUP-001"), 200, 1.05)], "NS-2026-114")
f2 = factura("in_invoice", gf("prov_1"), date(2026, 11, 18), [(gf("prod_SUP-003"), 300, 0.70)], "NS-2026-139")
pago = env["account.payment.register"].with_context(active_model="account.move", active_ids=(f1 | f2).ids).create(
    {"group_payment": True, "journal_id": banco.id, "payment_date": date(2026, 11, 25)})._create_payments()
print("Pago único:", pago.name, pago.amount, "->", (f1 | f2).mapped("payment_state"))

# L. Cierre manual de periodos: se bloquea hasta el 30 de noviembre
empresa.write({"fiscalyear_lock_date": date(2026, 11, 30), "tax_lock_date": date(2026, 9, 30)})
env.cr.commit()
print("CONTABILIDAD OK. Cuenta nueva:", nueva.code, nueva.name)
