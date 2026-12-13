# Antes de instalar la contabilidad hay que decir que la empresa es española,
# para que Odoo cargue el Plan General Contable y los impuestos de España.
env.company.write({"name": "GenteFit Coop. V.", "country_id": env.ref("base.es").id})
env.cr.commit()
