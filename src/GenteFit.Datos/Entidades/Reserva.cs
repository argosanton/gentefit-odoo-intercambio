namespace GenteFit.Datos;

// Plaza de un cliente en una sesión. Estado CONFIRMADA, EN_ESPERA o CANCELADA.
// La lista de espera no es otra tabla: son las EN_ESPERA de la sesión ordenadas por fecha.
public class Reserva
{
    public int Id { get; set; }
    public DateTime FechaSolicitud { get; set; }
    public EstadoReserva Estado { get; set; }
    public DateTime? FechaCancelacion { get; set; }

    public int IdSesion { get; set; }
    public Sesion Sesion { get; set; } = null!;
    public int IdCliente { get; set; }
    public Cliente Cliente { get; set; } = null!;
}