// Graba la demo en el navegador: recorre Odoo, pone los subtítulos encima de la página,
// saca las capturas de la memoria y genera el .srt.  Uso: node video/grabar.js
const { abrir } = require('./navegador');
const fs = require('fs');
const BASE = 'http://localhost:8070', OUT = process.env.SALIDA, CLAVE = process.env.GENTEFIT_P5_PASSWORD;
const DIR = { cap: OUT + '/capturas', inf: OUT + '/informes', vid: OUT + '/video' };
Object.values(DIR).forEach(d => fs.mkdirSync(d, { recursive: true }));
let page, inicio, texto = '';
const subs = [], fallos = [];
const espera = s => page.waitForTimeout(s * 1000);

async function pintar() {
  await page.evaluate(t => {
    let d = document.getElementById('sub');
    if (!d) { d = document.createElement('div'); d.id = 'sub'; document.documentElement.appendChild(d); }
    d.style.cssText = 'position:fixed;left:50%;bottom:26px;transform:translateX(-50%);max-width:82%;z-index:2147483647;' +
      'background:rgba(0,0,0,.82);color:#fff;font:600 23px/1.4 -apple-system,Arial;padding:12px 22px;border-radius:10px;text-align:center;pointer-events:none';
    d.textContent = t; d.style.display = t ? 'block' : 'none';
  }, texto).catch(() => {});
}
async function decir(t, seg) {
  texto = t; await pintar();
  const d = seg || Math.max(3.8, t.length / 17 + 1);
  const ini = (Date.now() - inicio) / 1000;
  await espera(d);
  subs.push([ini, ini + d, t]);
}
async function foto(nombre) {
  const t = texto; texto = ''; await pintar();
  await page.screenshot({ path: `${DIR.cap}/${nombre}.png` });
  texto = t; await pintar();
}
async function ir(ruta) {
  await page.goto(BASE + ruta);
  await page.waitForSelector('.o_action_manager .o_view_controller, .modal .o_form_view, .o_action_manager .o_report_iframe, .o_action_manager iframe', { timeout: 30000 });
  await page.waitForLoadState('networkidle').catch(() => {});
  await espera(0.8); await pintar();
}
const clic = async (sel, pausa = 1.4) => {
  await page.locator(sel).first().click({ timeout: 8000 });
  await page.waitForLoadState('networkidle').catch(() => {});
  await espera(pausa); await pintar();
};
const aceptar = async () => { const b = page.locator('.modal footer .btn-primary').first(); if (await b.count()) await clic('.modal footer .btn-primary'); };
async function paso(nombre, fn) {
  try { await fn(); console.log('ok ', nombre); }
  catch (e) { fallos.push(nombre); console.log('FALLO', nombre, e.message.split('\n')[0]); await foto('fallo_' + nombre); }
}
async function fecha(campo, valor) {
  const caja = page.locator(`div[name="${campo}"]`).first();
  if (!(await caja.locator('input').count())) await caja.locator('button, span').first().click();
  const input = caja.locator('input').first();
  await input.fill(valor); await input.press('Tab'); await espera(0.6);
}
async function guardar() { const b = page.locator('.o_form_button_save'); if (await b.first().isVisible()) await clic('.o_form_button_save'); }
async function bajar(url, fichero) {
  const r = await page.request.get(BASE + url, { timeout: 90000 });
  if (!r.ok()) throw new Error(url + ' -> ' + r.status());
  fs.writeFileSync(`${DIR.inf}/${fichero}`, await r.body());
}
const rpc = async (model, method, args, kwargs = {}) => {
  const r = await page.request.post(BASE + '/web/dataset/call_kw', { data: { jsonrpc: '2.0', method: 'call', params: { model, method, args, kwargs } } });
  const j = await r.json(); if (j.error) throw new Error(j.error.data.message); return j.result;
};

(async () => {
  const nav = await abrir({ ancho: 1440, alto: 900, carpetaVideo: DIR.vid });
  page = nav.page; inicio = nav.inicio;

  await paso('01_acceso', async () => {
    await page.goto(BASE + '/web/login'); await pintar();
    await decir('Producto 5 de FP.452: el ERP Odoo 18 configurado para la cooperativa GenteFit.');
    await page.fill('#login', 'direccion@gentefit.example'); await page.fill('#password', CLAVE);
    await decir('Entro como Dirección. Cada persona tiene su usuario y solo ve lo que le toca por su rol.');
    await page.click('button[type="submit"]'); await page.waitForSelector('.o_main_navbar'); await espera(2);
  });
  const ids = {};
  ids.ses = 1;
  await paso('02_sesiones', async () => {
    await ir('/odoo/action-558');
    await decir('He creado un módulo propio, GenteFit, con cinco tablas: centros, salas, actividades, sesiones y reservas.');
    await foto('01_calendario_sesiones');
    await ir('/odoo/action-558/1');
    await decir('Esta sesión tiene 16 plazas de 16 ocupadas y 2 personas en lista de espera.');
    await foto('02_sesion_llena');
    await clic('.o_data_row button[name="action_cancelar"]', 2);
    await decir('Si cancelo una reserva, la primera de la lista de espera pasa sola a confirmada. La regla vive en la sesión.');
    await foto('03_lista_espera_promocion');
    await ir('/odoo/action-557/1');
    await decir('Los formularios agrupan los datos por sentido. La actividad conserva el código GF-ACT que usamos en el Producto 4.');
    await foto('04_formulario_actividad');
  });
  await paso('03_usuarios', async () => {
    await ir('/odoo/users');
    await decir('Seis personas usuarias con cuatro roles en escalera: monitor, recepción, encargado y dirección.');
    await foto('05_usuarios');
    await ir('/odoo/employees');
    await decir('Cada usuario está enlazado con su ficha de empleado y su departamento.');
    await foto('06_empleados');
  });
  await paso('04_contactos', async () => {
    await ir('/odoo/action-560');
    await decir('Los socios son contactos de Odoo con campos extra, así sirven directamente para facturar.');
    await foto('07_socios');
    await ir('/odoo/contacts?view_type=kanban');
    await decir('Clientes y proveedores tienen su categoría: socio, empresa colaboradora, suplementación, equipamiento...');
    await foto('08_contactos_categorias');
  });
  await paso('05_productos', async () => {
    await ir('/odoo/action-561');
    await decir('El catálogo tiene categorías y productos con stock mínimo. En rojo, lo que hay que volver a pedir.');
    await foto('09_productos_a_reponer');
  });
  await paso('06_ejercicios', async () => {
    await ir('/odoo/action-462');
    await decir('Fiscalidad. Creo los ejercicios 2025 y 2026...');
    await foto('10_anios_fiscales');
    await ir('/odoo/action-93');
    await decir('...y los doce periodos mensuales de 2026.');
    await foto('11_periodos_mensuales');
  });
  await paso('07_reapertura_2025', async () => {
    await ir('/odoo/action-463/1');
    await decir('El ejercicio 2025 está cerrado: regularización, asiento de cierre y apertura de 2026.');
    await foto('12_cierre_2025');
    await ir('/odoo/action-565');
    await fecha('fiscalyear_lock_date', ''); await guardar();
    await decir('Para reabrirlo, primero quito el bloqueo de fechas.');
    await ir('/odoo/action-463/1');
    await clic('button[name="button_cancel"]', 2); await aceptar();
    await clic('button[name="button_recover"]', 2); await aceptar();
    await ir('/odoo/action-463/1');
    await decir('Anulo el cierre: sus asientos desaparecen y el ejercicio vuelve a borrador. Está reabierto.');
    await foto('13_2025_reabierto');
    await clic('button[name="button_calculate"]', 3); await aceptar();
    await clic('button[name="button_post"]', 3); await aceptar();
    await decir('Hechas las correcciones, lo calculo y lo publico otra vez.');
    await foto('14_2025_cerrado_otra_vez');
  });
  await paso('08_cuenta_asientos', async () => {
    await ir('/odoo/action-' + (await rpc('ir.model.data', 'check_object_reference', ['account', 'action_account_form']))[1] + '?');
    await page.locator('.o_searchview_input').fill('623'); await page.keyboard.press('Enter'); await espera(1.5); await pintar();
    await decir('Cuenta nueva 623001, monitores externos, creada copiando la 623000 del Plan General Contable.');
    await foto('15_cuenta_nueva');
    const nom = await rpc('account.move', 'search', [[['ref', '=', 'Nómina de noviembre']]]);
    await ir('/odoo/action-' + (await rpc('ir.model.data', 'check_object_reference', ['account', 'action_move_journal_line']))[1] + '/' + nom[0]);
    await decir('Asientos con varios apuntes. Este es la nómina de noviembre; Odoo no deja publicarlo si no cuadra.');
    await foto('16_asiento_varios_apuntes');
  });
  await paso('09_proveedores', async () => {
    await ir('/odoo/vendor-bills');
    await decir('Dos facturas de NutriSport, de octubre y noviembre, pagadas.');
    await foto('17_facturas_proveedor');
    const f = await rpc('account.move', 'search', [[['ref', '=', 'NS-2026-114']]]);
    await ir('/odoo/vendor-bills/' + f[0]);
    await clic('a.js_payment_info, a.o_field_widget .fa-info-circle, .js_payment_info, .fa-info-circle', 1.5).catch(() => {});
    await decir('Las dos se han conciliado con un único pago de 508,20 euros.');
    await foto('18_pago_unico');
    await page.keyboard.press('Escape');
  });
  await paso('10_libro_mayor', async () => {
    await ir('/odoo/action-436');
    await fecha('date_from', '01/01/2026');
    await foto('19_asistente_libro_mayor');
    await clic('button[name="button_export_html"]', 5);
    await decir('Libro mayor de 2026, con el informe libre de la OCA. Se puede exportar a PDF y a Excel.');
    await foto('20_libro_mayor');
  });
  await paso('11_modelo303', async () => {
    await ir('/odoo/action-550/1');
    await decir('Informe para la AEAT: modelo 303 del cuarto trimestre. IVA devengado menos deducible: 165,58 euros.');
    await foto('21_modelo_303');
    // Se baja hasta las casillas buscando el contenedor que de verdad tiene scroll (cambia según la vista)
    await page.evaluate(() => { const el = [...document.querySelectorAll('.o_action_manager *')].find(e => e.scrollHeight > e.clientHeight + 50 && /auto|scroll/.test(getComputedStyle(e).overflowY)); if (el) el.scrollTop = 650; });
    await espera(2); await foto('22_modelo_303_casillas');
  });
  await paso('12_analisis_cliente', async () => {
    const cli = (await rpc('res.partner', 'search', [[['name', 'ilike', 'Fisio Levante']]]))[0];
    await ir('/odoo/customer-invoices?');
    await page.locator('.o_searchview_input').fill('Fisio Levante'); await espera(1.5);
    // Se elige la opción «Cliente» del desplegable (no «Referencia»), sea cual sea su posición
    const pos = await page.locator('.o_searchview_autocomplete').evaluate(ul => [...ul.querySelectorAll(':scope > li')].findIndex(li => /Cliente|Contacto|Empresa/.test(li.textContent)));
    console.log('opción cliente en la posición', pos);
    for (let i = 0; i < pos; i++) await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter'); await espera(2); await pintar();
    await decir('Análisis de las facturas de un cliente: Clínica Fisio Levante, con importes y estado de cobro.');
    await foto('23_facturas_de_un_cliente');
    const inf = (await rpc('ir.model.data', 'check_object_reference', ['account', 'action_account_invoice_report_all']))[1];
    await ir('/odoo/action-' + inf + '?view_type=pivot');
    await decir('Y en el análisis de facturación se puede agrupar por cliente, producto o mes.');
    await foto('24_analisis_facturacion');
  });
  await paso('13_listados', async () => {
    const cli = await rpc('res.partner', 'search', [[['customer_rank', '>', 0]]]);
    const pro = await rpc('res.partner', 'search', [[['supplier_rank', '>', 0]]]);
    const prd = await rpc('product.product', 'search', [[['is_storable', '=', true]]]);
    for (const [doc, ids_, fich, titulo, cap] of [['doc_clientes', cli, 'Listado_clientes', 'Listado de clientes', '25_listado_clientes'],
      ['doc_proveedores', pro, 'Listado_proveedores', 'Listado de proveedores', '26_listado_proveedores'],
      ['doc_reponer', prd, 'Productos_a_reponer', 'Productos a reponer', '27_listado_reponer']]) {
      await bajar(`/report/pdf/gentefit_erp.${doc}/${ids_.join(',')}`, fich + '.pdf');
      await page.goto(`${BASE}/report/html/gentefit_erp.${doc}/${ids_.join(',')}`); await page.waitForLoadState('networkidle'); await espera(1); await pintar();
      await decir(titulo + ', listo para imprimir en PDF.', 4);
      await foto(cap);
    }
  });
  await paso('14_pedido', async () => {
    await ir('/odoo/sales/2');
    await decir('Logística. El Colegio La Senda pide barritas, bebida isotónica y 20 camisetas, que están agotadas.');
    await foto('28_pedido_venta');
    await ir('/odoo/inventory');
    await foto('29_inventario');
    await ir('/odoo/action-' + (await rpc('ir.model.data', 'check_object_reference', ['stock', 'action_picking_tree_all']))[1]);
    await decir('El almacén saca primero lo que hay y deja pendiente un segundo albarán con las camisetas.');
    await foto('30_albaranes');
    await ir('/odoo/purchase/1');
    await decir('La regla de reabastecimiento genera el pedido de compra al proveedor. Recibido el género, se completa la entrega.');
    await foto('31_pedido_compra');
    const sal = await rpc('stock.picking', 'search', [[['origin', '=', 'S00002']]], { order: 'id desc' });
    await ir('/odoo/action-' + (await rpc('ir.model.data', 'check_object_reference', ['stock', 'action_picking_tree_all']))[1] + '/' + sal[0]);
    await decir('Segunda salida del almacén validada. El stock se descuenta solo.');
    await foto('32_salida_almacen');
    const dev = await rpc('stock.picking', 'search', [[['return_id', '!=', false]]]);
    await ir('/odoo/action-' + (await rpc('ir.model.data', 'check_object_reference', ['stock', 'action_picking_tree_all']))[1] + '/' + dev[0]);
    await decir('Tercer escenario: una devolución. El material vuelve a entrar en el almacén.');
    await foto('33_devolucion');
    const inv = await rpc('account.move', 'search', [[['invoice_origin', '=', 'S00002']]]);
    await ir('/odoo/customer-invoices/' + inv[0]);
    await decir('Y el ciclo termina con la factura del pedido, ya cobrada.');
    await foto('34_factura_pedido');
  });
  await paso('15_cierre_final', async () => {
    await ir('/odoo/action-565');
    await fecha('fiscalyear_lock_date', '30/11/2026'); await guardar();
    await decir('Cierre manual de periodos: todo lo anterior al 30 de noviembre queda bloqueado.');
    await foto('35_cierre_periodos');
    await ir('/odoo/action-463/2');
    await clic('button[name="button_calculate"]', 3); await aceptar();
    await clic('button[name="button_post"]', 3); await aceptar();
    await decir('Último paso: cierro el ejercicio 2026 sin abrir el siguiente. Solo regularización y cierre.');
    await foto('36_cierre_2026_sin_apertura');
    await ir('/odoo/action-565');
    await fecha('fiscalyear_lock_date', '31/12/2026'); await guardar();
    await decir('Y bloqueo el año completo.');
    await foto('37_anio_bloqueado');
    await decir('GenteFit ya gestiona en Odoo sus clases, sus socios, su almacén y su contabilidad. Gracias.', 6);
  });

  await nav.cerrar(DIR.vid + '/GenteFit_P5_demo.mp4');
  const hms = s => new Date(Math.round(s * 1000)).toISOString().substr(11, 12).replace('.', ',');
  fs.writeFileSync(DIR.vid + '/GenteFit_P5_demo.srt', subs.map((s, i) => `${i + 1}\n${hms(s[0])} --> ${hms(s[1])}\n${s[2]}\n`).join('\n'));
  console.log('FALLOS:', fallos.join(', ') || 'ninguno');
})();
