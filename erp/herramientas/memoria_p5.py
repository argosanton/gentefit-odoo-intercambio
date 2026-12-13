"""Genera la memoria del Producto 5 y sus documentos de vídeo y de enlaces.

Uso:
  python3 memoria_p5.py --capturas DIR --figuras DIR --pruebas pruebas.txt --salida DIR \
      --video URL --repo URL --sites URL
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from docx_gf import Documento  # noqa: E402

A = argparse.ArgumentParser()
for opcion in ("capturas", "figuras", "pruebas", "salida", "video", "repo", "sites", "srt"):
    A.add_argument("--" + opcion, required=opcion not in ("srt",))
A.add_argument("--fecha", default="13 de diciembre de 2026")
a = A.parse_args()
CAP, FIG, OUT = Path(a.capturas), Path(a.figuras), Path(a.salida)
OUT.mkdir(parents=True, exist_ok=True)
BASE = Path(__file__).parent / "base_estilos"
TITULO = "Implementación del ERP Odoo para GenteFit"
NOMBRE = "producto5(P59)_AntonPanchon_Argos"
cap = lambda n: next(CAP.glob(f"{n:02d}_*.png"))

d = Documento(BASE, f"Argos Anton Panchón · ArgosDev · Producto 5: {TITULO}", titulo_meta="Producto 5 · " + TITULO)
d.portada("Producto 5", TITULO,
          "Funcionalidades iniciales y complementarias: estructura propia, usuarios y roles, fiscalidad y logística",
          [("Consultora", "Montserrat Mir Porcel"), ("Aula", "P59"), ("Semestre", "2026-1"), ("Entrega", a.fecha),
           ("Vídeo", f"[ver el vídeo explicativo]({a.video})")])

# ------------------------------------------------------------------ índice
d.h1("Índice")
for linea in ["1. Introducción y punto de partida", "2. Análisis de la empresa GenteFit", "3. Necesidades funcionales",
              "4. Plan de implantación", "5. Propuesta de elementos de la base de datos", "6. Configuración del ERP (apartados A a E)",
              "7. Usuarios, roles y permisos", "8. Fiscalidad (apartados F a M)", "9. Informes (apartado K)",
              "10. Tramitación de un pedido (apartado N)", "11. Pruebas de la operativa del ERP", "12. Propuestas de ampliación y mejora",
              "13. Instalación automática y entrega", "14. Decisiones tomadas y alternativas descartadas", "15. Conclusiones",
              "Anexo A. Usuarios de prueba", "Anexo B. Correspondencia con el enunciado y la rúbrica", "Anexo C. Uso de herramientas de IA"]:
    d.p(linea, jc="left", after=30)
d.nota(f"**Vídeo explicativo:** [{a.video}]({a.video})   ·   **Código:** [{a.repo}]({a.repo})   ·   **Web del proyecto:** [{a.sites}]({a.sites})")
d.salto()

# ------------------------------------------------------------------ 1
d.h1("1. Introducción y punto de partida")
d.p("En los productos anteriores diseñé la aplicación de reservas de GenteFit (Producto 1), construí la capa de datos con "
    "**Entity Framework Core** y **SQL Server** (Producto 2), la aplicación web con roles (Producto 3) y el intercambio de "
    "clientes y actividades con **Odoo** mediante XML y Python (Producto 4). Este quinto producto da el paso que faltaba: "
    "convertir Odoo en el ERP real de la cooperativa, es decir, el sistema donde se llevan los socios, el almacén, las compras, "
    "las ventas y la contabilidad.")
d.p("Un **ERP** (*Enterprise Resource Planning*) es un programa que reúne en una sola base de datos la información de todos los "
    "departamentos de una empresa. La ventaja es que un dato se escribe una vez y lo aprovechan todos: el pedido que crea "
    "recepción descuenta el stock del almacén y genera el apunte que ve administración.")
d.p("El enunciado pide trasladar la infraestructura de la empresa del caso práctico a Odoo, configurar lo necesario para cubrir "
    "la rúbrica y añadir mejoras. Lo he resuelto con tres piezas que se complementan:")
d.vineta("**Aplicaciones estándar de Odoo 18 Community:** Contactos, Empleados, Ventas, Compras, Inventario y Facturación con la "
         "localización española (`l10n_es`, Plan General Contable de pymes e IVA).")
d.vineta("**Un módulo propio, `gentefit_erp`,** con las tablas que Odoo no trae: centros, salas, actividades, sesiones y reservas, "
         "con las mismas reglas de negocio que la aplicación .NET (aforo de 16, lista de espera, sin duplicados).")
d.vineta("**Ocho módulos libres de la OCA** (*Odoo Community Association*, la comunidad que mantiene los módulos libres de Odoo) "
         "para lo que la edición Community no incluye: libro mayor, modelo 303 de la AEAT, años fiscales y cierre del ejercicio.")
d.p("Todo se instala con un solo comando (`python3 instalar.py`) sobre Docker, igual que en el Producto 4, así que cualquiera "
    "puede reproducir exactamente el mismo ERP que se ve en las capturas y en el vídeo.")
d.nota("**Decisión principal:** usar Odoo Community con módulos de la OCA y no una versión de prueba de Odoo Enterprise. "
       "La versión de prueba caduca a los 15 días y no se puede instalar en local con Docker; Community es libre, gratuita y "
       "es la que usamos desde el Producto 4, así que la integración con la aplicación .NET sigue funcionando.")

# ------------------------------------------------------------------ 2
d.h1("2. Análisis de la empresa GenteFit")
d.p("GenteFit es una **cooperativa de centros deportivos** de València. Sus socios pagan una cuota mensual y reservan plazas en "
    "clases dirigidas (yoga, pilates, spinning…) que se imparten en las salas de cada centro. Lo que hace especial a la empresa, "
    "y condiciona la configuración del ERP, es esto:")
d.tabla(["Característica", "Qué supone para el ERP"], [
    ["Varios centros, cada uno con sus salas", "Hace falta una tabla de centros y otra de salas con su aforo (16 plazas)."],
    ["Actividad y sesión son cosas distintas", "«Yoga» es la actividad; «Yoga el lunes a las 9:00 en la sala Turia» es la sesión. Dos tablas."],
    ["Plazas limitadas y lista de espera", "La reserva número 17 no se rechaza: queda en espera y sube sola cuando alguien cancela."],
    ["Es una cooperativa", "Las personas socias aportan capital (cuenta 100) y la forma jurídica es Coop. V.: su CIF empieza por F, la letra de las cooperativas."],
    ["Cobra cuotas y vende productos", "Servicios (cuota mensual, clase suelta) y productos con stock: suplementación, accesorios y material."],
    ["Trabaja con empresas", "Una clínica de fisioterapia compra bonos de clases; un colegio compra material para sus alumnos."],
    ["Compra a proveedores", "Suplementación, equipamiento y servicios (limpieza). Hay que controlar qué reponer."],
    ["Personal con funciones distintas", "Dirección, administración, encargados de centro, recepción y monitores: cada uno ve lo suyo."],
], anchos=[3300, 6338], pie="Rasgos de GenteFit y su efecto en la configuración.")
d.h2("Organización y departamentos")
d.p("A partir del caso práctico he definido cinco departamentos y seis personas, que en Odoo son a la vez **empleados** "
    "(módulo Empleados) y **usuarios** (personas que entran al ERP):")
d.tabla(["Departamento", "Persona", "Puesto", "Rol en el ERP"], [
    ["Dirección", "Marta Soler", "Gerente", "Dirección (y administradora técnica)"],
    ["Administración", "Andrea Ferrer", "Responsable de administración", "Dirección"],
    ["Almacén y compras", "Pau Gimeno", "Encargado de centro", "Encargado de centro"],
    ["Recepción", "Laura Vidal", "Recepcionista", "Recepción"],
    ["Actividades dirigidas", "Hugo Martí", "Monitor de fitness", "Monitor"],
    ["Actividades dirigidas", "Nerea Campos", "Monitora de yoga y pilates", "Monitor"],
], anchos=[2200, 1900, 2800, 2738], pie="Departamentos, personas y rol asignado. Todos los nombres son inventados.")

# ------------------------------------------------------------------ 3
d.h1("3. Necesidades funcionales")
d.p("Del enunciado y del caso práctico extraigo estas necesidades. La tabla dice, para cada una, con qué parte de Odoo se cubre "
    "y en qué apartado de esta memoria está la prueba.")
d.tabla(["#", "Necesidad", "Cómo se cubre en Odoo", "Apartado"], [
    ["N1", "Programar sesiones de actividades en salas con aforo", "Módulo propio gentefit_erp (sesiones, vista calendario)", "6.A, 6.B"],
    ["N2", "Reservar plazas con lista de espera automática", "Modelo gentefit.reserva y regla en la sesión", "6.A, 11"],
    ["N3", "Ficha de socio con centro, alta y baja", "Contactos (res.partner) ampliado con campos propios", "6.C"],
    ["N4", "Clientes y proveedores clasificados", "Etiquetas de contacto jerárquicas", "6.C"],
    ["N5", "Catálogo de productos y servicios por familias", "Categorías de producto y productos", "6.D, 6.E"],
    ["N6", "Controlar existencias y saber qué reponer", "Inventario + reglas de reabastecimiento + informe propio", "6.E, 9"],
    ["N7", "Cada persona ve solo lo que necesita", "Grupos en escalera y reglas de registro", "7"],
    ["N8", "Contabilidad española con IVA", "Facturación + l10n_es (PGC pymes)", "8"],
    ["N9", "Ejercicios, periodos y cierres", "OCA: account_fiscal_year, date_range, account_fiscal_year_closing", "8.F, 8.G, 8.M"],
    ["N10", "Informes contables y fiscales", "OCA: account_financial_report y l10n_es_aeat_mod303 + informes propios", "9"],
    ["N11", "Vender y servir pedidos desde el almacén", "Ventas + Inventario + Compras", "10"],
    ["N12", "Seguir intercambiando datos con la app .NET", "Mismos campos clave que en el P4 (DNI en ref, código GF-ACT)", "6.C, 12"],
], anchos=[500, 3100, 4300, 1738], pie="Necesidades funcionales y dónde se resuelven.")

# ------------------------------------------------------------------ 4
d.h1("4. Plan de implantación")
d.p("Propongo implantar el ERP en **ocho semanas**, empezando el lunes 11 de enero de 2027. Las fases se solapan cuando no "
    "dependen unas de otras (por ejemplo, el catálogo se puede cargar mientras se termina el módulo de sesiones), y hay "
    "cuatro hitos que marcan cuándo se puede pasar a la siguiente etapa.")
d.imagen(FIG / "gantt.png", "Línea temporal de la implantación con sus hitos (H1 a H4).", ancho_cm=17)
d.tabla(["Hito", "Fecha", "Qué se comprueba antes de seguir", "Responsable"], [
    ["H1 · Entorno listo", "22/01/2027", "Odoo arranca con un comando, con copia de seguridad y los usuarios creados", "Administración técnica"],
    ["H2 · Módulo validado", "5/02/2027", "Recepción reserva, cancela y ve la lista de espera sin ayuda", "Encargado de centro"],
    ["H3 · Contabilidad cuadrada", "19/02/2027", "Libro mayor y modelo 303 coinciden con los datos de la gestoría", "Administración"],
    ["H4 · Arranque", "1/03/2027", "Primer día con datos reales; la aplicación antigua queda en solo lectura", "Dirección"],
], anchos=[2000, 1200, 4600, 1838], pie="Hitos del plan y criterio para darlos por cumplidos.")
d.p("Los riesgos que más pueden retrasar el plan son la calidad de los datos que vienen de la aplicación (DNI repetidos, como "
    "ya vimos en el Producto 4) y la formación del personal de recepción, que usará el ERP todo el día. Por eso la fase 8 reutiliza "
    "el intercambio del P4, que ya avisa de los DNI repetidos, y la fase 9 se hace con las personas que de verdad lo van a usar.")

# ------------------------------------------------------------------ 5
d.h1("5. Propuesta de elementos de la base de datos")
d.p("El enunciado pide proponer qué elementos se incorporan a la base de datos (usuarios, empleados, directivos, productos, "
    "tipos de productos, proveedores, clientes…). Esta es la propuesta y lo que he cargado de ejemplo para poder probarlo todo:")
d.tabla(["Elemento", "Modelo de Odoo", "Cargado de ejemplo"], [
    ["Empresa", "res.company", "GenteFit Coop. V., València, con su CIF y el Plan General Contable de pymes"],
    ["Centros y salas", "gentefit.centro / gentefit.sala", "2 centros (Centro y Russafa) y 3 salas de 16 plazas"],
    ["Actividades", "gentefit.actividad", "6 actividades con código GF-ACT-0001 a GF-ACT-0006 (los mismos del P4)"],
    ["Sesiones y reservas", "gentefit.sesion / gentefit.reserva", "8 sesiones la semana del 14/12; una llena con 2 personas en espera"],
    ["Departamentos", "hr.department", "Dirección, Administración, Recepción, Actividades dirigidas, Almacén y compras"],
    ["Empleados y directivos", "hr.employee", "6 personas, 2 de ellas directivas (gerente y responsable de administración)"],
    ["Usuarios", "res.users", "6 usuarios con 4 roles propios (apartado 7)"],
    ["Clientes", "res.partner", "20 socios (con DNI en Referencia) y 2 empresas colaboradoras"],
    ["Proveedores", "res.partner", "NutriSport (suplementación), FitEquip Levante (equipamiento), Limpiezas Turia (servicios)"],
    ["Categorías de contacto", "res.partner.category", "Cliente › Socio / Empresa colaboradora / Usuario puntual; Proveedor › tres tipos"],
    ["Tipos de producto", "product.category", "GenteFit › Suplementación, Accesorios, Equipamiento de sala y Servicios, con subcategorías"],
    ["Productos", "product.product", "10 productos con stock (3 sin existencias) y 2 servicios (cuota y clase suelta)"],
    ["Reglas de reposición", "stock.warehouse.orderpoint", "Mínimo y máximo para cada producto almacenable"],
], anchos=[2000, 2900, 4738], pie="Elementos propuestos para la base de datos del ERP.")
d.imagen(FIG / "modelo_datos.png", "Tablas del módulo propio (granate y azul) y modelos estándar de Odoo que reutiliza (gris).", ancho_cm=17)
d.p("La decisión importante aquí es **no crear una tabla de socios**: un socio es un contacto de Odoo (`res.partner`) con "
    "cuatro campos más (`es_socio`, `centro_id`, `fecha_alta`, `fecha_baja`). Si hubiera creado una tabla aparte, no se le podría "
    "facturar ni vender, porque todas las aplicaciones de Odoo esperan un contacto. Además, el DNI sigue en el campo "
    "**Referencia**, igual que en el intercambio del Producto 4, así que los dos sistemas se siguen entendiendo.")

# ------------------------------------------------------------------ 6
d.salto()
d.h1("6. Configuración del ERP (apartados A a E)")
d.h2("A. Estructura de tablas para el esquema propuesto")
d.p("En Odoo no se escribe SQL para crear tablas. Se escribe una clase de Python por modelo y el **ORM** (la capa que traduce "
    "objetos a tablas, como Entity Framework en .NET) crea la tabla, sus columnas y sus claves ajenas al instalar el módulo. "
    "El módulo `gentefit_erp` tiene cinco modelos nuevos y amplía dos existentes:")
d.codigo('''class Sesion(models.Model):
    _name = "gentefit.sesion"
    actividad_id = fields.Many2one("gentefit.actividad", required=True, ondelete="restrict")
    sala_id      = fields.Many2one("gentefit.sala", required=True, ondelete="restrict")
    monitor_id   = fields.Many2one("hr.employee", "Monitor")
    inicio       = fields.Datetime(required=True)
    fin          = fields.Datetime(compute="_compute_fin", store=True)   # inicio + duración
    ocupadas     = fields.Integer(compute="_compute_plazas", store=True)
    libres       = fields.Integer(compute="_compute_plazas", store=True)
    en_espera    = fields.Integer(compute="_compute_plazas", store=True)

    # No puede haber dos sesiones en la misma sala a la misma hora
    _sql_constraints = [("sala_hora_unica", "unique(sala_id, inicio)",
                         "Esa sala ya tiene una sesión a esa hora.")]''', "Modelo de sesión (resumido). Las restricciones van en la base de datos.")
d.p("Las reglas de negocio están donde se cumplen siempre, venga el dato de donde venga (pantalla, importación o script):")
d.vineta("**Sin dos sesiones en la misma sala y hora:** restricción `UNIQUE(sala_id, inicio)` en PostgreSQL.")
d.vineta("**Sin reservas duplicadas:** índice único **filtrado** `(sesion_id, socio_id) WHERE state <> 'cancelada'`. Es la misma "
         "solución que usamos en SQL Server en el Producto 2: impide dos reservas vivas, pero deja volver a reservar tras cancelar.")
d.vineta("**Aforo positivo:** `CHECK(aforo > 0)` en las salas.")
d.vineta("**Bajas lógicas:** centros, salas y actividades tienen el campo `active`; al archivarlos desaparecen de las listas pero "
         "no se borra su historial. `ondelete=\"restrict\"` impide borrar una actividad que ya tiene sesiones.")
d.codigo('''def estado_para_nueva_reserva(self):
    """La decisión de confirmar o poner en espera vive en la sesión, no en la pantalla."""
    confirmadas = self.env["gentefit.reserva"].search_count(
        [("sesion_id", "=", self.id), ("state", "=", "confirmada")])
    return "confirmada" if confirmadas < self.aforo else "en_espera"

def promocionar_espera(self):
    """Si queda un hueco, sube el primero de la lista (el que reservó antes)."""
    while self.estado_para_nueva_reserva() == "confirmada":
        siguiente = self.env["gentefit.reserva"].search(
            [("sesion_id", "=", self.id), ("state", "=", "en_espera")], order="fecha, id", limit=1)
        if not siguiente:
            break
        siguiente.state = "confirmada"''', "La regla del aforo y la lista de espera, igual que en la clase Sesion de .NET.")
d.p("La lista de espera **no es una tabla**: son las reservas en estado «en espera» ordenadas por fecha. Es la misma decisión "
    "que tomamos en el diseño del Producto 1, y evita tener que mantener sincronizadas dos tablas.")

d.h2("B. Formularios para gestionar las actividades")
d.p("Cada modelo tiene sus vistas, escritas en XML: lista, formulario, búsqueda con filtros y, para las sesiones, un "
    "**calendario semanal**, que es como recepción piensa en las clases. He cuidado tres cosas: que se vea de un vistazo lo "
    "importante (colores), que no haga falta escribir lo que se puede calcular y que cada botón aparezca solo cuando tiene sentido.")
d.imagen(cap(1), "Calendario de sesiones de la semana: cada color es una actividad.")
d.imagen(cap(2), "Ficha de una sesión llena: 16 de 16 plazas ocupadas y 2 personas en lista de espera.")
d.p("En el formulario de la sesión, la fecha de fin y las plazas se calculan solas. Las reservas aparecen en verde si están "
    "confirmadas, en ámbar si están en espera y en gris si se cancelaron. La lista de sesiones se pinta de rojo cuando no quedan "
    "plazas, y el buscador tiene los filtros «Completas» y «Con lista de espera», que son las dos preguntas que más se hace recepción.")
d.imagen(cap(3), "Al cancelar una reserva, la primera persona en espera pasa sola a confirmada.")
d.imagen(cap(4), "Formulario de actividad: agrupa los datos y conserva el código GF-ACT del Producto 4.")
d.nota("**Por qué un módulo y no campos creados a mano desde la interfaz:** Odoo permite añadir campos con el modo "
       "desarrollador, pero así no hay reglas de negocio, no queda en Git y no se puede reinstalar en otro ordenador. "
       "Un módulo es código versionado: se revisa, se prueba y se instala igual en todas partes.")

d.h2("C. Clientes y proveedores con sus categorías")
d.p("He creado dos árboles de etiquetas (en Odoo, las categorías de contacto pueden tener padre): **Cliente** › Socio, Empresa "
    "colaboradora y Usuario puntual; y **Proveedor** › Suplementación, Equipamiento y Servicios. Los socios tienen además la "
    "pestaña GenteFit con su centro, sus fechas y el historial de reservas.")
d.imagen(cap(7), "Menú Socios del módulo: solo los contactos marcados como socio.")
d.imagen(cap(8), "Contactos con sus categorías: socios, empresas colaboradoras y proveedores.")
d.p("Los CIF de las empresas y de la propia cooperativa se han generado con su dígito de control correcto, porque Odoo "
    "valida el NIF español y rechaza los inventados al azar. En los socios, el DNI va en el campo Referencia, como en el P4.")

d.h2("D. Estructura de categorías de productos")
d.tabla(["Categoría", "Subcategorías", "Ejemplos"], [
    ["Suplementación", "Proteínas · Bebidas", "Barrita proteica, proteína whey, bebida isotónica, bebida energética"],
    ["Accesorios", "Textil · Entrenamiento", "Toalla y camiseta GenteFit, banda elástica, guantes"],
    ["Equipamiento de sala", "Material de fitness", "Esterilla de yoga, mancuernas"],
    ["Servicios", "Cuotas · Clases sueltas", "Cuota mensual de socio, clase suelta"],
], anchos=[2400, 2600, 4638], pie="Árbol de categorías de producto (todas cuelgan de «GenteFit»).")

d.h2("E. Productos en cada categoría, al menos uno sin existencias")
d.p("Cada categoría tiene varios productos, con precio de venta, coste, IVA del 21 %, proveedor habitual y una regla de "
    "reabastecimiento (stock mínimo y máximo). Tres productos se han dejado **sin existencias** a propósito: la bebida "
    "energética, la camiseta técnica y las mancuernas; la camiseta es la que provoca el escenario de rotura de stock del pedido.")
d.tabla(["Código", "Producto", "Venta", "Stock inicial", "Mínimo", "Máximo"], [
    ["SUP-001", "Barrita proteica chocolate", "2,20 €", "120", "40", "150"], ["SUP-002", "Proteína whey 1 kg", "29,90 €", "6", "10", "30"],
    ["SUP-003", "Bebida isotónica 500 ml", "1,80 €", "200", "60", "250"], ["SUP-004", "Bebida energética 250 ml", "2,00 €", "0", "48", "120"],
    ["ACC-001", "Toalla GenteFit", "9,50 €", "35", "10", "50"], ["ACC-002", "Camiseta técnica GenteFit", "16,00 €", "0", "12", "40"],
    ["ACC-003", "Banda elástica", "8,00 €", "40", "15", "60"], ["ACC-004", "Guantes de entrenamiento", "14,00 €", "3", "8", "25"],
    ["EQU-001", "Esterilla de yoga", "22,00 €", "24", "16", "40"], ["EQU-002", "Mancuernas 5 kg (par)", "34,00 €", "0", "6", "16"],
], anchos=[1100, 3500, 1100, 1400, 1200, 1338], pie="Productos almacenables. Además hay dos servicios: cuota mensual (39,90 €) y clase suelta (9 €).")
d.imagen(cap(9), "Informe propio «Productos a reponer»: en rojo, lo que hay que pedir al proveedor.")

# ------------------------------------------------------------------ 7
d.h1("7. Usuarios, roles y permisos")
d.p("Un **grupo** en Odoo es un conjunto de permisos. He creado cuatro grupos propios en la categoría GenteFit y los he "
    "puesto **en escalera**: cada uno hereda todo lo del anterior (campo `implied_ids`). Así no se repiten permisos y, si "
    "mañana recepción necesita algo nuevo, se lo doy a recepción y lo reciben también encargados y dirección.")
d.tabla(["Rol", "Hereda de", "Qué puede hacer", "Apps de Odoo que recibe"], [
    ["Monitor", "Usuario interno", "Ver solo sus propias sesiones y sus reservas", "—"],
    ["Recepción", "Usuario interno", "Reservar y cancelar, dar de alta socios, vender y facturar", "Contactos, Ventas (usuario), Facturación"],
    ["Encargado de centro", "Recepción", "Crear actividades, salas y sesiones; cancelar sesiones; comprar y gestionar el almacén", "Inventario, Compras y Ventas (responsable)"],
    ["Dirección", "Encargado", "Todo, incluida la contabilidad, el modelo 303, los cierres y Empleados", "Contabilidad, AEAT, Empleados (responsable)"],
], anchos=[1600, 1500, 3700, 2838], pie="Roles en escalera.")
d.p("Además de los permisos por modelo (fichero `ir.model.access.csv`: leer, escribir, crear y borrar), hay una **regla de "
    "registro** (`ir.rule`), que filtra filas: un monitor solo ve las sesiones en las que es el monitor. Recepción tiene otra regla "
    "que le deja ver todas. Las reglas de distintos grupos se suman, así que un encargado, que hereda de recepción, también lo ve todo.")
d.codigo('''<record id="regla_monitor_sesiones" model="ir.rule">
    <field name="name">Monitor: solo sus sesiones</field>
    <field name="model_id" ref="model_gentefit_sesion"/>
    <field name="domain_force">[('monitor_id.user_id', '=', user.id)]</field>
    <field name="groups" eval="[Command.link(ref('grupo_monitor'))]"/>
</record>''', "Regla de registro: filtra las filas que ve cada monitor.")
d.tabla(["Modelo", "Monitor", "Recepción", "Encargado", "Dirección"], [
    ["Centros, salas, actividades", "Leer", "Leer", "Leer, crear, modificar", "Todo"],
    ["Sesiones", "Leer (solo las suyas)", "Leer", "Leer, crear, modificar", "Todo"],
    ["Reservas", "Leer", "Leer, crear, modificar", "Leer, crear, modificar", "Todo"],
], anchos=[2800, 1700, 1700, 1800, 1638], pie="Permisos del módulo propio. Borrar solo puede Dirección: lo normal es archivar.")
d.imagen(cap(5), "Los seis usuarios creados, cada uno con su rol.")
d.imagen(cap(6), "Empleados por departamento, enlazados con su usuario.")
d.nota("**Contraseñas:** no hay ninguna escrita en el código ni en esta memoria. El instalador genera una contraseña aleatoria de "
       "pruebas y la guarda en el fichero `.env`, que no se sube a Git, igual que hicimos con `GENTEFIT_BD` en .NET.")

# ------------------------------------------------------------------ 8
d.salto()
d.h1("8. Fiscalidad (apartados F a M)")
d.p("Antes de instalar la contabilidad indiqué que la empresa es española. Con eso, Odoo carga el **Plan General Contable de "
    "pymes**, los impuestos (IVA del 21 %, 10 % y 4 %) y las posiciones fiscales. Odoo Community no trae ni años fiscales ni "
    "cierre del ejercicio, así que he usado los módulos de la OCA `account_fiscal_year`, `date_range` y `account_fiscal_year_closing`.")
d.h2("F. Año fiscal nuevo con sus periodos mensuales")
d.p("He creado los ejercicios **2025** y **2026** y, para 2026, los **doce periodos mensuales** como rangos de fechas del tipo "
    "«Mes fiscal», sin solaparse. Estos periodos aparecen después en los filtros de todos los informes.")
d.imagen(cap(10), "Ejercicios fiscales 2025 y 2026.")
d.imagen(cap(11), "Los doce periodos mensuales de 2026.")
d.h2("G. Cerrar el año anterior, abrir el nuevo y reabrir el año cerrado")
d.p("Para que el cierre tenga contenido, 2025 tiene tres asientos: la aportación de capital de las personas socias (30.000 €), "
    "las cuotas del año (48.000 €) y los gastos de alquiler y suministros (20.000 €). El cierre del ejercicio se configura con tres "
    "movimientos, como se hace en la contabilidad española:")
d.numerada(1, "**Regularización (pérdidas y ganancias):** lleva el saldo de las cuentas de los grupos 6 y 7 a la **129** (resultado del ejercicio). Aquí, 28.000 € de beneficio.")
d.numerada(2, "**Asiento de cierre:** salda todas las cuentas de balance (grupos 1 a 5) a 31 de diciembre.")
d.numerada(3, "**Asiento de apertura:** el inverso del de cierre, a 1 de enero de 2026. Así 2026 empieza con los mismos saldos.")
d.imagen(cap(12), "Cierre de 2025 publicado: regularización, cierre y apertura de 2026.")
d.p("Para **reabrir** el año: primero se quita la fecha de bloqueo (si no, Odoo no deja tocar nada de 2025); después se "
    "**cancela** el cierre, que borra sus tres asientos, y se recupera a borrador. En ese momento 2025 vuelve a estar abierto y se "
    "pueden corregir errores. Al terminar, se calcula y se publica otra vez, y se vuelve a bloquear.")
d.imagen(cap(13), "Cierre cancelado y recuperado: 2025 vuelve a estar abierto.")
d.imagen(cap(14), "Cierre recalculado y publicado de nuevo.")
d.h2("H. Cuenta nueva a partir de una existente")
d.p("GenteFit contrata monitores externos y conviene separar ese gasto. He creado la cuenta **623001 «Servicios de monitores "
    "externos»** duplicando la 623000 (servicios de profesionales independientes): hereda su tipo (gasto), sus impuestos y su "
    "comportamiento en los informes, y solo cambian el código y el nombre.")
d.imagen(cap(15), "La cuenta 623001 junto a la 623000 de la que procede.")
d.h2("I. Asientos contables con varios apuntes")
d.p("Un **asiento** es una operación contable; cada línea es un **apunte**. Los dos asientos de 2026 tienen varios apuntes:")
d.tabla(["Asiento", "Debe", "Haber"], [
    ["Nómina de noviembre (30/11/2026)", "640 Sueldos 6.200 € · 642 Seguridad Social empresa 1.900 €",
     "4751 IRPF 868 € · 476 Seguridad Social 2.295 € · 465 Remuneraciones pendientes 4.937 €"],
    ["Monitores externos y limpieza (30/11/2026)", "623001 Monitores externos 750 € · 629 Otros servicios 320 €", "572 Bancos 1.070 €"],
], anchos=[2800, 3400, 3438], pie="Asientos con varios apuntes. Odoo no deja publicar uno que no cuadre.")
d.imagen(cap(16), "Asiento de la nómina con sus cinco apuntes.")
d.h2("J. Dos facturas de proveedor conciliadas en un solo pago")
d.p("NutriSport nos factura en octubre 200 barritas (NS-2026-114) y en noviembre 300 bebidas isotónicas (NS-2026-139): "
    "254,10 € cada una con el IVA. El 25 de noviembre se pagan las dos con **una sola transferencia de 508,20 €**. En el asistente de "
    "pago se seleccionan las dos facturas y se marca «agrupar pagos»: Odoo crea un único pago y lo **concilia** (lo empareja) con "
    "las dos, que quedan como pagadas.")
d.imagen(cap(17), "Las dos facturas de NutriSport, pagadas.")
d.imagen(cap(18), "Detalle del pago: un solo movimiento de 508,20 € concilia las dos facturas.")
d.nota("**Un detalle de Odoo 18:** para que un pago quede «pagado» y no «en proceso», el diario de banco necesita una cuenta "
       "de pagos pendientes. He creado la 572009 como cuenta puente y la he asignado a los métodos de pago del banco.")
d.h2("L. Cerrar los periodos de forma manual")
d.p("Odoo no cierra los periodos uno a uno, sino con **fechas de bloqueo**: todo lo anterior a la fecha queda cerrado y no se "
    "puede crear ni modificar. He añadido al menú de Contabilidad una pantalla propia, «Cierre de periodos», que reúne las "
    "cuatro fechas (contabilidad, impuestos, ventas y compras). La contabilidad queda cerrada hasta el 30 de noviembre y los "
    "impuestos hasta el 30 de septiembre, porque el tercer trimestre ya se declaró.")
d.p("Al probarlo descubrí un detalle de Odoo 18 que conviene saber: si alguien publica un asiento **nuevo** con una fecha "
    "cerrada, Odoo no lo rechaza, sino que lo contabiliza en el primer día abierto. Lo que sí bloquea es **modificar** o "
    "devolver a borrador un asiento que ya está en el periodo cerrado. Las dos cosas están comprobadas en el apartado 11.")
d.imagen(cap(35), "Pantalla «Cierre de periodos»: todo lo anterior al 30/11/2026 queda bloqueado.")
d.h2("M. Cerrar el ejercicio sin abrir uno nuevo")
d.p("Para 2026 he preparado un cierre con **solo dos movimientos**: la regularización y el asiento de cierre, **sin asiento "
    "de apertura** de 2027. Es lo que se hace, por ejemplo, cuando la empresa cesa su actividad o cuando se quiere revisar el "
    "cierre antes de abrir el año siguiente. Después se bloquea el año completo (31/12/2026).")
d.imagen(cap(36), "Cierre de 2026 publicado con regularización y cierre, sin apertura.")
d.imagen(cap(37), "Año 2026 bloqueado por completo.")

# ------------------------------------------------------------------ 9
d.salto()
d.h1("9. Informes (apartado K)")
d.p("La rúbrica pide informes para el libro mayor, la AEAT, clientes, proveedores, stock y reposición. Uso tres fuentes: "
    "los informes de la OCA (libro mayor y modelo 303), el análisis de facturación de Odoo y tres listados en PDF propios, "
    "hechos con **QWeb**, el lenguaje de plantillas de Odoo.")
d.h2("K.I. Libro mayor")
d.p("El libro mayor muestra, cuenta por cuenta, todos sus apuntes con el saldo acumulado. Se pide desde un asistente donde se "
    "elige el periodo y se puede ver en pantalla o exportar a PDF y a Excel.")
d.imagen(cap(19), "Asistente del libro mayor (módulo account_financial_report de la OCA).")
d.imagen(cap(20), "Libro mayor de 2026 en pantalla.")
d.h2("K.II. Informes para la AEAT: modelo 303")
d.p("El **modelo 303** es la autoliquidación trimestral del IVA. El módulo `l10n_es_aeat_mod303` calcula cada casilla a partir "
    "de los impuestos de las facturas. En el cuarto trimestre de 2026 sale un IVA devengado de 344,50 € y uno deducible de "
    "178,92 €, así que GenteFit tiene que ingresar **165,58 €**. El módulo también genera el fichero para presentarlo en la sede "
    "electrónica de la AEAT.")
d.imagen(cap(21), "Modelo 303 del cuarto trimestre de 2026.")
d.imagen(cap(22), "Casillas del modelo 303 calculadas a partir de las facturas.")
d.h2("K.III. Análisis de las facturas de un cliente")
d.imagen(cap(23), "Facturas de la Clínica Fisio Levante, con su importe y estado de cobro.")
d.imagen(cap(24), "Análisis de facturación: se puede agrupar por cliente, producto o mes.")
d.h2("K.IV a K.VI. Listados de clientes, de proveedores y de productos a reponer")
d.p("Los tres listados son informes QWeb del módulo propio y se pueden imprimir desde la acción «Imprimir» de cualquier lista. "
    "El de productos a reponer usa un campo calculado: compara el **stock previsto** (lo que hay, más lo que viene de camino, menos "
    "lo comprometido) con el mínimo de la regla de reabastecimiento, y propone pedir hasta el máximo.")
d.codigo('''falta = regla and p.virtual_available < regla.product_min_qty
p.por_reponer = regla.product_max_qty - p.virtual_available if falta else 0.0''',
         "Cálculo de la cantidad a reponer. Se usa el stock previsto, no el físico, para no pedir dos veces.")
d.imagen(cap(25), "Listado de clientes en PDF.", ancho_cm=13)
d.imagen(cap(26), "Listado de proveedores en PDF.", ancho_cm=13)
d.imagen(cap(27), "Listado de productos a reponer, con la cantidad y el proveedor.", ancho_cm=13)

# ------------------------------------------------------------------ 10
d.salto()
d.h1("10. Tramitación de un pedido (apartado N)")
d.p("La rúbrica valora más plantear **varios escenarios** que solo el del enunciado. He tramitado tres pedidos completos, desde "
    "la petición hasta la salida del almacén y la factura:")
d.tabla(["Escenario", "Pedido", "Qué pasa en el almacén", "Resultado"], [
    ["A · Hay existencias", "S00001 · Ana Peris: 12 barritas, una toalla y una esterilla (70,06 €)", "Una sola salida (WH/OUT/00001)", "Servido el mismo día"],
    ["B · Rotura de stock", "S00002 · Colegio La Senda: 40 barritas, 60 isotónicas y 20 camisetas", "Sale lo que hay; las camisetas quedan pendientes en un segundo albarán", "Compra a proveedor, recepción y segunda salida; factura de 624,36 € cobrada"],
    ["C · Devolución", "Ana devuelve 2 barritas del pedido A", "Entrada al almacén (WH/IN/00002)", "El stock vuelve a subir"],
], anchos=[1700, 3200, 2600, 2138], pie="Escenarios logísticos tramitados.")
d.imagen(FIG / "flujo_pedido.png", "Recorrido completo del escenario B.", ancho_cm=17)
d.p("En el escenario B, al confirmar el pedido Odoo reserva lo que hay. Las camisetas no tienen stock, así que la primera salida "
    "lleva solo las barritas y las bebidas, y deja un **pedido pendiente** (*backorder*) con las camisetas. La regla de "
    "reabastecimiento de la camiseta (mínimo 12, máximo 40) detecta que el stock previsto es de −20 y propone comprar **60 "
    "unidades** a FitEquip Levante, su proveedor habitual. Al recibir la compra se valida la segunda salida, se factura el "
    "pedido y se registra el cobro.")
d.imagen(cap(28), "Pedido de venta del colegio.")
d.imagen(cap(30), "Los albaranes: la primera salida servida y la segunda pendiente hasta que llega la compra.")
d.imagen(cap(31), "Pedido de compra generado por la regla de reabastecimiento.")
d.imagen(cap(32), "Segunda salida validada: el pedido queda completo.")
d.imagen(cap(33), "Escenario C: la devolución entra en el almacén.")
d.imagen(cap(34), "Factura del pedido, cobrada.")
d.p("Por ser un centro deportivo, los artículos son los que tienen sentido en recepción: barritas proteicas, bebidas "
    "isotónicas y energéticas, textil con la marca y material de entrenamiento, como sugiere el enunciado.")

# ------------------------------------------------------------------ 11
d.h1("11. Pruebas de la operativa del ERP")
d.p("Además de lo que se ve en las capturas, he escrito un script de pruebas (`scripts/pruebas.py`) que comprueba las reglas "
    "de negocio y la seguridad contra el propio Odoo. Cada prueba se hace dentro de un punto de guardado (*savepoint*) y al final "
    "todo se deshace, así que se puede lanzar las veces que haga falta sin ensuciar los datos.")
filas, resumen = [], ""
for linea in Path(a.pruebas).read_text(encoding="utf8").splitlines():
    if linea.startswith("RESUMEN"):
        resumen = linea.split(":", 1)[1].strip()
    elif linea.strip():
        estado, resto = linea[:6].strip(), linea[6:]
        nombre, detalle = resto[:52].strip(), resto[52:].strip()
        filas.append([estado, nombre, detalle])
d.tabla(["Resultado", "Prueba", "Qué ha pasado"], filas, anchos=[1000, 3600, 5038],
        pie="Resultado de `scripts/pruebas.py` contra el ERP instalado: " + resumen + ".")
d.p("Las pruebas que «rechazan» algo son las importantes: demuestran que el ERP no deja hacer lo que no se debe (una reserva "
    "duplicada, un asiento en un periodo cerrado o descuadrado, una sala ocupada dos veces) y que lo explica con un mensaje claro.")

# ------------------------------------------------------------------ 12
d.salto()
d.h1("12. Propuestas de ampliación y mejora")
d.p("Estas son las mejoras que propondría a la cooperativa, ordenadas por el beneficio que aportan frente a su coste. Las dos "
    "primeras ya están empezadas en este producto o en el anterior.")
d.tabla(["Mejora", "Qué resuelve", "Cómo se haría", "Prioridad"], [
    ["1. Reservas de la app .NET en Odoo", "Hoy las reservas viven en SQL Server y Odoo solo recibe socios y actividades.",
     "Ampliar el intercambio XML del P4 para enviar sesiones y reservas a los modelos de gentefit_erp, con la misma clave (código y DNI).", "Alta"],
    ["2. Cuotas mensuales automáticas", "Facturar a mano 20 o 2.000 socios cada mes no escala.",
     "Módulo `contract` de la OCA: cada socio tiene un contrato que genera su factura de cuota el día 1, y el cobro por remesa SEPA.", "Alta"],
    ["3. Veri*factu / SII", "La normativa española obliga a enviar los registros de facturación a la AEAT.",
     "Odoo 18 ya incluye `l10n_es_edi_verifactu`. Hay que dar de alta el certificado de la cooperativa y probarlo en el entorno de pruebas de la AEAT.", "Alta (legal)"],
    ["4. TPV en recepción", "Vender una bebida hoy exige crear un pedido de venta.",
     "App Punto de venta (incluida en Community) con lector de códigos de barras; descuenta stock y factura al momento.", "Media"],
    ["5. Un almacén por centro", "Con un solo almacén no se sabe qué hay en Russafa y qué en el Centro.",
     "Activar multialmacén: un almacén por centro y traslados internos entre ellos.", "Media"],
    ["6. Portal del socio", "El socio no puede ver sus facturas ni sus reservas.",
     "Portal de Odoo con una vista propia de reservas; el socio entra con su correo.", "Media"],
    ["7. Mantenimiento del equipamiento", "Las bicis de spinning se averían y no queda registro.",
     "App Mantenimiento: cada equipo con sus revisiones periódicas y sus averías.", "Baja"],
    ["8. CRM para empresas", "Los convenios con clínicas y colegios se llevan por correo.",
     "App CRM: oportunidades, presupuestos y seguimiento de cada convenio.", "Baja"],
], anchos=[2300, 2500, 3700, 1138], pie="Propuestas de mejora priorizadas.")
d.p("La primera es la más interesante para el proyecto porque cierra el círculo: la aplicación .NET seguiría siendo la cara "
    "visible para los socios (reservar desde el móvil) y Odoo, el sistema donde se gestiona la empresa. Como el módulo "
    "`gentefit_erp` ya usa los mismos códigos de actividad y el DNI en el mismo campo que el intercambio del P4, el cambio se "
    "limita a añadir dos tipos de lote (sesiones y reservas) a `app_a_odoo.py`.")
d.nota("**Sobre Veri*factu:** el calendario de obligación se ha ido modificando; antes de activarlo hay que confirmar las fechas "
       "vigentes con la gestoría o en la web de la AEAT. Lo que sí es seguro es que Odoo 18 Community ya trae el módulo.")

# ------------------------------------------------------------------ 13
d.h1("13. Instalación automática y entrega")
d.p("Todo el producto se instala con un comando, igual que el Producto 4. El instalador comprueba que Docker esté arrancado, "
    "crea la contraseña de pruebas en `.env`, crea la base de datos en español, marca la empresa como española, instala el "
    "módulo con sus dependencias y carga los datos, la contabilidad, el pedido y el modelo 303.")
d.codigo('''# En la carpeta erp/ del repositorio
python3 instalar.py          # Windows: py instalar.py   o doble clic en instalar.bat

==> Fichero .env
==> Base de datos
==> Módulo GenteFit y módulos de la OCA
==> Datos: cargar_datos.py
    DATOS MAESTROS OK: socios=20 productos=10 sesion1=16 confirmadas, 2 en espera
==> Datos: contabilidad.py
    Pago único: PBNK1/2026/00001 508.2 -> ['paid', 'paid']
==> Datos: pedido.py
==> Arrancando Odoo
Listo. Abre http://localhost:8070''', "Instalación completa con un solo comando.")
d.tabla(["Carpeta o fichero", "Contenido"], [
    ["addons/gentefit_erp/", "Módulo propio: modelos, vistas, seguridad, informes y catálogos"],
    ["addons/oca/", "Los ocho módulos de la OCA usados, sin modificar, con su licencia (AGPL-3 y LGPL-3)"],
    ["scripts/", "Carga de datos, contabilidad, pedido, modelo 303, cierre de 2026 y pruebas"],
    ["docker-compose.yml", "Odoo 18 y PostgreSQL 16, en el puerto 8070 para no chocar con el Odoo del P4"],
    ["instalar.py / .sh / .bat", "Instalador para macOS, Linux y Windows"],
    ["video/", "Script que graba el vídeo de demostración en el navegador y genera los subtítulos"],
    ["herramientas/", "Generadores de esta memoria, de sus figuras y de las portadas"],
], anchos=[3000, 6638], pie="Contenido de la carpeta erp/ del repositorio.")
d.p("El puerto solo escucha en el propio ordenador (`127.0.0.1:8070`), porque es un entorno de desarrollo con contraseñas de "
    "prueba. En producción iría detrás de un proxy con HTTPS, con copias de seguridad diarias de PostgreSQL.")

# ------------------------------------------------------------------ 14
d.h1("14. Decisiones tomadas y alternativas descartadas")
d.tabla(["Decisión", "Alternativa descartada", "Por qué"], [
    ["Odoo 18 Community + OCA", "Prueba de Odoo Enterprise", "La prueba caduca, no se instala en Docker y rompería la integración del P4."],
    ["Módulo propio en código", "Campos y modelos creados desde la interfaz (Studio o modo desarrollador)", "Sin reglas de negocio, sin control de versiones y sin poder reinstalarlo."],
    ["Socio = contacto con campos extra", "Tabla de socios aparte", "Una tabla aparte no se podría facturar ni usar en ventas."],
    ["Lista de espera como estado de la reserva", "Tabla de lista de espera", "Dos tablas que sincronizar; mismo criterio que en el P1 y el P2."],
    ["Reglas en la base de datos", "Comprobaciones solo en la pantalla", "Se saltarían al importar datos o al usar scripts."],
    ["Roles en escalera con implied_ids", "Dar permisos sueltos a cada usuario", "Más difícil de mantener y fácil de dejar huecos."],
    ["Cierre con el módulo de la OCA", "Asientos de cierre escritos a mano", "El módulo calcula los saldos, comprueba que cuadran y permite anular y recalcular."],
    ["Bloqueo por fechas", "Cerrar periodo a periodo", "Odoo funciona así: la fecha de bloqueo es su forma de cerrar periodos."],
    ["Pedido de reposición desde la regla", "Pedir a ojo", "La regla usa el stock previsto y evita pedir dos veces lo mismo."],
    ["Instalador idempotente", "Instrucciones paso a paso", "Mismo resultado en cualquier ordenador; si ya está instalado, no duplica."],
    ["Datos de ejemplo inventados", "Datos de personas reales", "Protección de datos: nombres, DNI y correos son ficticios (dominios .example)."],
], anchos=[2700, 2900, 4038], pie="Decisiones principales y por qué.")

# ------------------------------------------------------------------ 15
d.h1("15. Conclusiones")
d.p("GenteFit ya tiene un ERP que cubre lo que pide el enunciado: su estructura propia (centros, salas, actividades, sesiones y "
    "reservas) con las mismas reglas que la aplicación .NET, usuarios con roles en escalera, clientes, proveedores y productos "
    "clasificados, una contabilidad española completa con ejercicios, cierres, reapertura e informes para la AEAT, y un circuito "
    "logístico probado en tres escenarios.")
d.p("Lo que más me ha enseñado este producto es que en un ERP casi todo ya existe y el trabajo está en **decidir qué se "
    "reutiliza y qué se construye**. Reutilizar los contactos para los socios o los módulos de la OCA para la contabilidad ha "
    "ahorrado mucho código; construir el módulo de sesiones era necesario porque es lo que hace única a la cooperativa.")
d.p("El siguiente paso natural es la primera mejora propuesta: que las reservas de la aplicación lleguen a Odoo con el mismo "
    "intercambio del Producto 4, para que los cinco productos formen un único sistema.")

# ------------------------------------------------------------------ anexos
d.salto()
d.h1("Anexo A. Usuarios de prueba")
d.p("Todos los usuarios comparten la contraseña de pruebas que el instalador guarda en `erp/.env` (variable `GENTEFIT_P5_PASSWORD`). "
    "No se escribe aquí a propósito.")
d.tabla(["Usuario (login)", "Persona", "Rol"], [
    ["direccion@gentefit.example", "Marta Soler", "Dirección + administración técnica"], ["contable@gentefit.example", "Andrea Ferrer", "Dirección"],
    ["encargado@gentefit.example", "Pau Gimeno", "Encargado de centro"], ["recepcion@gentefit.example", "Laura Vidal", "Recepción"],
    ["monitor1@gentefit.example", "Hugo Martí", "Monitor"], ["monitor2@gentefit.example", "Nerea Campos", "Monitor"],
], anchos=[3600, 2600, 3438], pie="Usuarios de prueba.")
d.h1("Anexo B. Correspondencia con el enunciado y la rúbrica")
d.tabla(["Punto del enunciado o criterio de la rúbrica", "Dónde está"], [
    ["1. Analizar la empresa y sus características", "Apartado 2"], ["2. Necesidades funcionales", "Apartado 3"],
    ["3. Plan de implantación con línea temporal e hitos", "Apartado 4"], ["4. Elementos de la base de datos", "Apartado 5"],
    ["A–E. Tablas, formularios, clientes y proveedores, categorías y productos", "Apartado 6"],
    ["F–J, L, M. Fiscalidad", "Apartado 8"], ["K. Informes (libro mayor, AEAT, cliente, listados, reposición)", "Apartado 9"],
    ["N. Tramitación de un pedido", "Apartado 10"],
    ["Rúbrica · Base de datos ERP", "Apartados 5 y 6.A (y mejoras en 12)"], ["Rúbrica · Formularios", "Apartado 6.B"],
    ["Rúbrica · Usuarios y roles", "Apartado 7"], ["Rúbrica · Informes", "Apartado 9"],
    ["Rúbrica · Ampliación y mejora", "Apartado 12"], ["Rúbrica · Operativa del ERP", "Apartados 8 y 11"],
    ["Rúbrica · Problema de logística", "Apartado 10 (tres escenarios)"],
], anchos=[6200, 3438], pie="Dónde se cubre cada punto.")
d.h1("Anexo C. Uso de herramientas de IA")
d.p("He usado un asistente de IA (Claude, de Anthropic) como apoyo para escribir parte de los scripts de carga de datos, el script "
    "que graba el vídeo de demostración y el primer borrador de esta memoria. Todo el código se ha ejecutado y comprobado contra "
    "Odoo (las pruebas del apartado 11 y las capturas son de esa ejecución), y las decisiones de diseño se han revisado y "
    "argumentado una a una.")
d.guardar(OUT / f"{NOMBRE}.docx")

# ================================================================== documento del vídeo
v = Documento(BASE, f"Argos Anton Panchón · ArgosDev · Producto 5: vídeo demostrativo", titulo_meta="Producto 5 · Vídeo demostrativo")
v.encabezado_simple("Producto 5 · Vídeo demostrativo", TITULO, ["FP.452 · Aula P59 · ArgosDev · Argos Anton Panchón",
                                                                 f"Consultora: Montserrat Mir Porcel · Entrega: {a.fecha}"])
v.p(f"**Enlace al vídeo:** [{a.video}]({a.video})")
v.p("El enlace tiene acceso restringido: solo pueden verlo las personas que lo tienen. El vídeo se ha grabado directamente "
    "en el navegador sobre el Odoo instalado con `instalar.py` y lleva subtítulos con la explicación de cada paso.")
v.h2("Contenido")
capitulos = []
if a.srt and Path(a.srt).exists():
    bloques = Path(a.srt).read_text(encoding="utf8").strip().split("\n\n")
    for b in bloques:
        l = b.split("\n")
        capitulos.append((l[1][3:8].lstrip("0") or "0:00", l[2]))
v.tabla(["Minuto", "Qué se ve"], [[m.replace(":", ":", 1), t] for m, t in capitulos] or [["—", "—"]], anchos=[1000, 8638], sz=15)
v.guardar(OUT / "producto5VideoDemo(P59)_AntonPanchon_Argos.docx")

# ================================================================== documento de enlaces
e = Documento(BASE, f"Argos Anton Panchón · ArgosDev · Producto 5: enlaces", titulo_meta="Producto 5 · Enlaces")
e.encabezado_simple("Producto 5 · Enlaces", TITULO, ["FP.452 · Aula P59 · ArgosDev · Argos Anton Panchón"])
e.tabla(["Qué", "Enlace", "Notas"], [
    ["Vídeo explicativo", f"[{a.video}]({a.video})", "Acceso restringido"],
    ["Código (carpeta erp/)", f"[{a.repo}]({a.repo})", "Módulo, scripts, instalador y generadores"],
    ["Web del proyecto (Google Sites)", f"[{a.sites}]({a.sites})", "Todas las entregas, de la 1 a la 5"],
], anchos=[2300, 4900, 2438])
e.guardar(OUT / "producto5Enlaces(P59)_AntonPanchon_Argos.docx")
print("documentos en", OUT)
