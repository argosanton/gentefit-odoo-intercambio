"""Apartado N: del pedido a la salida del almacén. Tres escenarios:
A) hay existencias, B) falta un producto (entrega parcial y compra), C) devolución."""
from odoo import Command, fields

gf = lambda x: env.ref("__gf__." + x)
if env["sale.order"].search_count([]):
    raise SystemExit("El pedido ya está creado.")


def pedido(cliente, lineas, nota):
    so = env["sale.order"].create({"partner_id": cliente.id, "client_order_ref": nota,
        "order_line": [Command.create({"product_id": gf("prod_" + c).id, "product_uom_qty": q}) for c, q in lineas]})
    so.action_confirm()
    return so


def servir(picking):
    """Prepara y valida un albarán con lo que haya disponible (lo que falte queda pendiente)."""
    picking.action_assign()
    for m in picking.move_ids:
        m.quantity = min(m.product_uom_qty, m.quantity)
        m.picked = True
    picking.with_context(skip_backorder=True, skip_sms=True).button_validate()


# A) Todo en stock
a = pedido(gf("socio_01"), [("SUP-001", 12), ("ACC-001", 1), ("EQU-001", 1)], "A · pedido con existencias")
servir(a.picking_ids)

# B) La camiseta está agotada: sale lo que hay y queda un albarán pendiente
b = pedido(gf("cli_2"), [("SUP-001", 40), ("SUP-003", 60), ("ACC-002", 20)], "B · pedido del colegio con rotura de stock")
servir(b.picking_ids)
pendiente = b.picking_ids.filtered(lambda p: p.state != "done")
# La regla de reabastecimiento propone la compra al proveedor de cada producto
regla = gf("stock_ACC-002")
regla.action_replenish()
compra = env["purchase.order"].search([("state", "in", ("draft", "sent"))], order="id desc", limit=1)
compra.button_confirm()
entrada = compra.picking_ids
for m in entrada.move_ids:
    m.quantity, m.picked = m.product_uom_qty, True
entrada.with_context(skip_backorder=True, skip_sms=True).button_validate()
servir(pendiente)
fact_compra = env["account.move"].browse(compra.action_create_invoice()["res_id"])
fact_compra.invoice_date = fields.Date.today()
fact_compra.action_post()

# C) El socio devuelve las barritas que le sobran
salida = a.picking_ids
dev = env["stock.return.picking"].with_context(active_id=salida.id, active_model="stock.picking").create({})
for linea in dev.product_return_moves:
    linea.quantity = 2 if linea.product_id == gf("prod_SUP-001") else 0
devolucion = env["stock.picking"].browse(dev.action_create_returns()["res_id"])
for m in devolucion.move_ids:
    m.quantity, m.picked = m.product_uom_qty, True
devolucion.with_context(skip_sms=True).button_validate()

# Facturación y cobro del pedido B
factura = b._create_invoices()
factura.action_post()
env["account.payment.register"].with_context(active_model="account.move", active_ids=factura.ids).create(
    {"journal_id": env["account.journal"].search([("type", "=", "bank")], limit=1).id})._create_payments()
env.cr.commit()
print("A:", a.name, a.picking_ids.mapped("state"))
print("B:", b.name, [(p.name, p.state) for p in b.picking_ids], "compra", compra.name, factura.name, factura.payment_state)
print("C:", devolucion.name, devolucion.state)
