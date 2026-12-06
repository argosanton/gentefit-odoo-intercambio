using System.Text.RegularExpressions;

namespace GenteFit.Negocio.Servicios;

/// <summary>
/// Validaciones de los datos de un cliente. Las usan el alta de la Demo de consola y la importación
/// de clientes desde XML (consola y web), para que un cliente importado cumpla las mismas reglas
/// que uno dado de alta a mano. Cada método devuelve el mensaje de error, o null si el dato es correcto.
/// </summary>
public static class ValidacionCliente
{
    // La letra se calcula con el resto de dividir el número entre 23 (el algoritmo oficial del DNI).
    public static string? Dni(string dni)
    {
        if (!Regex.IsMatch(dni, @"^\d{8}[A-Za-z]$"))
            return "El DNI tiene que tener 8 números y una letra, por ejemplo 12345678Z.";
        char letraCorrecta = "TRWAGMYFPDXBNJZSQVHLCKE"[int.Parse(dni[..8]) % 23];
        if (char.ToUpperInvariant(dni[8]) != letraCorrecta)
            return $"La letra del DNI no es correcta: para {dni[..8]} tiene que ser {letraCorrecta}.";
        return null;
    }

    // Nombres y apellidos: solo letras (con acentos), espacios, guiones y apóstrofes. O'Connor y Puig-Serra valen.
    public static string? Texto(string texto, int maximo)
    {
        if (texto.Length > maximo)
            return $"No puede tener más de {maximo} caracteres.";
        if (!Regex.IsMatch(texto, @"^\p{L}[\p{L} '’\-]*$"))
            return "Introduce solo letras, sin números ni símbolos (se admiten espacios, apóstrofes y guiones).";
        return null;
    }

    // Comprobación sencilla a propósito: algo@algo.algo. Validar un email al 100% con regex no compensa.
    public static string? Email(string email)
    {
        if (email.Length > 150)
            return "El email no puede tener más de 150 caracteres.";
        if (!Regex.IsMatch(email, @"^[^@\s]+@[^@\s]+\.[^@\s]+$"))
            return "El email tiene que tener el formato nombre@dominio.com.";
        return null;
    }

    // Admite prefijo internacional (+34) y espacios.
    public static string? Telefono(string telefono)
    {
        if (telefono.Length > 15 || !Regex.IsMatch(telefono, @"^\+?[0-9 ]{9,}$"))
            return "El teléfono solo puede tener números (y un + delante), entre 9 y 15 caracteres.";
        return null;
    }

    /// <summary>Comprueba un campo leído de un fichero: si falta y es obligatorio, o si no pasa su validación.</summary>
    public static string? Comprobar(string campo, string? valor, Func<string, string?> validar, bool obligatorio = true)
    {
        if (string.IsNullOrEmpty(valor))
            return obligatorio ? $"falta el campo {campo}." : null;
        string? error = validar(valor);
        return error is null ? null : $"{campo} incorrecto. {error}";
    }
}
