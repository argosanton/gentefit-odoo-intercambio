namespace GenteFit.Datos;

// Sala del centro con su aforo físico.
public class Sala
{
    public int Id { get; set; }
    public string Nombre { get; set; } = null!;
    public int Aforo { get; set; }
}