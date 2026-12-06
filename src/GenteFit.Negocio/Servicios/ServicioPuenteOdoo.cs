using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace GenteFit.Negocio.Servicios;

/// <summary>
/// Llama a los scripts de Python del intercambio (odoo/puente_web.py) desde .NET.
///
/// Por qué así y no hablando con Odoo desde C#: el intercambio con el ERP
/// se hace con Python, y la lógica (mapeo de campos, upsert por clave, lectura segura del XML,
/// errores de conexión) ya está probada en app_a_odoo.py, odoo_a_app.py y conexion_odoo.py.
/// Si la reescribiéramos en C# habría dos versiones que mantener. La web solo lanza el script
/// con una orden y lee una línea JSON con el resultado.
/// </summary>
public class ServicioPuenteOdoo
{
    private static readonly TimeSpan Limite = TimeSpan.FromMinutes(2);
    private readonly string _raiz;   // raíz del proyecto: contiene odoo/ y xml/

    public ServicioPuenteOdoo(string raizProyecto)
    {
        _raiz = raizProyecto;
    }

    /// <summary>Raíz del proyecto a partir de la carpeta xml/ que encuentra ServicioIntercambio.</summary>
    public static string BuscarRaiz(string? desde = null) =>
        Path.GetDirectoryName(ServicioIntercambio.CarpetaXml(desde))!;

    // Una orden del script por método. La web no sabe nada de XML-RPC: solo pide y lee el JSON.
    public RespuestaPuente ProbarConexion() => Ejecutar("probar");
    public RespuestaPuente Lotes() => Ejecutar("lotes");
    public RespuestaPuente CargarLote(string codigoLote) => Ejecutar("cargar", codigoLote);
    public RespuestaPuente TraerClientes() => Ejecutar("traer");
    public RespuestaPuente Parametros() => Ejecutar("parametros");

    /// <summary>Guarda la URL, la base de datos, el usuario y (si se indica) la clave API en odoo/.env.</summary>
    public RespuestaPuente GuardarParametros(string url, string db, string usuario, string? clave)
    {
        // La clave va por la entrada estándar, nunca como argumento: así no aparece en la lista de procesos.
        var datos = new JsonObject
        {
            ["ODOO_URL"] = url, ["ODOO_DB"] = db, ["ODOO_USER"] = usuario, ["ODOO_KEY"] = clave ?? ""
        };
        return EjecutarConEntrada(datos.ToJsonString(), "guardar-parametros");
    }

    private RespuestaPuente Ejecutar(string orden, params string[] argumentos) =>
        EjecutarConEntrada(null, orden, argumentos);

    // Aquí está todo el truco: arranca Python, le pasa la orden, espera como mucho 2 minutos
    // y se queda con la última línea de la salida, que es el JSON. Los prints de depuración que haya antes no molestan.
    // ArgumentList en vez de un string con espacios: cada argumento va separado y no hay líos de comillas ni inyección.
    private RespuestaPuente EjecutarConEntrada(string? entrada, string orden, params string[] argumentos)
    {
        string carpetaOdoo = Path.Combine(_raiz, "odoo");
        string script = Path.Combine(carpetaOdoo, "puente_web.py");
        if (!File.Exists(script))
            return RespuestaPuente.Fallo($"No se encuentra {script}. ¿Está completa la carpeta odoo/ del proyecto?");

        var inicio = new ProcessStartInfo(Python())
        {
            WorkingDirectory = carpetaOdoo,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
            UseShellExecute = false,
            CreateNoWindow = true
        };
        inicio.ArgumentList.Add(script);
        inicio.ArgumentList.Add(orden);
        foreach (var a in argumentos) inicio.ArgumentList.Add(a);
        inicio.Environment["PYTHONIOENCODING"] = "utf-8";

        try
        {
            using var proceso = Process.Start(inicio)!;
            proceso.StandardInput.Write(entrada ?? "");
            proceso.StandardInput.Close();
            var salida = proceso.StandardOutput.ReadToEndAsync();
            var errores = proceso.StandardError.ReadToEndAsync();
            if (!proceso.WaitForExit(Limite))
            {
                proceso.Kill(entireProcessTree: true);
                return RespuestaPuente.Fallo("Odoo tarda demasiado en responder (más de 2 minutos). Inténtalo de nuevo.");
            }

            // Si el script ha petado antes de escribir el JSON, el motivo está en la última línea de stderr.
            string linea = salida.Result.Trim().Split('\n').LastOrDefault() ?? "";
            if (linea.StartsWith('{'))
                return RespuestaPuente.Desde(JsonNode.Parse(linea)!.AsObject());

            string detalle = errores.Result.Trim().Split('\n').LastOrDefault() ?? "sin detalle";
            if (detalle.Contains("defusedxml"))
                detalle = "falta la librería defusedxml. Ejecuta el instalador (odoo/instalar.sh o instalar.bat).";
            return RespuestaPuente.Fallo($"El script de Python no ha devuelto un resultado: {detalle}");
        }
        catch (System.ComponentModel.Win32Exception)
        {
            return RespuestaPuente.Fallo("No se encuentra Python. Ejecuta el instalador del intercambio " +
                "(odoo/instalar.sh o instalar.bat), que crea el entorno .venv con todo lo necesario.");
        }
        catch (JsonException)
        {
            return RespuestaPuente.Fallo("El script de Python ha devuelto una respuesta que no se entiende.");
        }
    }

    // El Python del entorno virtual que crea el instalador; si no existe, el del sistema.
    private string Python()
    {
        string venv = OperatingSystem.IsWindows()
            ? Path.Combine(_raiz, ".venv", "Scripts", "python.exe")
            : Path.Combine(_raiz, ".venv", "bin", "python");
        if (File.Exists(venv)) return venv;
        return OperatingSystem.IsWindows() ? "py" : "python3";
    }
}

/// <summary>Respuesta del puente: Ok y Error, más los datos que devuelva cada orden.</summary>
public class RespuestaPuente
{
    public bool Ok { get; init; }
    public string? Error { get; init; }
    public JsonObject Datos { get; init; } = [];

    public static RespuestaPuente Fallo(string error) => new() { Ok = false, Error = error };

    public static RespuestaPuente Desde(JsonObject json) => new()
    {
        Ok = json["ok"]?.GetValue<bool>() == true,
        Error = json["error"]?.GetValue<string>(),
        Datos = json
    };

    public string Texto(string clave) => Datos[clave]?.ToString() ?? "";
    public int Numero(string clave) => Datos[clave] is JsonValue v && v.TryGetValue(out int n) ? n : 0;

    public List<string> Lista(string clave) =>
        Datos[clave] is JsonArray a ? a.Select(x => x?.ToString() ?? "").ToList() : [];

    public string Conexion()
    {
        var c = Datos["conexion"] as JsonObject ?? Datos;
        return $"Odoo {c["version"]} · base de datos «{c["db"]}» · usuario {c["usuario"]}";
    }
}
