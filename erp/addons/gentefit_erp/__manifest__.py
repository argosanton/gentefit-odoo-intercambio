# Ficha del módulo: Odoo la lee para saber qué es, de qué depende y qué ficheros cargar.
{
    "name": "GenteFit ERP",
    "version": "18.0.1.0.0",
    "summary": "Centros, salas, actividades, sesiones y reservas de la cooperativa GenteFit",
    "author": "Argos Anton Panchón",
    "license": "LGPL-3",
    "category": "Services",
    "depends": [
        "contacts", "hr", "sale_management", "purchase", "stock", "l10n_es",
        # Módulos libres de la OCA: informes contables, AEAT, año fiscal y cierre.
        "account_financial_report", "date_range", "account_fiscal_year",
        "account_fiscal_year_closing", "l10n_es_aeat_mod303",
    ],
    # El orden importa: primero la seguridad, luego datos, vistas y menús.
    "data": [
        "security/grupos.xml",
        "security/ir.model.access.csv",
        "data/catalogos.xml",
        "views/gentefit_views.xml",
        "report/informes.xml",
        "views/menus.xml",
    ],
    "application": True,
}
