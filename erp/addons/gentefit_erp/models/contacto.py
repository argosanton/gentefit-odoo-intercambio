# Los socios no son una tabla nueva: son contactos de Odoo (res.partner) con campos extra.
# Así sirven tal cual para facturar, vender y sacar informes.
from odoo import fields, models


class Contacto(models.Model):
    _inherit = "res.partner"

    es_socio = fields.Boolean("Es socio de GenteFit")
    centro_id = fields.Many2one("gentefit.centro", "Centro habitual")
    fecha_alta = fields.Date("Fecha de alta")
    fecha_baja = fields.Date("Fecha de baja")
    reserva_ids = fields.One2many("gentefit.reserva", "socio_id", "Reservas")
