# 📗 Manual de usuario · Intercambio GenteFit ↔ Odoo

> Para el personal de administración de la cooperativa (administrador y encargados). No hace falta saber programar: todo se hace desde dos menús de consola o, si lo prefieres, desde una sola pantalla de la web.

**Contenido:** [Para qué sirve](#1-para-qué-sirve) · [Conceptos](#2-conceptos-básicos) · [Procesos de trabajo](#3-procesos-de-trabajo) · [Desde la web](#4-los-mismos-procesos-desde-la-web) · [Menú del intercambio](#5-referencia-del-menú-del-intercambio) · [Mensajes](#6-mensajes-y-qué-hacer) · [Preguntas frecuentes](#7-preguntas-frecuentes)

---

## 1. Para qué sirve

GenteFit gestiona los clientes, las actividades y las reservas en su propia aplicación, y lleva los contactos, el catálogo de servicios y la facturación en el ERP **Odoo**. El intercambio mantiene los dos sistemas al día sin teclear nada dos veces: lo que se da de alta en la aplicación llega a Odoo, y los clientes que se dan de alta en Odoo vuelven a la aplicación.

![Recorrido de los datos](img/recorrido_datos.png)

*La aplicación exporta un lote en XML, el intercambio lo carga en Odoo y, a la vuelta, genera un XML que la aplicación importa.*

## 2. Conceptos básicos

| Concepto | Qué significa |
|---|---|
| **Lote** | Cada exportación de la aplicación. Tiene un código con la fecha y la hora (`CLI-20261202-185058` para clientes, `ACT-…` para actividades) y queda registrado con su fecha, número de registros y usuario. |
| **Fichero XML** | El documento que viaja entre los dos sistemas. Se guarda en `xml/salida` (de la app a Odoo) o en `xml/entrada` (de Odoo a la app). |
| **Clave del intercambio** | El dato que identifica un registro en los dos sistemas: el **DNI** de cada cliente (en Odoo, el campo *Referencia*) y el **código** de cada actividad (`GF-ACT-0001`…, en Odoo, *Referencia interna*). |
| **Cargar** | Llevar un lote a Odoo. Lo que no existe se crea y lo que ya existe se actualiza: cargar dos veces el mismo lote **nunca duplica nada**. |
| **Traer** | Generar el fichero con los clientes de Odoo para importarlos en la aplicación. |

| Dato en la aplicación | Dónde aparece en Odoo |
|---|---|
| Cliente (DNI, nombre, apellidos, email, teléfono) | **Contactos**. Nombre como «Apellidos, Nombre» y el DNI en *Referencia* (pestaña *Ventas y compras*). |
| Cliente dado de baja | Contacto **archivado**: deja de salir en las listas, pero no se borra. |
| Actividad (nombre, tipo, intensidad, duración, descripción) | **Ventas › Productos**, como servicio que se puede vender. Los detalles van en la descripción de venta. |

## 3. Procesos de trabajo

Cada proceso dice quién lo hace, cuándo y los pasos, con las opciones exactas de cada menú.

### Proceso 1 · Pasar a Odoo los clientes nuevos

| Quién | Cuándo | Resultado |
|---|---|---|
| Administrador o encargado | Al final del día, o cuando haya altas, bajas o cambios de datos | Los clientes de la aplicación están en Odoo, listos para facturarles |

1. En la aplicación (Demo de consola), elige **5. Exportar clientes a XML**. Se crea el lote `CLI-…`.
2. Abre el menú del intercambio: en la carpeta `odoo/`, `./intercambio.sh` (o doble clic en `intercambio.bat` en Windows).
3. Elige **2. Cargar un lote en Odoo**. Sale la lista de lotes, del más reciente al más antiguo.
4. Escribe el número del lote de clientes, revisa el resumen («Vas a cargar 2 clientes…») y confirma con `s`.
5. Lee el resultado: cuántos se han creado, actualizado y descartado. Si hay descartados, el motivo sale debajo (ver [apartado 6](#6-mensajes-y-qué-hacer)).

![Carga de un lote de clientes](img/consola_cargar_lote.png)

| | |
|:-:|:-:|
| ![Contactos en Odoo](img/odoo_contactos.png) | ![Ficha de cliente](img/odoo_ficha_cliente.png) |
| Los clientes en Odoo › Contactos | El DNI queda en *Referencia* |

> 💡 **¿Y si me equivoco y lo cargo dos veces?** No pasa nada. El intercambio busca cada cliente por su DNI: si ya está en Odoo lo actualiza en vez de crearlo otra vez. En la segunda carga verás «0 creados, 2 actualizados».

### Proceso 2 · Publicar el catálogo de actividades en Odoo

| Quién | Cuándo | Resultado |
|---|---|---|
| Encargado | Cuando se crea, modifica o desactiva una actividad | Cada actividad es un servicio en Odoo, listo para venderse y facturarse |

1. En la aplicación, **8. Exportar actividades a XML**. Se crea el lote `ACT-…`.
2. En el menú del intercambio, **2** y el número del lote de actividades. Confirma con `s`.
3. En Odoo, abre **Ventas › Productos**: cada actividad sale con su código `GF-ACT-…` en *Referencia interna*.
4. El **precio** se pone en Odoo. El intercambio no lo envía, para no pisar el que haya fijado la cooperativa.

| | |
|:-:|:-:|
| ![Productos en Odoo](img/odoo_productos.png) | ![Ficha de actividad](img/odoo_ficha_actividad.png) |
| Las actividades en Ventas › Productos | Servicio vendible; tipo, intensidad y duración en la descripción |

### Proceso 3 · Traer a la aplicación los clientes dados de alta en Odoo

| Quién | Cuándo | Resultado |
|---|---|---|
| Administrador | Cuando en Odoo se ha dado de alta algún cliente (por ejemplo, desde el área comercial) | Esos clientes pueden reservar clases en la aplicación |

1. En Odoo, comprueba que el contacto es una persona, tiene email y tiene el **DNI en Referencia**. Sin DNI no se trae, porque la aplicación lo necesita.
2. En el menú del intercambio, **3. Traer los clientes de Odoo a la app**. Se genera `xml/entrada/clientes_odoo.xml`.
3. En la aplicación, **6. Importar clientes desde XML** y el fichero `clientes_odoo.xml`.
4. La aplicación da de alta los clientes nuevos y descarta, indicando la línea, los que ya tenía (mismo DNI) o los que tienen algún dato incorrecto.

![Traer clientes de Odoo](img/consola_traer_clientes.png)

> ⚠️ **Avisos al traer clientes.** Si dos contactos de Odoo tienen el mismo DNI, no se trae ninguno y se avisa para que lo corrijáis en Odoo. Si un contacto tiene email pero no DNI, también se avisa: seguramente es un cliente a medio dar de alta.

### Proceso 4 · Dar de baja a un cliente

La baja se hace siempre en la aplicación (**2. Baja de cliente**). En el siguiente intercambio de clientes (proceso 1), ese contacto queda **archivado** en Odoo: no sale en las listas, pero conserva su historial y sus facturas. Para verlo, en Contactos usa el filtro *Archivado*.

### Proceso 5 · Revisar el historial de intercambios

Cada exportación queda registrada. En la aplicación, **9. Ver lotes de intercambio** muestra el código, el tipo, la fecha, el número de registros, el usuario y el fichero. En el menú del intercambio, la opción **1** muestra los ficheros disponibles para cargar.

![Historial de lotes](img/consola_lotes_app.png)

## 4. Los mismos procesos desde la web

Si prefieres no usar la consola, todo lo anterior se hace también desde la web. Entra con tu usuario de administrador o de encargado y abre **Intercambio con Odoo** en el menú de la izquierda. Arriba ves si la web está conectada con Odoo y, debajo, los cuatro pasos numerados y los últimos lotes.

![Pantalla Intercambio con Odoo](intercambio-odoo/img/web/02_intercambio_inicio.png)

**Pasar a Odoo los clientes o las actividades (procesos 1 y 2)**

1. Pulsa **Exportar clientes** (o **Exportar actividades**). Arriba sale en verde el lote creado.
2. En **Lotes exportados**, busca ese lote y pulsa **Cargar en Odoo**.
3. Revisa el resumen (lote, tipo, número de registros y fichero) y pulsa **Sí, cargar en Odoo**.
4. Lee el resultado: creados, actualizados y descartados, con el motivo de cada descarte.

![Confirmación antes de cargar](intercambio-odoo/img/web/06_confirmar_carga_clientes.png)

**Traer a la aplicación los clientes de Odoo (proceso 3)**

1. Pulsa **Traer clientes de Odoo**. Se genera `xml/entrada/clientes_odoo.xml` y se avisa de los contactos sin DNI o con el DNI repetido.
2. En el paso 4 ya aparece elegido `clientes_odoo.xml`. Pulsa **Importar clientes**.
3. La web te dice cuántos ha importado y cuáles ha descartado, con su línea en el fichero.

![Importación en la aplicación](intercambio-odoo/img/web/11_importar_clientes.png)

**Conexión con Odoo.** *Probar la conexión* comprueba que Odoo responde. *Parámetros de conexión* permite cambiar la URL, la base de datos, el usuario y la clave API; al guardar se prueba la conexión. La clave guardada no se enseña nunca: si dejas el campo vacío, se mantiene la que había.

## 5. Referencia del menú del intercambio

![Menú del intercambio](img/consola_menu.png)

| Opción | Qué hace |
|---|---|
| **1.** Ver los lotes exportados | Lista los ficheros de `xml/salida` con su lote, tipo, fecha y número de registros. Si un fichero está dañado, lo indica. |
| **2.** Cargar un lote en Odoo | Pide el número del lote, enseña un resumen, pide confirmación y lo carga. Crea, actualiza o descarta cada registro. |
| **3.** Traer los clientes de Odoo | Genera `xml/entrada/clientes_odoo.xml` para importarlo en la aplicación. |
| **4.** Parámetros de conexión | Muestra y permite cambiar la URL, la base de datos, el usuario y la clave API. Se guardan en `odoo/.env` y se prueba la conexión. |
| **5.** Probar la conexión | Comprueba que Odoo responde y que las credenciales son correctas. |
| **0.** Salir | Cierra el menú. |

![Parámetros de conexión](img/consola_parametros.png)

## 6. Mensajes y qué hacer

El intercambio está preparado para los errores más habituales: nunca se queda a medias ni se cierra sin explicar el motivo.

![Odoo apagado](img/consola_odoo_apagado.png)

| Mensaje | Qué significa y qué hacer |
|---|---|
| *No se puede conectar con Odoo… ¿Está arrancado?* | Odoo está apagado o no se llega a él. Arráncalo (`docker compose start` en `odoo/`) o revisa la URL en la opción 4. |
| *Usuario o clave API incorrectos* | La clave ha caducado o se ha borrado. Vuelve a ejecutar el instalador, que genera una nueva. |
| *No hay ficheros en xml/salida* | Todavía no se ha exportado nada. Exporta desde la aplicación (opciones 5 u 8). |
| *el XML está mal formado; no se importa nada* | El fichero está dañado o incompleto. Vuelve a exportarlo. |
| *contiene construcciones peligrosas y se rechaza* | El fichero no lo ha generado la aplicación y podría ser un ataque (XXE). No se procesa. |
| *Descartado. Cliente N: faltan campos obligatorios* | A ese registro le falta DNI, nombre, apellidos o email. Se cargan los demás; corrígelo en la aplicación y vuelve a exportar. |
| *Descartado. … está repetido en el fichero* | El mismo DNI o código sale dos veces. Se carga solo la primera. |
| *Descartado. … Odoo lo ha rechazado* | Odoo no acepta algún valor de ese registro. El motivo sale a continuación. |
| *DNI … repetido en Odoo* | Dos contactos de Odoo tienen el mismo DNI. Corrige uno y vuelve a traer los clientes. |
| *Fichero no válido* (web) | Se ha pedido importar un fichero que no está en la lista. Elige uno del desplegable del paso 4. |

## 7. Preguntas frecuentes

| Pregunta | Respuesta |
|---|---|
| ¿Se borra algo en Odoo al cargar un lote? | No. El intercambio solo crea y actualiza. Las bajas archivan el contacto, no lo borran. |
| ¿Puedo elegir qué lote cargar? | Sí, se puede elegir cualquiera de la lista, no solo el último. |
| ¿Y si cambio un dato del cliente en Odoo? | En la siguiente carga desde la aplicación se sobrescribe con el dato de la aplicación, que es la que manda en los datos de los clientes. |
| ¿Se pasan las reservas? | Todavía no. Es la siguiente mejora prevista. |
| ¿Lo puedo hacer todo desde la web? | Sí. La pantalla *Intercambio con Odoo* hace lo mismo que los dos menús. Solo la ven el administrador y los encargados. |
| ¿Dónde están las credenciales? | En `odoo/.env`, solo en el ordenador donde se ha instalado. No se suben al repositorio. |
