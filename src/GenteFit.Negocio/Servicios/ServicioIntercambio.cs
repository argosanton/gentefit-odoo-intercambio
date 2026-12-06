using System.Xml;
using System.Xml.Linq;
using GenteFit.Datos;
using Microsoft.EntityFrameworkCore;

namespace GenteFit.Negocio.Servicios;

/// <summary>
/// Exporta datos de GenteFit a XML para intercambiarlos con el ERP (Odoo).
/// Cada exportación genera un fichero con un código único y queda registrada en la tabla
/// lote_intercambio: qué se exportó, cuándo, cuántos registros, en qué fichero y quién lo hizo.
/// Los scripts de Python de la carpeta odoo/ leen estos ficheros y los pasan a Odoo.
/// </summary>
public class ServicioIntercambio
{
    private readonly GenteFitContext _context;

    public ServicioIntercambio(GenteFitContext context)
    {
        _context = context;
    }

    /// <summary>Exporta todos los clientes a salida/clientes_CLI-aaaammdd-hhmmss.xml.</summary>
    public LoteIntercambio ExportarClientes(string carpetaSalida, int idUsuario)
    {
        var clientes = _context.Clientes.AsNoTracking().OrderBy(c => c.Id).ToList();

        // XDocument escapa solo los caracteres especiales (&, <, >...): acentos y apóstrofes se guardan tal cual.
        var raiz = new XElement("clientes",
            clientes.Select(c => new XElement("cliente",
                new XAttribute("dni", c.Dni),
                new XElement("nombre", c.Nombre),
                new XElement("apellidos", c.Apellidos),
                new XElement("email", c.Email),
                c.Telefono is null ? null : new XElement("telefono", c.Telefono),
                new XElement("fechaAlta", c.FechaAlta.ToString("yyyy-MM-dd")),
                c.FechaBaja is null ? null : new XElement("fechaBaja", c.FechaBaja.Value.ToString("yyyy-MM-dd")),
                new XElement("activo", c.Activo))));

        DateTime desde = clientes.Count > 0 ? clientes.Min(c => c.FechaAlta) : DateTime.Today;
        return GuardarLote(TipoLote.CLIENTES, "CLI", "clientes", raiz, clientes.Count, desde, carpetaSalida, idUsuario);
    }

    /// <summary>Exporta todas las actividades a salida/actividades_ACT-aaaammdd-hhmmss.xml.</summary>
    public LoteIntercambio ExportarActividades(string carpetaSalida, int idUsuario)
    {
        var actividades = _context.Actividades.AsNoTracking().OrderBy(a => a.Id).ToList();

        var raiz = new XElement("actividades",
            actividades.Select(a => new XElement("actividad",
                new XAttribute("codigo", CodigoActividad(a.Id)),
                new XElement("nombre", a.Nombre),
                new XElement("tipo", a.Tipo),
                new XElement("intensidad", a.Intensidad),
                new XElement("duracionMinutos", a.DuracionMinutos),
                a.Descripcion is null ? null : new XElement("descripcion", a.Descripcion),
                new XElement("activa", a.Activa))));

        return GuardarLote(TipoLote.ACTIVIDADES, "ACT", "actividades", raiz, actividades.Count,
            DateTime.Today, carpetaSalida, idUsuario);
    }

    /// <summary>Código estable de una actividad en el intercambio. En Odoo se guarda como referencia interna del producto.</summary>
    public static string CodigoActividad(int id) => $"GF-ACT-{id:D4}";

    /// <summary>Últimos lotes generados, del más reciente al más antiguo.</summary>
    public List<LoteIntercambio> UltimosLotes(int cuantos = 10) =>
        _context.Lotes.AsNoTracking()
            .Include(l => l.Usuario)
            .OrderByDescending(l => l.FechaGeneracion)
            .Take(cuantos)
            .ToList();

    /// <summary>
    /// Usuario que firma los lotes cuando no hay sesión iniciada (por ejemplo, desde la Demo de consola):
    /// el primer administrador o encargado activo.
    /// </summary>
    public int IdUsuarioResponsable()
    {
        var usuario = _context.Usuarios.AsNoTracking()
            .Where(u => u.Activo && (u.Rol == Rol.ADMINISTRADOR || u.Rol == Rol.ENCARGADO))
            .OrderBy(u => u.Rol).ThenBy(u => u.Id)
            .FirstOrDefault();

        return usuario?.Id ?? throw new GenteFitException("X-05",
            "No hay ningún administrador ni encargado activo para registrar el lote. " +
            "Arranca antes la web una vez: crea el administrador inicial.");
    }

    /// <summary>
    /// Importa los clientes de un fichero XML con el formato de xml/entrada/clientes.xml
    /// (el mismo que genera odoo/odoo_a_app.py a partir de los contactos de Odoo).
    /// Si el fichero no se puede leer (no existe, está mal formado, tiene una DTD...) no se importa nada
    /// y se lanza un error X-01, X-02 o X-03. Si un cliente tiene datos incorrectos o su DNI ya existe,
    /// se descarta indicando su línea y se importan los demás.
    /// </summary>
    public ResultadoImportacion ImportarClientes(string ruta)
    {
        XDocument doc = CargarXml(ruta);
        if (doc.Root is null || doc.Root.Name != "clientes")
            throw new GenteFitException("X-03", $"El fichero no tiene el formato esperado: la raíz es <{doc.Root?.Name}> y debería ser <clientes>.");

        var resultado = new ResultadoImportacion(Path.GetFileName(ruta));
        var dnisDelFichero = new HashSet<string>();

        foreach (var x in doc.Root.Elements("cliente"))
        {
            resultado.Total++;
            int linea = ((IXmlLineInfo)x).LineNumber;
            string? dni = ((string?)x.Attribute("dni"))?.Trim().ToUpperInvariant();
            string? nombre = ((string?)x.Element("nombre"))?.Trim();
            string? apellidos = ((string?)x.Element("apellidos"))?.Trim();
            string? email = ((string?)x.Element("email"))?.Trim();
            string? telefono = ((string?)x.Element("telefono"))?.Trim();

            // Se usan las mismas validaciones que en el alta
            string? error = ValidacionCliente.Comprobar("dni", dni, ValidacionCliente.Dni)
                ?? ValidacionCliente.Comprobar("nombre", nombre, t => ValidacionCliente.Texto(t, 60))
                ?? ValidacionCliente.Comprobar("apellidos", apellidos, t => ValidacionCliente.Texto(t, 100))
                ?? ValidacionCliente.Comprobar("email", email, ValidacionCliente.Email)
                ?? ValidacionCliente.Comprobar("telefono", telefono, ValidacionCliente.Telefono, obligatorio: false);
            if (error is null && !dnisDelFichero.Add(dni!))
                error = $"el DNI {dni} está repetido en el fichero.";
            if (error is null && _context.Clientes.Any(c => c.Dni == dni))
                error = $"ya existe un cliente con el DNI {dni}.";

            if (error is not null)
            {
                resultado.Descartados.Add($"Línea {linea}: {error}");
                continue;
            }

            try
            {
                _context.Clientes.Add(new Cliente
                {
                    Dni = dni!, Nombre = nombre!, Apellidos = apellidos!, Email = email!, Telefono = telefono,
                    FechaAlta = DateTime.Today, Activo = true
                });
                _context.SaveChanges();
                resultado.Importados.Add($"{nombre} {apellidos} ({dni})");
            }
            catch (GenteFitException ex)
            {
                // Por ejemplo, un email que ya tiene otro cliente (E-04): se descarta solo este cliente
                _context.ChangeTracker.Clear();
                resultado.Descartados.Add($"Línea {linea}: [{ex.Codigo}] {ex.Message}");
            }
        }
        return resultado;
    }

    /// <summary>Ficheros XML de una carpeta (por ejemplo xml/entrada), ordenados por nombre.</summary>
    public static List<string> FicherosXml(string carpeta) =>
        Directory.Exists(carpeta)
            ? Directory.GetFiles(carpeta, "*.xml").Select(f => Path.GetFileName(f)!).Order().ToList()
            : [];

    /// <summary>
    /// Carpeta xml/ del proyecto: se busca subiendo desde la carpeta indicada (o la del programa),
    /// para que funcione igual con dotnet run, con Visual Studio, desde la web o desde la consola.
    /// </summary>
    public static string CarpetaXml(string? desde = null)
    {
        var carpeta = new DirectoryInfo(desde ?? AppContext.BaseDirectory);
        while (carpeta != null && !Directory.Exists(Path.Combine(carpeta.FullName, "xml")))
            carpeta = carpeta.Parent;
        return Path.Combine(carpeta?.FullName ?? AppContext.BaseDirectory, "xml");
    }

    // Abre el XML. Los errores que impiden leer el fichero entero se convierten en errores de GenteFit.
    private static XDocument CargarXml(string ruta)
    {
        try
        {
            // DtdProcessing.Prohibit: protege contra ataques XXE (entidades externas)
            var ajustes = new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit };
            using var lector = XmlReader.Create(ruta, ajustes);
            return XDocument.Load(lector, LoadOptions.SetLineInfo);
        }
        catch (Exception ex) when (ex is FileNotFoundException or DirectoryNotFoundException)
        {
            throw new GenteFitException("X-01", $"La fuente XML no está disponible: no existe el fichero {Path.GetFileName(ruta)}.");
        }
        catch (UnauthorizedAccessException)
        {
            throw new GenteFitException("X-01", $"La fuente XML no está disponible: no hay permiso para leer {Path.GetFileName(ruta)}.");
        }
        catch (IOException ex)
        {
            throw new GenteFitException("X-01", $"La fuente XML no está disponible: {ex.Message}");
        }
        catch (XmlException ex)
        {
            throw new GenteFitException("X-02", $"El XML está mal formado (línea {ex.LineNumber}, posición {ex.LinePosition}): {ex.Message}");
        }
    }

    // Escribe el XML y registra el lote. Si no se puede registrar el lote, se borra el fichero
    // para que nunca quede un XML exportado sin su registro (y al revés).
    private LoteIntercambio GuardarLote(TipoLote tipo, string prefijo, string nombre, XElement raiz,
        int numRegistros, DateTime desde, string carpetaSalida, int idUsuario)
    {
        DateTime ahora = DateTime.Now;
        string codigo = $"{prefijo}-{ahora:yyyyMMdd-HHmmss}";
        raiz.ReplaceAttributes(
            new XAttribute("lote", codigo),
            new XAttribute("exportado", ahora.ToString("s")),
            new XAttribute("total", numRegistros));

        string fichero = $"{nombre}_{codigo}.xml";
        string ruta = Path.Combine(carpetaSalida, fichero);
        try
        {
            Directory.CreateDirectory(carpetaSalida);
            new XDocument(new XDeclaration("1.0", "utf-8", null), raiz).Save(ruta);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            throw new GenteFitException("X-04", $"No se puede escribir el fichero {ruta}: {ex.Message}", ex);
        }

        var lote = new LoteIntercambio
        {
            Codigo = codigo,
            Tipo = tipo,
            FechaDesde = desde.Date,
            FechaHasta = ahora.Date,
            FechaGeneracion = ahora,
            // Ruta relativa a la carpeta xml/ (cabe de sobra en los 260 caracteres de la columna)
            RutaFichero = Path.Combine(Path.GetFileName(Path.TrimEndingDirectorySeparator(carpetaSalida)), fichero),
            NumRegistros = numRegistros,
            IdUsuario = idUsuario
        };

        _context.Lotes.Add(lote);
        try
        {
            _context.SaveChanges();
        }
        catch
        {
            _context.Entry(lote).State = EntityState.Detached;
            File.Delete(ruta);
            throw;
        }
        return lote;
    }
}

/// <summary>Resultado de importar clientes desde un XML: lo muestran la Demo de consola y la web.</summary>
public class ResultadoImportacion(string fichero)
{
    public string Fichero { get; } = fichero;
    public int Total { get; set; }
    public List<string> Importados { get; } = [];
    public List<string> Descartados { get; } = [];
}
