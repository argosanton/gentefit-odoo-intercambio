# Las "tablas" del negocio. En Odoo no se escribe SQL: cada clase es un modelo y el ORM
# (la capa que traduce objetos a tablas) crea la tabla gentefit_centro, gentefit_sala, etc.
from odoo import fields, models


class Centro(models.Model):
    _name = "gentefit.centro"
    _description = "Centro deportivo"

    name = fields.Char("Nombre", required=True)
    codigo = fields.Char("Código", required=True)
    direccion = fields.Char("Dirección")
    encargado_id = fields.Many2one("res.users", "Encargado")
    sala_ids = fields.One2many("gentefit.sala", "centro_id", "Salas")
    active = fields.Boolean("Activo", default=True)  # baja lógica: se archiva, no se borra

    _sql_constraints = [("codigo_unico", "unique(codigo)", "Ya existe un centro con ese código.")]


class Sala(models.Model):
    _name = "gentefit.sala"
    _description = "Sala"

    name = fields.Char("Nombre", required=True)
    centro_id = fields.Many2one("gentefit.centro", "Centro", required=True, ondelete="restrict")
    aforo = fields.Integer("Aforo", default=16)
    active = fields.Boolean("Activa", default=True)

    _sql_constraints = [("aforo_positivo", "CHECK(aforo > 0)", "El aforo tiene que ser mayor que cero.")]


class Actividad(models.Model):
    # Actividad no es lo mismo que sesión: "Yoga" es la actividad; "Yoga el lunes a las 19:00", la sesión.
    _name = "gentefit.actividad"
    _description = "Actividad dirigida"
    _order = "codigo"

    name = fields.Char("Nombre", required=True)
    codigo = fields.Char("Código", required=True)  # el mismo GF-ACT-000N del intercambio del P4
    duracion = fields.Integer("Duración (min)", default=60)
    intensidad = fields.Selection(
        [("baja", "Baja"), ("media", "Media"), ("alta", "Alta")], "Intensidad", default="media")
    descripcion = fields.Text("Descripción")
    active = fields.Boolean("Activa", default=True)

    _sql_constraints = [("codigo_unico", "unique(codigo)", "Ya existe una actividad con ese código.")]
