"""Ejecuta diagnóstico de facturación sin migrar ni limpiar bases de datos."""
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime
from xml.etree import ElementTree

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


def main():
    backend = Path(__file__).resolve().parents[1]
    load_dotenv(backend / ".env", override=False)
    url = os.environ.get("DATABASE_URL")
    nombre = os.environ.get("CAGUAYO_TEST_DB_NAME", "")
    if not url or not nombre or not any(
        marca in nombre.lower() for marca in ("test", "prueba", "diagnostico")
    ):
        sys.exit("Defina DATABASE_URL y CAGUAYO_TEST_DB_NAME para una BD desechable.")
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql" or parsed.database != nombre:
        sys.exit("DATABASE_URL no coincide con la BD PostgreSQL de prueba declarada.")
    if os.environ.get("AUTH_DATABASE") != nombre:
        sys.exit("AUTH_DATABASE debe coincidir con la BD de prueba declarada.")

    destino = Path.home() / "Desktop" / "caguayo_diagnostico"
    destino.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    prefijo = destino / f"facturacion_{marca}"
    xml = prefijo.with_suffix(".xml")
    txt = prefijo.with_suffix(".txt")
    md = prefijo.with_suffix(".md")
    cmd = [
        sys.executable, "-m", "pytest", "-q", "-ra",
        "tests/test_diagnostico_facturacion_postgres.py",
        f"--junitxml={xml}",
    ]
    resultado = subprocess.run(cmd, cwd=backend, capture_output=True, text=True)
    salida = resultado.stdout + "\n" + resultado.stderr
    txt.write_text(salida, encoding="utf-8")
    lineas = [
        "# Diagnóstico de facturación — PostgreSQL",
        "",
        f"- Fecha: {marca}",
        f"- Código de salida de pytest: {resultado.returncode}",
        "- Alcance: estructura documental y monetaria, restricciones y triggers.",
        "- No certifica flujos completos, interfaz, concurrencia ni integración.",
        f"- Salida completa: {txt.name}",
        "",
    ]
    if xml.exists():
        raiz = ElementTree.parse(xml).getroot()
        casos = raiz.findall(".//testcase")
        lineas.extend(["## Resultados por prueba", ""])
        for caso in casos:
            estado = "APROBADA"
            for etiqueta, nombre_estado in [
                ("failure", "FALLIDA"), ("error", "ERROR"), ("skipped", "OMITIDA")
            ]:
                if caso.find(etiqueta) is not None:
                    estado = nombre_estado
                    break
            lineas.append(f"- **{estado}** `{caso.get('name', '')}`")
        lineas.extend(["", f"Casos registrados: {len(casos)}"])
    else:
        lineas.append("No se generó JUnit XML; consultar el archivo TXT.")
    md.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(salida)
    print(f"Informe: {md}\nSalida: {txt}")
    return resultado.returncode


if __name__ == "__main__":
    sys.exit(main())
