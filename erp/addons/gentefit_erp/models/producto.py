# Campo calculado para saber qué hay que volver a pedir al proveedor.
from odoo import api, fields, models


class Producto(models.Model):
    _inherit = "product.product"

    stock_minimo = fields.Float("Stock mínimo", compute="_compute_reposicion")
    por_reponer = fields.Float("Cantidad a reponer", compute="_compute_reposicion")

    @api.depends_context("company")
    def _compute_reposicion(self):
        for p in self:
            regla = self.env["stock.warehouse.orderpoint"].search([("product_id", "=", p.id)], limit=1)
            p.stock_minimo = regla.product_min_qty
            # Se mira el stock previsto (lo que hay + lo que ya viene de camino - lo comprometido).
            falta = regla and p.virtual_available < regla.product_min_qty
            p.por_reponer = regla.product_max_qty - p.virtual_available if falta else 0.0
