using System.Security.Claims;
using System.Text.Json;
using GenteFit.Datos;
using GenteFit.Negocio.Servicios;
using GenteFit.Web.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace GenteFit.Web.Controllers;

/// <summary>
/// Intercambio de datos con Odoo desde la web. Hace lo mismo que la Demo de consola
/// (opciones 5, 6, 8 y 9) y que el menú odoo/intercambio.py (opciones 1 a 5), en una sola pantalla:
/// exportar lotes, cargarlos en Odoo, traer los clientes de Odoo e importarlos en la aplicación.
/// La lógica no está aquí: la exportación y la importación las hace ServicioIntercambio (capa de negocio)
/// y la parte de Odoo, los scripts de Python a través de ServicioPuenteOdoo.
/// </summary>
[Authorize(Roles = "ADMINISTRADOR,ENCARGADO")]
public class IntercambioController : Controller
{
    private readonly ServicioIntercambio _intercambio;
    private readonly ServicioPuenteOdoo _odoo;
    private readonly string _carpetaXml;

    public IntercambioController(ServicioIntercambio intercambio, ServicioPuenteOdoo odoo, IWebHostEnvironment entorno)
    {
        _intercambio = intercambio;
        _odoo = odoo;
        _carpetaXml = ServicioIntercambio.CarpetaXml(entorno.ContentRootPath);
    }

    private string CarpetaSalida => Path.Combine(_carpetaXml, "salida");
    private string CarpetaEntrada => Path.Combine(_carpetaXml, "entrada");

    // Pantalla principal: estado de la conexión, últimos lotes y ficheros de xml/entrada.
    // Se comprueba si cada fichero sigue existiendo para no ofrecer "Cargar" de algo que ya no está.
    public IActionResult Index()
    {
        var modelo = new IntercambioViewModel
        {
            Conexion = _odoo.ProbarConexion(),
            Lotes = _intercambio.UltimosLotes(8),
            FicherosEntrada = ServicioIntercambio.FicherosXml(CarpetaEntrada),
            CarpetaXml = _carpetaXml,
            Resultado = LeerResultado()
        };
        foreach (var l in modelo.Lotes)
            modelo.FicheroExiste[l.Codigo] = System.IO.File.Exists(Path.Combine(_carpetaXml, l.RutaFichero));
        return View(modelo);
    }

    // ---------- 1. Exportar desde la aplicación (Demo: opciones 5 y 8) ----------

    [HttpPost, ValidateAntiForgeryToken]
    public IActionResult ExportarClientes() =>
        Exportar(() => _intercambio.ExportarClientes(CarpetaSalida, IdUsuario()), "clientes");

    [HttpPost, ValidateAntiForgeryToken]
    public IActionResult ExportarActividades() =>
        Exportar(() => _intercambio.ExportarActividades(CarpetaSalida, IdUsuario()), "actividades");

    // Exportar clientes y actividades es igual salvo la llamada, por eso va en una función común.
    private IActionResult Exportar(Func<LoteIntercambio> exportar, string que)
    {
        try
        {
            var lote = exportar();
            GuardarResultado(ResultadoVista.Bien($"Lote {lote.Codigo} exportado",
                $"{lote.NumRegistros} {que} en xml/{lote.RutaFichero}. Ya lo puedes cargar en Odoo desde la lista de lotes."));
        }
        catch (GenteFitException ex)
        {
            GuardarResultado(ResultadoVista.Mal($"No se ha podido exportar [{ex.Codigo}]", ex.Message));
        }
        return RedirectToAction(nameof(Index));
    }

    // ---------- 2. Cargar un lote en Odoo (menú del intercambio: opción 2) ----------

    /// <summary>Antes de enviar nada a Odoo se muestra un resumen y se pide confirmación, como en la consola.</summary>
    [HttpGet]
    public IActionResult Cargar(string id)
    {
        var lote = _intercambio.UltimosLotes(200).FirstOrDefault(l => l.Codigo == id);
        if (lote is null)
        {
            GuardarResultado(ResultadoVista.Mal("Lote no encontrado", $"No hay ningún lote con el código {id}."));
            return RedirectToAction(nameof(Index));
        }
        return View(lote);
    }

    [HttpPost, ValidateAntiForgeryToken]
    [ActionName("Cargar")]
    public IActionResult CargarConfirmado(string id)
    {
        var r = _odoo.CargarLote(id);
        if (!r.Ok)
        {
            GuardarResultado(ResultadoVista.Mal($"No se ha cargado el lote {id}", r.Error ?? ""));
            return RedirectToAction(nameof(Index));
        }
        var descartados = r.Lista("descartados");
        string resumen = $"{r.Numero("leidos")} {r.Texto("tipo")} leídos: {r.Numero("creados")} creados, " +
                         $"{r.Numero("actualizados")} actualizados y {descartados.Count} descartados.";
        GuardarResultado(new ResultadoVista
        {
            Estilo = descartados.Count == 0 ? "success" : "warning",
            Titulo = $"Lote {id} cargado en Odoo",
            Resumen = resumen,
            Subtitulo = r.Conexion(),
            Detalles = descartados.Select(d => "Descartado. " + d).ToList()
        });
        return RedirectToAction(nameof(Index));
    }

    // ---------- 3. Traer los clientes de Odoo (menú del intercambio: opción 3) ----------

    [HttpPost, ValidateAntiForgeryToken]
    // Llama a odoo_a_app.py. Los contactos sin DNI en «Referencia» se avisan pero no se exportan.
    public IActionResult Traer()
    {
        var r = _odoo.TraerClientes();
        if (!r.Ok)
            GuardarResultado(ResultadoVista.Mal("No se han podido traer los clientes de Odoo", r.Error ?? ""));
        else
        {
            var detalles = r.Lista("avisos").Select(a => "Aviso. " + a)
                .Concat(r.Lista("sin_dni").Select(n => $"Sin exportar. {n}: no tiene DNI en «Referencia»."))
                .ToList();
            GuardarResultado(new ResultadoVista
            {
                Estilo = detalles.Count == 0 ? "success" : "warning",
                Titulo = $"{r.Numero("exportados")} clientes de Odoo en xml/entrada/{r.Texto("fichero")}",
                Resumen = "Ahora impórtalos en la aplicación con el paso 4.",
                Subtitulo = r.Conexion(),
                Detalles = detalles,
                FicheroSugerido = r.Texto("fichero")
            });
        }
        return RedirectToAction(nameof(Index));
    }

    // ---------- 4. Importar en la aplicación (Demo: opción 6) ----------

    [HttpPost, ValidateAntiForgeryToken]
    public IActionResult Importar(string fichero)
    {
        // Solo se acepta un nombre de la lista de xml/entrada: así nadie puede pedir otra ruta del servidor.
        if (!ServicioIntercambio.FicherosXml(CarpetaEntrada).Contains(fichero))
        {
            GuardarResultado(ResultadoVista.Mal("Fichero no válido", "Elige uno de los ficheros de la lista."));
            return RedirectToAction(nameof(Index));
        }
        try
        {
            var r = _intercambio.ImportarClientes(Path.Combine(CarpetaEntrada, fichero));
            GuardarResultado(new ResultadoVista
            {
                Estilo = r.Descartados.Count == 0 ? "success" : "warning",
                Titulo = $"Importados {r.Importados.Count} de {r.Total} clientes desde {fichero}",
                Resumen = r.Importados.Count > 0 ? "Nuevos: " + string.Join(", ", r.Importados) + "." : "No había clientes nuevos.",
                Detalles = r.Descartados.Select(d => "Descartado. " + d).ToList()
            });
        }
        catch (GenteFitException ex)
        {
            // X-01 no disponible, X-02 mal formado (también una DTD/XXE), X-03 formato inesperado: no se importa nada
            GuardarResultado(ResultadoVista.Mal($"No se ha importado nada [{ex.Codigo}]", ex.Message));
        }
        return RedirectToAction(nameof(Index));
    }

    // ---------- 5. Conexión con Odoo (menú del intercambio: opciones 4 y 5) ----------

    [HttpPost, ValidateAntiForgeryToken]
    public IActionResult Probar()
    {
        var r = _odoo.ProbarConexion();
        GuardarResultado(r.Ok
            ? ResultadoVista.Bien("Conexión correcta", r.Conexion())
            : ResultadoVista.Mal("No se puede conectar con Odoo", r.Error ?? ""));
        return RedirectToAction(nameof(Index));
    }

    [HttpGet]
    public IActionResult Parametros()
    {
        var r = _odoo.Parametros();
        return View(new ParametrosOdooViewModel
        {
            Url = r.Texto("ODOO_URL"),
            BaseDatos = r.Texto("ODOO_DB"),
            Usuario = r.Texto("ODOO_USER"),
            ClaveActual = r.Datos["clave_configurada"]?.GetValue<bool>() == true ? "configurada" : null
        });
    }

    [HttpPost, ValidateAntiForgeryToken]
    // Si la clave nueva va vacía se mantiene la que había. La clave nunca vuelve a la pantalla.
    public IActionResult Parametros(ParametrosOdooViewModel modelo)
    {
        if (!ModelState.IsValid)
            return View(modelo);
        var r = _odoo.GuardarParametros(modelo.Url, modelo.BaseDatos, modelo.Usuario, modelo.ClaveNueva);
        GuardarResultado(r.Ok
            ? ResultadoVista.Bien("Parámetros guardados en odoo/.env", r.Conexion())
            : ResultadoVista.Mal("Parámetros guardados, pero no se puede conectar", r.Error ?? ""));
        return RedirectToAction(nameof(Index));
    }

    // ---------- Ayudas ----------

    private int IdUsuario() => int.Parse(User.FindFirstValue(ClaimTypes.NameIdentifier)!);

    // El resultado viaja en TempData para poder redirigir después de cada POST (patrón PRG):
    // si se recarga la página no se repite la exportación ni la carga.
    private void GuardarResultado(ResultadoVista r) => TempData["Resultado"] = JsonSerializer.Serialize(r);

    private ResultadoVista? LeerResultado() =>
        TempData["Resultado"] is string json ? JsonSerializer.Deserialize<ResultadoVista>(json) : null;
}
