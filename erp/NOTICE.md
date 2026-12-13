# Módulos de terceros

La carpeta `addons/oca/` contiene módulos de la [Odoo Community Association (OCA)](https://odoo-community.org/), copiados **sin modificar** de la rama `18.0` de sus repositorios. Cada módulo conserva sus autores y su licencia en el `__manifest__.py` y el `README.rst`.

| Módulo | Versión | Repositorio | Commit | Licencia |
|---|---|---|---|---|
| account_financial_report | 18.0.1.4.32 | [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) | b9e032f | AGPL-3 |
| account_tax_balance | 18.0.1.0.5 | [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) | b9e032f | AGPL-3 |
| account_fiscal_year | 18.0.1.0.0 | [OCA/account-financial-tools](https://github.com/OCA/account-financial-tools) | 718b30a | AGPL-3 |
| account_fiscal_year_closing | 18.0.1.0.1 | [OCA/account-closing](https://github.com/OCA/account-closing) | 96ddce5 | AGPL-3 |
| date_range | 18.0.5.0.3 | [OCA/server-ux](https://github.com/OCA/server-ux) | 70a87b3 | LGPL-3 |
| report_xlsx | 18.0.1.1.3 | [OCA/reporting-engine](https://github.com/OCA/reporting-engine) | 211ba53 | AGPL-3 |
| l10n_es_aeat | 18.0.2.3.8 | [OCA/l10n-spain](https://github.com/OCA/l10n-spain) | 086af96 | AGPL-3 |
| l10n_es_aeat_mod303 | 18.0.1.1.1 | [OCA/l10n-spain](https://github.com/OCA/l10n-spain) | 086af96 | AGPL-3 |

El texto de la AGPL-3 está en [`addons/oca/LICENSE-AGPL-3.txt`](addons/oca/LICENSE-AGPL-3.txt). La LGPL-3 de `date_range` está en <https://www.gnu.org/licenses/lgpl-3.0.html>.

Odoo 18 Community (imagen `odoo:18`) se distribuye con licencia LGPL-3, y PostgreSQL (imagen `postgres:16`), con la licencia PostgreSQL.
