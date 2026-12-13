from datetime import timedelta

from odoo import api, fields, models


class Sesion(models.Model):
    _name = "gentefit.sesion"
    _description = "Sesión de una actividad"
    _order = "inicio, id"

    actividad_id = fields.Many2one("gentefit.actividad", "Actividad", required=True, ondelete="restrict")
    sala_id = fields.Many2one("gentefit.sala", "Sala", required=True, ondelete="restrict")
    centro_id = fields.Many2one(related="sala_id.centro_id", store=True, string="Centro")
    monitor_id = fields.Many2one("hr.employee", "Monitor")
    inicio = fields.Datetime("Inicio", required=True)
    fin = fields.Datetime("Fin", compute="_compute_fin", store=True)
    aforo = fields.Integer(related="sala_id.aforo", string="Aforo")
    reserva_ids = fields.One2many("gentefit.reserva", "sesion_id", "Reservas")
    ocupadas = fields.Integer("Plazas ocupadas", compute="_compute_plazas", store=True)
    libres = fields.Integer("Plazas libres", compute="_compute_plazas", store=True)
    en_espera = fields.Integer("En lista de espera", compute="_compute_plazas", store=True)
    state = fields.Selection(
        [("programada", "Programada"), ("cancelada", "Cancelada")], "Estado", default="programada")

    # Regla de negocio: no puede haber dos sesiones en la misma sala a la misma hora.
    # Se pone en la base de datos para que se cumpla venga de donde venga el dato.
    _sql_constraints = [("sala_hora_unica", "unique(sala_id, inicio)",
                         "Esa sala ya tiene una sesión a esa hora.")]

    @api.depends("actividad_id", "inicio")
    def _compute_display_name(self):
        for s in self:
            cuando = fields.Datetime.context_timestamp(s, s.inicio).strftime("%d/%m %H:%M") if s.inicio else ""
            s.display_name = "%s · %s" % (s.actividad_id.name or "", cuando)

    @api.depends("inicio", "actividad_id.duracion")
    def _compute_fin(self):
        for s in self:
            s.fin = s.inicio and s.inicio + timedelta(minutes=s.actividad_id.duracion or 60)

    @api.depends("reserva_ids.state", "sala_id.aforo")
    def _compute_plazas(self):
        for s in self:
            s.ocupadas = len(s.reserva_ids.filtered(lambda r: r.state == "confirmada"))
            s.en_espera = len(s.reserva_ids.filtered(lambda r: r.state == "en_espera"))
            s.libres = max(s.aforo - s.ocupadas, 0)

    def estado_para_nueva_reserva(self):
        """La decisión de confirmar o poner en espera vive aquí, en la sesión, no en la pantalla."""
        self.ensure_one()
        confirmadas = self.env["gentefit.reserva"].search_count(
            [("sesion_id", "=", self.id), ("state", "=", "confirmada")])
        return "confirmada" if confirmadas < self.aforo else "en_espera"

    def promocionar_espera(self):
        """Si queda un hueco, sube el primero de la lista de espera (el que reservó antes)."""
        for s in self:
            while s.estado_para_nueva_reserva() == "confirmada":
                siguiente = self.env["gentefit.reserva"].search(
                    [("sesion_id", "=", s.id), ("state", "=", "en_espera")], order="fecha, id", limit=1)
                if not siguiente:
                    break
                siguiente.state = "confirmada"

    def action_cancelar(self):
        for s in self:
            s.reserva_ids.write({"state": "cancelada"})
            s.state = "cancelada"
