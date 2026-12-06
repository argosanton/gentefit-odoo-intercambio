namespace GenteFit.Datos;

// Registro de cada exportación a XML (tabla lote_intercambio): qué, cuándo, cuántos, qué fichero y quién.
public class LoteIntercambio
{
    public int Id { get; set; }
    // CLI-aaaammdd-hhmmss o ACT-...: único, sirve para pedir el lote desde la web.
    public string Codigo { get; set; } = null!;
    public TipoLote Tipo { get; set; }
    public DateTime FechaDesde { get; set; }
    public DateTime FechaHasta { get; set; }
    public DateTime FechaGeneracion { get; set; }
    public string RutaFichero { get; set; } = null!;
    public int NumRegistros { get; set; }

    public int IdUsuario { get; set; }
    public Usuario Usuario { get; set; } = null!;
}