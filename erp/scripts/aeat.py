"""K.II: modelo 303 (IVA) del cuarto trimestre de 2026 con el módulo libre de la OCA."""
from datetime import date

c = env.company
M = env["l10n.es.aeat.mod303.report"]
r = M.search([], limit=1) or M.create({"company_id": c.id, "company_vat": c.vat[2:], "contact_name": "Marta Soler",
    "contact_phone": "960000000", "year": 2026, "period_type": "4T", "date_start": date(2026, 10, 1),
    "date_end": date(2026, 12, 31), "name": "3030000000001", "support_type": "T",
    "counterpart_account_id": env["account.account"].search([("code", "=like", "4750%")], limit=1).id,
    "journal_id": env["account.journal"].search([("type", "=", "general")], limit=1).id})
r.button_calculate()
env.cr.commit()
print("303:", r.state, "devengado", r.total_devengado, "deducir", r.total_deducir, "resultado", r.resultado_liquidacion)
