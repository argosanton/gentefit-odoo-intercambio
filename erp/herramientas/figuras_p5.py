"""Dibuja las figuras de la memoria del Producto 5 (Gantt, modelo de datos y flujo del pedido).

Uso: python3 figuras_p5.py carpeta_salida
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

NAVY, GRANATE, GRIS, FONDO, LINEA = (15, 23, 42), (201, 58, 20), (100, 116, 139), (248, 250, 252), (215, 220, 229)
VERDE, AMBAR = (22, 101, 52), (180, 83, 9)
F = "/System/Library/Fonts/Supplemental/Arial.ttf"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
fuente = lambda t, b=False: ImageFont.truetype(FB if b else F, t)


def gantt(salida):
    fases = [  # nombre, semana inicio, duración, color
        ("1. Análisis de la empresa y requisitos", 1, 1, NAVY),
        ("2. Infraestructura: Docker, Odoo 18 y PostgreSQL", 1, 1, NAVY),
        ("3. Empresa, Plan General Contable y usuarios", 2, 1, NAVY),
        ("4. Módulo GenteFit: centros, salas y sesiones", 2, 2, GRANATE),
        ("5. Catálogo, proveedores, almacén y reposición", 3, 2, GRANATE),
        ("6. Fiscalidad: ejercicios, IVA, informes y cierres", 4, 2, GRANATE),
        ("7. Logística: circuito pedido → almacén → factura", 5, 1, GRANATE),
        ("8. Carga de datos reales desde la app (.NET, P4)", 6, 1, AMBAR),
        ("9. Pruebas con usuarios clave y formación", 6, 1, AMBAR),
        ("10. Arranque y acompañamiento", 7, 2, VERDE),
    ]
    hitos = [(2, "H1 · Entorno listo"), (4, "H2 · Módulo validado"), (6, "H3 · Contabilidad cuadrada"), (7, "H4 · Arranque")]
    W, izq, sem_w, fila_h, top = 1800, 560, 150, 58, 150
    H = top + fila_h * len(fases) + 200
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 25), "Plan de implantación de Odoo en GenteFit (8 semanas, desde el 11 de enero de 2027)", fill=NAVY, font=fuente(30, True))
    lunes = ["11 ene", "18 ene", "25 ene", "1 feb", "8 feb", "15 feb", "22 feb", "1 mar"]
    for s in range(8):
        x = izq + s * sem_w
        d.rectangle([x, top - 50, x + sem_w, top + fila_h * len(fases)], fill=FONDO if s % 2 else "white", outline=LINEA)
        d.text((x + 12, top - 46), f"Semana {s + 1}", fill=NAVY, font=fuente(18, True))
        d.text((x + 12, top - 24), lunes[s], fill=GRIS, font=fuente(16))
    for i, (nombre, ini, dur, color) in enumerate(fases):
        y = top + i * fila_h
        d.line([30, y + fila_h, izq + 8 * sem_w, y + fila_h], fill=LINEA)
        d.text((30, y + 17), nombre, fill=NAVY, font=fuente(19))
        x0 = izq + (ini - 1) * sem_w + 8
        d.rounded_rectangle([x0, y + 12, x0 + dur * sem_w - 16, y + fila_h - 12], radius=8, fill=color)
    base = top + fila_h * len(fases)
    for n, (sem, texto) in enumerate(hitos):
        x = izq + sem * sem_w
        d.line([x, top - 50, x, base + 20], fill=GRANATE, width=3)
        d.polygon([(x, base + 22), (x + 12, base + 34), (x, base + 46), (x - 12, base + 34)], fill=GRANATE)
        d.text((x - 90, base + 54 + (n % 2) * 26), texto, fill=GRANATE, font=fuente(18, True))
    ley = [(NAVY, "Preparación"), (GRANATE, "Configuración del ERP"), (AMBAR, "Datos y pruebas"), (VERDE, "Producción")]
    x = 30
    for c, t in ley:
        d.rounded_rectangle([x, H - 50, x + 30, H - 28], radius=5, fill=c)
        d.text((x + 40, H - 50), t, fill=NAVY, font=fuente(18))
        x += 300
    im.save(salida / "gantt.png")


def caja(d, x, y, titulo, campos, ancho=330, color=NAVY):
    alto = 46 + 26 * len(campos) + 12
    d.rounded_rectangle([x, y, x + ancho, y + alto], radius=10, fill="white", outline=color, width=3)
    d.rounded_rectangle([x, y, x + ancho, y + 44], radius=10, fill=color)
    d.rectangle([x, y + 30, x + ancho, y + 44], fill=color)
    d.text((x + 14, y + 10), titulo, fill="white", font=fuente(21, True))
    for i, c in enumerate(campos):
        d.text((x + 14, y + 54 + 26 * i), c, fill=NAVY if not c.startswith("·") else GRIS, font=fuente(17))
    return (x, y, x + ancho, y + alto)


def flecha(d, a, b, texto, lado="h"):
    (x1, y1), (x2, y2) = a, b
    d.line([a, b], fill=GRIS, width=3)
    d.ellipse([x2 - 6, y2 - 6, x2 + 6, y2 + 6], fill=GRANATE)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    d.text((mx + 8, my - 22), texto, fill=GRANATE, font=fuente(16, True))


def modelo(salida):
    im = Image.new("RGB", (1800, 960), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 20), "Modelo de datos del módulo gentefit_erp y su relación con los modelos estándar de Odoo", fill=NAVY, font=fuente(28, True))
    centro = caja(d, 40, 100, "gentefit.centro", ["codigo (único)", "name, direccion", "encargado_id → res.users", "active (baja lógica)"])
    sala = caja(d, 40, 420, "gentefit.sala", ["name", "centro_id → centro", "aforo (16, > 0)", "active"])
    act = caja(d, 40, 720, "gentefit.actividad", ["codigo GF-ACT-000N (único)", "name, duracion", "intensidad, descripcion", "active"])
    ses = caja(d, 560, 380, "gentefit.sesion", ["actividad_id, sala_id", "monitor_id → hr.employee", "inicio, fin (calculado)", "ocupadas, libres, en_espera", "state: programada / cancelada", "· único (sala_id, inicio)"], ancho=380, color=GRANATE)
    res = caja(d, 1100, 380, "gentefit.reserva", ["sesion_id → sesion", "socio_id → res.partner", "fecha", "state: confirmada / en_espera", "        / cancelada", "· único (sesion, socio) si viva"], ancho=380, color=GRANATE)
    socio = caja(d, 1100, 760, "res.partner (heredado)", ["es_socio, centro_id", "fecha_alta, fecha_baja", "ref = DNI (como en el P4)", "category_id (categorías)"], ancho=380, color=GRIS)
    emp = caja(d, 560, 790, "hr.employee", ["name, job_title", "department_id", "user_id → res.users"], ancho=380, color=GRIS)
    usr = caja(d, 1100, 100, "res.users", ["login, groups_id", "Monitor · Recepción ·", "Encargado · Dirección"], ancho=380, color=GRIS)
    flecha(d, (205, centro[3]), (205, sala[1]), "1 : N")
    flecha(d, (sala[2], 500), (ses[0], 500), "1 : N")
    flecha(d, (act[2], 800), (ses[0], 600), "1 : N")
    flecha(d, (ses[2], 500), (res[0], 500), "1 : N")
    flecha(d, (1290, socio[1]), (1290, res[3]), "1 : N")
    flecha(d, (750, emp[1]), (750, ses[3]), "1 : N")
    flecha(d, (centro[2], 160), (usr[0], 160), "N : 1 (encargado)")
    im.save(salida / "modelo_datos.png")


def pedido(salida):
    pasos = [("Pedido de venta", "S00002\nColegio La Senda", NAVY), ("Reserva de stock", "barritas e isotónica: sí\ncamisetas: 0", NAVY),
             ("Albarán de salida 1", "sale lo disponible\n(entrega parcial)", GRANATE), ("Pedido de compra", "regla de reposición\n→ FitEquip Levante", AMBAR),
             ("Recepción", "entran 60 camisetas\nal almacén", AMBAR), ("Albarán de salida 2", "se completa\nel pedido", GRANATE),
             ("Factura y cobro", "INV/2026/… pagada", VERDE)]
    W, H = 1800, 420
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 20), "Escenario B: pedido con rotura de stock, de la petición a la factura", fill=NAVY, font=fuente(28, True))
    ancho, sep, y = 220, 33, 110
    for i, (t, s, c) in enumerate(pasos):
        x = 30 + i * (ancho + sep)
        d.rounded_rectangle([x, y, x + ancho, y + 190], radius=14, fill=FONDO, outline=c, width=3)
        d.rounded_rectangle([x, y, x + ancho, y + 52], radius=14, fill=c)
        d.rectangle([x, y + 38, x + ancho, y + 52], fill=c)
        d.text((x + 12, y + 14), t, fill="white", font=fuente(19, True))
        for j, linea in enumerate(s.split("\n")):
            d.text((x + 12, y + 72 + 28 * j), linea, fill=NAVY, font=fuente(18))
        if i < len(pasos) - 1:
            ax = x + ancho + 3
            d.line([ax, y + 95, ax + sep - 8, y + 95], fill=GRIS, width=4)
            d.polygon([(ax + sep - 6, y + 95), (ax + sep - 16, y + 87), (ax + sep - 16, y + 103)], fill=GRIS)
    d.text((30, 340), "Escenario A: todo en stock → una sola salida.   Escenario C: devolución del cliente → entrada al almacén (WH/IN).",
           fill=GRIS, font=fuente(20))
    im.save(salida / "flujo_pedido.png")


def logo(destino):
    """Logotipo sencillo de la cooperativa para la cabecera de facturas e informes de Odoo."""
    im = Image.new("RGBA", (790, 200), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 20, 170, 180], radius=34, fill=GRANATE)
    d.text((90, 100), "GF", fill="white", font=fuente(86, True), anchor="mm")
    d.text((200, 98), "GenteFit", fill=NAVY, font=fuente(92, True), anchor="ls")
    d.text((204, 152), "Cooperativa de centros deportivos", fill=GRIS, font=fuente(34), anchor="ls")
    im.save(destino)


if __name__ == "__main__":
    if sys.argv[1] == "--logo":
        logo(Path(sys.argv[2]))
        sys.exit()
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    gantt(out)
    modelo(out)
    pedido(out)
    print("figuras en", out)
