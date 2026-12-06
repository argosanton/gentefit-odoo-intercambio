using System.ComponentModel.DataAnnotations;
using GenteFit.Datos;
using GenteFit.Negocio.Servicios;

namespace GenteFit.Web.Models;

public class IntercambioViewModel
{
    public RespuestaPuente Conexion { get; set; } = RespuestaPuente.Fallo("");
    public List<LoteIntercambio> Lotes { get; set; } = [];
    public Dictionary<string, bool> FicheroExiste { get; } = [];
    public List<string> FicherosEntrada { get; set; } = [];
    public string CarpetaXml { get; set; } = "";
    public ResultadoVista? Resultado { get; set; }
}

/// <summary>Mensaje que se muestra arriba de la pantalla después de cada acción.</summary>
public class ResultadoVista
{
    public string Estilo { get; set; } = "success";   // success, warning o danger (clases de Bootstrap)
    public string Titulo { get; set; } = "";
    public string Resumen { get; set; } = "";
    public string? Subtitulo { get; set; }
    public List<string> Detalles { get; set; } = [];
    public string? FicheroSugerido { get; set; }

    public static ResultadoVista Bien(string titulo, string resumen) => new() { Titulo = titulo, Resumen = resumen };
    public static ResultadoVista Mal(string titulo, string resumen) => new() { Estilo = "danger", Titulo = titulo, Resumen = resumen };
}

public class ParametrosOdooViewModel
{
    [Required(ErrorMessage = "Indica la URL de Odoo.")]
    [Url(ErrorMessage = "La URL tiene que empezar por http:// o https://.")]
    [Display(Name = "URL de Odoo")]
    public string Url { get; set; } = "";

    [Required(ErrorMessage = "Indica la base de datos.")]
    [Display(Name = "Base de datos")]
    public string BaseDatos { get; set; } = "";

    [Required(ErrorMessage = "Indica el usuario.")]
    [Display(Name = "Usuario")]
    public string Usuario { get; set; } = "";

    /// <summary>Solo se rellena para cambiarla. La actual nunca se envía al navegador entera.</summary>
    [Display(Name = "Clave API nueva")]
    [DataType(DataType.Password)]
    public string? ClaveNueva { get; set; }

    public string? ClaveActual { get; set; }
}
