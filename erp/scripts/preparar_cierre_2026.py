"""M: deja preparado (en borrador) el cierre de 2026 SIN asiento de apertura de 2027.
Calcularlo y publicarlo se hace a mano en la pantalla "Cierres de ejercicio"."""
from datetime import date
from odoo import Command

C = env["account.fiscalyear.closing"]
if not C.search_count([("year", "=", 2026)]):
    viejo = C.search([("year", "=", 2025)])
    lineas = []
    for cfg in viejo.move_config_ids.filtered(lambda x: x.move_type != "opening").sorted("sequence"):
        lineas.append(Command.create({"name": cfg.name.replace("2025", "2026"), "code": cfg.code, "move_type": cfg.move_type,
            "sequence": cfg.sequence, "journal_id": cfg.journal_id.id, "date": date(2026, 12, 31), "closing_type_default": "balance",
            "mapping_ids": [Command.create({"name": m.name, "src_accounts": m.src_accounts, "dest_account_id": m.dest_account_id.id})
                            for m in cfg.mapping_ids]}))
    C.create({"name": "Cierre 2026 (sin apertura)", "year": 2026, "company_id": env.company.id, "check_draft_moves": True,
        "date_start": date(2026, 1, 1), "date_end": date(2026, 12, 31), "date_opening": date(2027, 1, 1), "move_config_ids": lineas})
    env.cr.commit()
print("cierres:", [(c.year, c.state) for c in C.search([])])
