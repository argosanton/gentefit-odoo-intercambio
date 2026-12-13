#!/usr/bin/env python3
"""Instalador del Producto 5: deja Odoo 18 configurado para GenteFit con un solo comando.

    python3 instalar.py            (en Windows: py instalar.py)

Qué hace, por orden:
  1. Comprueba que Docker está en marcha y crea el fichero .env con una contraseña de pruebas.
  2. Arranca PostgreSQL y crea la base de datos 'gentefit' en español.
  3. Marca la empresa como española (Plan General Contable e IVA) e instala el módulo GenteFit.
  4. Carga los datos de ejemplo, la contabilidad, el pedido y el modelo 303.
  5. Arranca Odoo en http://localhost:8070

Si una base de datos 'gentefit' ya existe, no la toca (es idempotente).
"""
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ENV = AQUI / ".env"


def paso(texto):
    print(f"\n==> {texto}", flush=True)


def docker(*args, entrada=None, extra_env=None):
    """Lanza 'docker compose ...' en esta carpeta. Si falla, para el instalador con el error."""
    env = {**os.environ, **(extra_env or {})}
    r = subprocess.run(["docker", "compose", *args], cwd=AQUI, input=entrada, text=True,
                       capture_output=True, env=env)
    if r.returncode != 0:
        sys.exit(f"ERROR en 'docker compose {' '.join(args)}':\n{r.stderr[-2000:]}")
    return r.stdout


def odoo_shell(script, clave):
    salida = docker("run", "--rm", "-T", "-e", "GENTEFIT_P5_PASSWORD", "odoo", "odoo", "shell", "-d", "gentefit",
                    "--no-http", entrada=(AQUI / "scripts" / script).read_text(encoding="utf-8"),
                    extra_env={"GENTEFIT_P5_PASSWORD": clave})
    for linea in salida.splitlines():
        if not any(x in linea for x in (" INFO ", " WARNING ", "Container", "Warn:")):
            print("    " + linea)


def main():
    if not shutil.which("docker"):
        sys.exit("No encuentro Docker. Instala Docker Desktop y vuelve a lanzar el instalador.")
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("Docker está instalado pero no arrancado. Abre Docker Desktop y espera a que diga 'Running'.")

    paso("Fichero .env")
    if not ENV.exists():
        ENV.write_text(f"GENTEFIT_P5_PASSWORD=Gf-{secrets.token_urlsafe(12)}\n", encoding="utf-8")
        print("    Creado con una contraseña aleatoria (no se sube a Git).")
    clave = dict(l.split("=", 1) for l in ENV.read_text(encoding="utf-8").split() if "=" in l)["GENTEFIT_P5_PASSWORD"]

    paso("Base de datos")
    docker("up", "-d", "db")
    existe = docker("exec", "-T", "db", "sh", "-c",
                    "until pg_isready -q -U odoo; do sleep 1; done; "
                    "psql -U odoo -d postgres -tAc \"select 1 from pg_database where datname='gentefit'\"").strip()
    if existe == "1":
        print("    La base de datos 'gentefit' ya existe: no se vuelve a cargar.")
    else:
        docker("run", "--rm", "-T", "odoo", "odoo", "-d", "gentefit", "-i", "base", "--without-demo=all",
               "--load-language=es_ES", "--stop-after-init")
        odoo_shell("pais.py", clave)
        paso("Módulo GenteFit y módulos de la OCA")
        docker("run", "--rm", "-T", "odoo", "odoo", "-d", "gentefit", "-i", "gentefit_erp", "--without-demo=all",
               "--stop-after-init")
        for script in ("cargar_datos.py", "contabilidad.py", "pedido.py", "aeat.py", "preparar_cierre_2026.py"):
            paso(f"Datos: {script}")
            odoo_shell(script, clave)

    paso("Arrancando Odoo")
    docker("up", "-d")
    print("\nListo. Abre http://localhost:8070 y entra con direccion@gentefit.example")
    print("La contraseña está en el fichero .env (GENTEFIT_P5_PASSWORD). Usuarios: ver README.md")


if __name__ == "__main__":
    main()
