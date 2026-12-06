namespace GenteFit.Datos;

// Socio de la cooperativa. El DNI es la clave que se usa también en Odoo (campo «Referencia»).
public class Cliente
{
    public int Id { get; set; }
    public string Dni { get; set; } = null!;
    public string Nombre { get; set; } = null!;
    public string Apellidos { get; set; } = null!;
    public string Email { get; set; } = null!;
    public string? Telefono { get; set; }
    public DateTime? FechaNacimiento { get; set; }
    public DateTime FechaAlta { get; set; } = DateTime.Today;
    // Baja lógica: no se borra nunca, se marca la fecha y se desactiva.
    public DateTime? FechaBaja { get; set; }
    public bool Activo { get; set; } = true;

    public Usuario? Usuario { get; set; }
    public ICollection<Reserva> Reservas { get; } = new List<Reserva>();
}