"""Genera firmware STOP-ONLY a partir del paquete V17.4J, sin publicar claves.

NO compila, NO instala, NO ejecuta motores, NO libera ADMIN-DEMO43.
El resultado INCLUYE secretos y debe permanecer fuera de GitHub.
"""
import argparse
import base64
import hashlib
import json
import secrets
from pathlib import Path

EXPECTED_SHA256 = "592f27c3ee1821e8d32c278de979940534b70f492669f6d8fa4b2b82ad271fe4"


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Ancla incorrecta/duplicada: " + repr(before[:80]))
    return text.replace(before, after, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--secret", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    original = args.source.read_bytes()
    if hashlib.sha256(original).hexdigest() != EXPECTED_SHA256:
        raise SystemExit("ERROR: fuente V17.4J distinta; no se genera firmware.")

    token = args.secret.read_text(encoding="ascii").strip()
    try:
        raw = base64.b64decode(token, validate=True)
    except ValueError:
        raise SystemExit("ERROR: secreto ESP no es Base64.")
    if len(raw) != 32 or len(token) > 256:
        raise SystemExit("ERROR: secreto ESP no contiene 256 bits.")

    sketch = args.output_dir / "EXCAVADORA_ARMO_STOP_ONLY" / "EXCAVADORA_ARMO_STOP_ONLY.ino"
    portal_file = args.output_dir / "CLAVE_PORTAL_WIFI_PRIVADA.txt"
    if sketch.exists() or portal_file.exists():
        raise SystemExit("ERROR: existe una version previa. No se sobrescribe.")

    code = original.decode("utf-8-sig")
    serial = "void procesarComandoSerie(const char* comando) {\n"
    code = once(code, serial, serial + """
  // STOP ONLY: X y reset WiFi R; nunca probar salidas.
  if (strcmp(comando, "X") != 0 && strcmp(comando, "x") != 0 &&
      strcmp(comando, "R") != 0 && strcmp(comando, "r") != 0) {
    detenerTodo();
    Serial.println("STOP-ONLY: COMANDO LOCAL BLOQUEADO");
    return;
  }
""")

    remoto = '  int codigo =\n    doc["movimiento"]["codigo"] | -1;\n'
    code = once(code, remoto, remoto + """
  // STOP ONLY: incluso ante cualquier otro mensaje WSS, no mover.
  if (codigo != 13 || !comando || strcmp(comando, "DETENER") != 0) {
    detenerTodo();
    Serial.println("STOP-ONLY: MOVIMIENTO WSS BLOQUEADO");
    return;
  }
""")

    code = code.replace('Serial.println("Esperando movimientos...");',
                        'Serial.println("STOP-ONLY: aceptando solo DETENER");')
    code = code.replace(
        'Serial.println("CODIGOS 1..13: 8 MOVIMIENTOS, 4 BOTONES, DETENER");',
        'Serial.println("STOP-ONLY: movimientos remotos y locales bloqueados");')

    portal = secrets.token_urlsafe(18)
    cabecera = (
        "// STOP-ONLY TEMPORAL. NO COMPARTIR ESTE SKETCH: CONTIENE CREDENCIAL.\n"
        "// ACK: apagado logico ordenado, NO prueba de paro mecanico.\n"
        "#define ARMO_WIFI_PORTAL_PASSWORD " + json.dumps(portal) + "\n"
        "#define ARMO_DEVICE_SECRET " + json.dumps(token) + "\n\n"
    )
    # El directorio de salida DEBE ser privado. La carpeta base en EC2
    # fue creada previamente con ACL restringida; no usar Descargas.
    args.output_dir.mkdir(parents=True, exist_ok=True)
    sketch.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sketch.open("x", encoding="utf-8", newline="\n") as out:
            out.write(cabecera + code)
        with portal_file.open("x", encoding="utf-8", newline="\n") as out:
            out.write("Clave privada portal WiFi:\n" + portal + "\n")
    except Exception:
        sketch.unlink(missing_ok=True)
        raise

    print("[OK] Fuente V17.4J SHA256 verificada")
    print("[OK] Firmware STOP-ONLY generado; movimientos locales/remotos bloqueados")
    print("[OK] Credenciales incorporadas en privado, no impresas")
    print("Sketch local:", sketch)
    print("Clave portal local:", portal_file)
    print("AUN NO COMPILADO NI INSTALADO EN ESP8266; NO SUBIR A GITHUB")


if __name__ == "__main__":
    main()
