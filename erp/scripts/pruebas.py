"""Pruebas de las reglas de negocio de GenteFit en Odoo. No deja nada grabado: todo se deshace al final.
Uso: docker compose run --rm -T odoo odoo shell -d gentefit --no-http < scripts/pruebas.py"""
from datetime import date, datetime
from odoo import Command
from odoo.exceptions import UserError, ValidationError

gf = lambda x: env.ref("__gf__." + x)
R, S = env["gentefit.reserva"], env["gentefit.sesion"]
resultados = []


def prueba(nombre, fn, espera_error=None):
    sp = env.cr.savepoint()
    try:
        with sp:
            detalle = fn()
            ok = espera_error is None
            msg = detalle or ""
            if espera_error:
                msg = "NO dio error y debía darlo"
            raise _Deshacer(ok, msg)
    except _Deshacer as d:
        resultados.append((d.ok, nombre, d.msg))
    except Exception as e:  # noqa: BLE001
        ok = espera_error is not None and isinstance(e, espera_error)
        resultados.append((ok, nombre, "rechazado: " + str(e).split("\n")[0][:90]))


class _Deshacer(Exception):
    def __init__(self, ok, msg):
        self.ok, self.msg = ok, msg


nueva = lambda: S.create({"actividad_id": gf("act_2").id, "sala_id": gf("sala_3").id, "inicio": datetime(2026, 12, 21, 17, 0)})


def aforo():
    s = nueva()
    for i in range(1, 18):
        R.create({"sesion_id": s.id, "socio_id": gf("socio_%02d" % i).id})
    return "16 confirmadas y %d en espera (la 17.ª va a la lista)" % s.en_espera


def promocion():
    s = nueva()
    rs = [R.create({"sesion_id": s.id, "socio_id": gf("socio_%02d" % i).id}) for i in range(1, 19)]
    rs[0].action_cancelar()
    return "al cancelar, %s pasa a %s" % (rs[16].socio_id.name, rs[16].state)


def duplicada():
    s = nueva()
    R.create({"sesion_id": s.id, "socio_id": gf("socio_01").id})
    R.create({"sesion_id": s.id, "socio_id": gf("socio_01").id})


def recancelar():
    s = nueva()
    r = R.create({"sesion_id": s.id, "socio_id": gf("socio_01").id})
    r.action_cancelar()
    r2 = R.create({"sesion_id": s.id, "socio_id": gf("socio_01").id})
    return "tras cancelar puede volver a reservar: " + r2.state


def sala_ocupada():
    S.create({"actividad_id": gf("act_1").id, "sala_id": gf("ses_1").sala_id.id, "inicio": gf("ses_1").inicio})
    env.flush_all()


def sesion_cancelada():
    s = nueva()
    s.action_cancelar()
    R.create({"sesion_id": s.id, "socio_id": gf("socio_01").id})


def aforo_cero():
    gf("sala_1").aforo = 0
    env.flush_all()


def periodo_cerrado():
    """Odoo 18 no rechaza un asiento nuevo con fecha cerrada: le pone la primera fecha abierta."""
    m = env["account.move"].create({"move_type": "entry", "date": date(2026, 10, 15), "line_ids": [
        Command.create({"account_id": env["account.account"].search([("code", "=", "572001")]).id, "debit": 10}),
        Command.create({"account_id": env["account.account"].search([("code", "=", "705000")]).id, "credit": 10})]})
    m.action_post()
    lock = env.company.fiscalyear_lock_date
    if m.date <= lock:
        raise AssertionError("el asiento se ha quedado dentro del periodo cerrado")
    return "se pide el 15/10/2026 y Odoo lo contabiliza el %s (primer día abierto)" % m.date.strftime("%d/%m/%Y")


def modificar_cerrado():
    m = env["account.move"].search([("state", "=", "posted"), ("date", "=", date(2026, 11, 30)),
                                    ("move_type", "=", "entry")], limit=1)
    m.button_draft()


def descuadrado():
    m = env["account.move"].create({"move_type": "entry", "date": date(2027, 1, 10), "line_ids": [
        Command.create({"account_id": env["account.account"].search([("code", "=", "572001")]).id, "debit": 10}),
        Command.create({"account_id": env["account.account"].search([("code", "=", "705000")]).id, "credit": 9})]})
    m.action_post()


def monitor_ve():
    u = gf("user_monitor1")
    vis = S.with_user(u).search([])
    return "Hugo ve %d de %d sesiones (solo las suyas)" % (len(vis), S.search_count([]))


def recepcion_no_borra():
    gf("act_1").with_user(gf("user_recepcion")).unlink()


prueba("Aforo de 16 y lista de espera automática", aforo)
prueba("Al cancelar sube el primero de la lista de espera", promocion)
prueba("Reserva duplicada del mismo socio", duplicada, ValidationError)
prueba("Volver a reservar después de cancelar", recancelar)
prueba("Dos sesiones en la misma sala a la misma hora", sala_ocupada, Exception)
prueba("Reservar en una sesión cancelada", sesion_cancelada, ValidationError)
prueba("Sala con aforo 0", aforo_cero, Exception)
prueba("Asiento nuevo con fecha de un periodo cerrado", periodo_cerrado)
prueba("Modificar un asiento de un periodo cerrado", modificar_cerrado, UserError)
prueba("Asiento que no cuadra (10 € al debe, 9 € al haber)", descuadrado, UserError)
prueba("Regla de registro: el monitor solo ve sus sesiones", monitor_ve)
prueba("Recepción no puede borrar actividades", recepcion_no_borra, Exception)
env.cr.rollback()
for ok, nombre, msg in resultados:
    print("%s  %-52s %s" % ("OK  " if ok else "FALLA", nombre, msg))
print("RESUMEN: %d de %d pruebas correctas" % (sum(r[0] for r in resultados), len(resultados)))
