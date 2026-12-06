using GenteFit.Datos;
using GenteFit.Negocio.Servicios;
using Microsoft.EntityFrameworkCore;
using System.Text.RegularExpressions;
using System.Xml;
using System.Xml.Linq;

namespace GenteFit.Demo
{
    internal class Program
    {
        static void Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            using var context = new GenteFitContext();

            while (true)
            {
                MostrarMenu();
                var opcion = Console.ReadLine();

                // He agregado un bloque try-catch para capturar errores de GenteFit y otros errores inesperados, para que no se cierre el programa
                try
                {
                    switch (opcion)
                    {
                        case "1": Alta(context); break;
                        case "2": Baja(context); break;
                        case "3": Consulta(context); break;
                        case "4": Modificacion(context); break;
                        case "5": ExportarClientes(context); break;
                        case "6": ImportarXml(context); break;
                        case "7": ProbarErroresBaseDatos(context); break;
                        case "8": ExportarActividades(context); break;
                        case "9": VerLotes(context); break;
                        case "0": return;
                        default: MostrarError("Opción no válida."); break;
                    }
                }
                catch (GenteFitException ex)
                {
                    // Error de GenteFit: se muestra con su código y el programa
                    MostrarError($"[{ex.Codigo}] {ex.Message}");
                    context.ChangeTracker.Clear(); // Descartar cambios pendientes
                }
                catch (OperationCanceledException)
                {
                    // Se ha escrito 0 en un campo: se vuelve al menú sin guardar nada
                    Console.WriteLine("Operación cancelada.");
                    context.ChangeTracker.Clear();
                }
                catch (Exception ex)
                {
                    // Cualquier otro error inesperado: tampoco cierra el programa
                    MostrarError($"[ERROR] {ex.Message}");
                    context.ChangeTracker.Clear(); // Descartar cambios pendientes
                }

                Console.Write("\nPulsa Intro para volver al menú...");
                Console.ReadLine();
            }
        }

        // Cada campo se valida al escribirlo: si está mal, se explica el error y se vuelve a pedir.
        // El DNI o el email repetidos no se pueden comprobar aquí: los rechaza la base de datos (E-04).
        static void Alta(GenteFitContext context)
        {
            Console.WriteLine("Los campos marcados con * son obligatorios. Escribe 0 para cancelar.");
            var cliente = new Cliente
            {
                Dni = Pedir("DNI", true, ValidarDni)!.ToUpperInvariant(),
                Nombre = Pedir("Nombre", true, t => ValidarTexto(t, 60))!,
                Apellidos = Pedir("Apellidos", true, t => ValidarTexto(t, 100))!,
                Email = Pedir("Email", true, ValidarEmail)!,
                Telefono = Pedir("Teléfono", false, ValidarTelefono)
            };

            var repositorio = new RepositorioEF<Cliente>(context);
            repositorio.Anyadir(cliente);
            context.SaveChanges();
            MostrarExito($"Cliente añadido con id {cliente.Id}.");
        }


        /*
             Aquí he cambiado toda la función de baja. Explico: El cliente no se elimina, se da de baja, por lo tanto se queda en la tabla con el campo de fecha de baja.
             Qué hace?: Pone FechaBaja = hoy y Activo = false, UPDATE (la fila se queda, no se elimina).
             Regla error, la E-03 del catálogo de errores; No deja dar de baja a un cliente con reservas activas.
        */
        static void Baja(GenteFitContext context)
        {
            Console.Write("Id del cliente a dar de baja: ");
            if (!int.TryParse(Console.ReadLine(), out var id)) { MostrarError("El id tiene que ser un número."); return; }

            var repositorio = new RepositorioEF<Cliente>(context);
            var cliente = repositorio.ObtenerPorId(id);
            if (cliente == null) { MostrarError($"No existe ningún cliente con id {id}."); return; }
            if (!cliente.Activo) { MostrarError($"El cliente con id {id} ya está dado de baja."); return; }

            // E-03: No deja dar de baja a un cliente con reservas activas.
            bool tieneReservasActivas = context.Reservas.Any(r => r.IdCliente == id && r.Estado != EstadoReserva.CANCELADA);
            if (tieneReservasActivas)
                throw new ClienteConReservasException($"No se puede dar de baja: el cliente {cliente.Nombre} con id {id} tiene reservas activas.");

            // Baja lógica: el cliente no se borra, se marca con la fecha de baja y activo = false
            cliente.FechaBaja = DateTime.Today;
            cliente.Activo = false;
            repositorio.Actualizar(cliente);
            context.SaveChanges();
            MostrarExito($"Cliente {cliente.Nombre} {cliente.Apellidos} dado de baja el {cliente.FechaBaja:dd/MM/yyyy}.");
        }

        static void Consulta(GenteFitContext context)
        {
            var repositorio = new RepositorioEF<Cliente>(context);
            var clientes = repositorio.Listar();
            if (clientes.Count == 0) { Console.WriteLine("No hay clientes."); return; }

            foreach (var c in clientes)
            {
                string estado = c.Activo ? "activo" : $"de baja desde {c.FechaBaja:dd/MM/yyyy}";
                Console.WriteLine($"{c.Id} - {c.Dni} - {c.Nombre} {c.Apellidos} - {c.Telefono} - {c.Email} - {estado}");
            }

            int activos = repositorio.Listar(c => c.Activo).Count;
            Console.WriteLine($"Clientes activos: {activos} de {clientes.Count}.");
        }

        static void Modificacion(GenteFitContext context)
        {
            Console.Write("Id del cliente a modificar: ");
            if (!int.TryParse(Console.ReadLine(), out var id)) { MostrarError("El id tiene que ser un número."); return; }

            var repositorio = new RepositorioEF<Cliente>(context);
            var cliente = repositorio.ObtenerPorId(id);
            if (cliente == null) { MostrarError($"No existe ningún cliente con id {id}."); return; }

            Console.WriteLine("Deja un campo vacío para no cambiarlo. Escribe 0 para cancelar.");
            cliente.Dni = Pedir("DNI", true, ValidarDni, cliente.Dni)!.ToUpperInvariant();
            cliente.Nombre = Pedir("Nombre", true, t => ValidarTexto(t, 60), cliente.Nombre)!;
            cliente.Apellidos = Pedir("Apellidos", true, t => ValidarTexto(t, 100), cliente.Apellidos)!;
            cliente.Email = Pedir("Email", true, ValidarEmail, cliente.Email)!;
            cliente.Telefono = Pedir("Teléfono", false, ValidarTelefono, cliente.Telefono);

            repositorio.Actualizar(cliente);
            context.SaveChanges();
            MostrarExito($"Cliente {cliente.Nombre} {cliente.Apellidos} (id {cliente.Id}) modificado.");
        }

        // La exportación la hace ServicioIntercambio (capa de negocio), que genera
        // xml/salida/clientes_<lote>.xml y registra el lote en la tabla lote_intercambio.
        // Después, odoo/app_a_odoo.py pasa ese fichero a Odoo.
        static void ExportarClientes(GenteFitContext context)
        {
            var servicio = new ServicioIntercambio(context);
            var lote = servicio.ExportarClientes(Path.Combine(CarpetaXml(), "salida"), servicio.IdUsuarioResponsable());
            MostrarExito($"Lote {lote.Codigo}: exportados {lote.NumRegistros} clientes a xml/{lote.RutaFichero}");
        }

        static void ExportarActividades(GenteFitContext context)
        {
            var servicio = new ServicioIntercambio(context);
            var lote = servicio.ExportarActividades(Path.Combine(CarpetaXml(), "salida"), servicio.IdUsuarioResponsable());
            MostrarExito($"Lote {lote.Codigo}: exportadas {lote.NumRegistros} actividades a xml/{lote.RutaFichero}");
        }

        // Muestra los últimos lotes de intercambio registrados
        static void VerLotes(GenteFitContext context)
        {
            var lotes = new ServicioIntercambio(context).UltimosLotes();
            if (lotes.Count == 0)
            {
                Console.WriteLine("Todavía no hay ningún lote de intercambio.");
                return;
            }
            Console.WriteLine($"{"Código",-20} {"Tipo",-12} {"Generado",-17} {"Reg.",5}  {"Usuario",-12} Fichero");
            foreach (var l in lotes)
                Console.WriteLine($"{l.Codigo,-20} {l.Tipo,-12} {l.FechaGeneracion:dd/MM/yyyy HH:mm} {l.NumRegistros,5}  {l.Usuario.NombreUsuario,-12} xml/{l.RutaFichero}");
        }

        // Importa clientes de un fichero de xml/entrada. La lógica está en ServicioIntercambio
        // (capa de negocio), la misma que usa la web en «Intercambio con Odoo».
        // Si el fichero no se puede leer (no existe, está mal formado...), se avisa y no se importa nada.
        // Si un cliente tiene datos incorrectos, se descarta indicando su línea y se importan los demás.
        static void ImportarXml(GenteFitContext context)
        {
            string carpeta = Path.Combine(CarpetaXml(), "entrada");
            Console.WriteLine($"Ficheros en {carpeta}:");
            foreach (var f in ServicioIntercambio.FicherosXml(carpeta))
                Console.WriteLine($"  - {f}");

            Console.Write("Fichero a importar (Intro = clientes.xml): ");
            string fichero = Console.ReadLine()?.Trim() ?? "";
            if (fichero == "") fichero = "clientes.xml";
            if (!fichero.EndsWith(".xml", StringComparison.OrdinalIgnoreCase)) fichero += ".xml";

            var resultado = new ServicioIntercambio(context).ImportarClientes(Path.Combine(carpeta, fichero));
            MostrarExito($"Importados {resultado.Importados.Count} de {resultado.Total} clientes desde {fichero}.");
            foreach (var d in resultado.Descartados)
                MostrarError($"  Descartado. {d}");
        }

        // Carpeta xml/ del repositorio (se busca subiendo desde la carpeta del programa)
        static string CarpetaXml() => ServicioIntercambio.CarpetaXml();

        // Guarda a propósito datos incorrectos sin validarlos, para enseñar cómo reacciona la base de datos.
        // Ningún dato se queda guardado: todas las pruebas fallan y se descartan.
        static void ProbarErroresBaseDatos(GenteFitContext context)
        {
            Console.WriteLine("Se intenta guardar cada dato incorrecto directamente en la base de datos:");

            Probar(context, "Cliente sin apellidos (campo obligatorio)", () =>
                context.Clientes.Add(new Cliente { Dni = "00000001R", Nombre = "Prueba", Apellidos = null!, Email = "prueba1@gentefit.test" }));

            Probar(context, "DNI de más de 9 caracteres", () =>
                context.Clientes.Add(new Cliente { Dni = "1234567890123", Nombre = "Prueba", Apellidos = "Larga", Email = "prueba2@gentefit.test" }));

            var existente = context.Clientes.AsNoTracking().FirstOrDefault();
            if (existente != null)
                Probar(context, $"DNI repetido ({existente.Dni})", () =>
                    context.Clientes.Add(new Cliente { Dni = existente.Dni, Nombre = "Prueba", Apellidos = "Repetida", Email = "prueba3@gentefit.test" }));

            Probar(context, "Reserva de una sesión que no existe (id 9999)", () =>
                context.Reservas.Add(new Reserva { IdSesion = 9999, IdCliente = existente?.Id ?? 1, FechaSolicitud = DateTime.Now, Estado = EstadoReserva.CONFIRMADA }));

            Probar(context, "Sala con aforo 0", () =>
                context.Salas.Add(new Sala { Nombre = "Sala de prueba", Aforo = 0 }));

            Probar(context, "Borrar una actividad que tiene sesiones", () =>
                context.Actividades.Remove(context.Actividades.First(a => a.Sesiones.Any())));
        }

        // Ejecuta una prueba: si la base de datos la rechaza, muestra el error traducido
        static void Probar(GenteFitContext context, string descripcion, Action preparar)
        {
            Console.Write($"- {descripcion}: ");
            try
            {
                preparar();
                context.SaveChanges();
                MostrarExito("se ha guardado (no debería).");
            }
            catch (GenteFitException ex)
            {
                MostrarError($"[{ex.Codigo}] {ex.Message}");
            }
            finally
            {
                context.ChangeTracker.Clear();
            }
        }

        // Pide un dato y lo repite hasta que sea válido.
        // Si se pasa el valor actual (al modificar), dejarlo vacío conserva ese valor.
        static string? Pedir(string etiqueta, bool obligatorio, Func<string, string?> validar, string? actual = null)
        {
            string pista = actual is not null ? $" ({actual})" : obligatorio ? " *" : " (opcional)";
            while (true)
            {
                Console.Write($"{etiqueta}{pista}: ");
                string? valor = Console.ReadLine()?.Trim();
                if (valor == "0")
                    throw new OperationCanceledException();

                if (string.IsNullOrEmpty(valor))
                {
                    if (actual is not null) return actual;
                    if (!obligatorio) return null;
                    MostrarError($"El campo {etiqueta} es obligatorio.");
                    continue;
                }

                string? error = validar(valor);
                if (error is null) return valor;
                MostrarError(error);
            }
        }

        // Las validaciones devuelven el mensaje de error, o null si el dato es correcto

        static string? ValidarDni(string dni) => ValidacionCliente.Dni(dni);
        static string? ValidarTexto(string texto, int maximo) => ValidacionCliente.Texto(texto, maximo);
        static string? ValidarEmail(string email) => ValidacionCliente.Email(email);
        static string? ValidarTelefono(string telefono) => ValidacionCliente.Telefono(telefono);

        // Nueva funcion para mostrar errores en rojo, para que se vea mejor en la consola
        static void MostrarError(string mensaje)
        {
            Console.ForegroundColor = ConsoleColor.Red;
            Console.WriteLine(mensaje);
            Console.ResetColor();
        }

        // Nueva funcion para mostrar mensajes en verde, para que se vea mejor en la consola
        static void MostrarExito(String mensaje)
        {
            Console.ForegroundColor = ConsoleColor.Green;
            Console.WriteLine(mensaje);
            Console.ResetColor();
        }

        // Dibuja el menú: limpia la pantalla, el título en un recuadro y las opciones agrupadas por secciones
        static void MostrarMenu()
        {
            const int ancho = 42;
            string titulo = "GENTEFIT · Gestión de clientes";
            int izquierda = (ancho - titulo.Length) / 2;

            Console.Clear();
            Escribir("╔" + new string('═', ancho) + "╗", ConsoleColor.Cyan);
            Escribir("║" + new string(' ', izquierda) + titulo.PadRight(ancho - izquierda) + "║", ConsoleColor.Cyan);
            Escribir("╚" + new string('═', ancho) + "╝", ConsoleColor.Cyan);
            Console.WriteLine();
            Escribir(" CLIENTES", ConsoleColor.Yellow);
            Console.WriteLine("   1. Alta de cliente");
            Console.WriteLine("   2. Baja de cliente");
            Console.WriteLine("   3. Consulta de clientes");
            Console.WriteLine("   4. Modificación de cliente");
            Console.WriteLine();
            Escribir(" INTERCAMBIO XML", ConsoleColor.Yellow);
            Console.WriteLine("   5. Exportar clientes a XML");
            Console.WriteLine("   6. Importar clientes desde XML");
            Console.WriteLine("   8. Exportar actividades a XML");
            Console.WriteLine("   9. Ver lotes de intercambio");
            Console.WriteLine();
            Escribir(" PRUEBAS", ConsoleColor.Yellow);
            Console.WriteLine("   7. Probar errores de la base de datos");
            Console.WriteLine();
            Console.WriteLine("   0. Salir");
            Console.WriteLine();
            Console.Write("Elige una opción: ");
        }

        // Escribe una línea en el color indicado y vuelve al color normal
        static void Escribir(string texto, ConsoleColor color)
        {
            Console.ForegroundColor = color;
            Console.WriteLine(texto);
            Console.ResetColor();
        }
    }
}