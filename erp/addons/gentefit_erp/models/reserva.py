from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Reserva(models.Model):
    _name = "gentefit.reserva"
    _description = "Reserva de un socio"
    _order = "fecha, id"

    sesion_id = fields.Many2one("gentefit.sesion", "Sesión", required=True, ondelete="restrict")
    socio_id = fields.Many2one("res.partner", "Socio", required=True, domain=[("es_socio", "=", True)])
    fecha = fields.Datetime("Fecha de la reserva", default=fields.Datetime.now, readonly=True)
    state = fields.Selection(
        [("confirmada", "Confirmada"), ("en_espera", "En espera"), ("cancelada", "Cancelada")],
        "Estado", default="confirmada", readonly=True)

    def init(self):
        # Índice único "filtrado": un socio no puede tener dos reservas vivas en la misma sesión,
        # pero sí volver a reservar si canceló. Es la misma solución que usamos en SQL Server.
        self.env.cr.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS gentefit_reserva_viva_uniq
            ON gentefit_reserva (sesion_id, socio_id) WHERE state <> 'cancelada'""")

    @api.model_create_multi
    def create(self, vals_list):
        reservas = self.browse()
        # De una en una: así la reserva número 17 ya "ve" las 16 anteriores.
        for vals in vals_list:
            sesion = self.env["gentefit.sesion"].browse(vals["sesion_id"])
            if sesion.state == "cancelada":
                raise ValidationError("La sesión está cancelada: no admite reservas.")
            if self.search_count([("sesion_id", "=", sesion.id), ("socio_id", "=", vals["socio_id"]),
                                  ("state", "!=", "cancelada")]):
                raise ValidationError("Ese socio ya tiene una reserva en esta sesión.")
            vals["state"] = sesion.estado_para_nueva_reserva()
            reservas |= super().create([vals])
        return reservas

    def action_cancelar(self):
        for r in self.filtered(lambda r: r.state != "cancelada"):
            r.state = "cancelada"
            r.sesion_id.promocionar_espera()
