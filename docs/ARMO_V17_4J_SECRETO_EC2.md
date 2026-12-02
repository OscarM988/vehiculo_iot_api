# Canal privado ESP8266: custodia de secreto en EC2

> Integración EN REVISIÓN. Nunca pegar secretos en GitHub, issues, chats, documentación o registros. La alimentación de motores debe continuar físicamente aislada durante preparación y pruebas.

## Origen de la credencial

Archivo que el operador generó **localmente** con 256 bits aleatorios:
`C:\ProgramData\EXCAVADORA-ARMO\esp8266.device.secret`.

La tarea programada `Vehiculo-IoT-API` inicia la API original (127.0.0.1:8000). La API 4.3 utiliza 127.0.0.1:8005. Caddy envía `/ws/armo-dispositivo/1` al puerto 8000. Nunca reutilizar `ARMO_BRIDGE_SECRET` como credencial del ESP.

## Carga prevista en el proceso Python (PowerShell)

Insertar un bloque corto en el script de arranque original, **después del param si existe**, conservando respaldo, tareas y protecciones:

```powershell
$armoSecretoPath = 'C:\ProgramData\EXCAVADORA-ARMO\esp8266.device.secret'
if (-not (Test-Path -LiteralPath $armoSecretoPath -PathType Leaf)) {
    throw 'Falta credencial privada del ESP8266'
}
$armoKey = [System.IO.File]::ReadAllText($armoSecretoPath).Trim()
if ($armoKey.Length -lt 40 -or $armoKey.Length -gt 256) {
    throw 'La credencial del ESP8266 no cumple requisitos'
}
$env:ARMO_DEVICE_SECRET = $armoKey
$env:ARMO_DEVICE_LINK_ENABLED = '1'
Remove-Variable armoKey -ErrorAction SilentlyContinue
```

No imprimir ni registrar el valor de `$armoKey` o el contenido del archivo. No generar nuevas credenciales si el archivo existe. La cuenta de tarea requiere permiso de lectura.

## Restricciones

- La rama de GitHub no se despliega sola en EC2.
- Un acuse WSS prueba únicamente que el ESP ordenó apagar sus salidas. `confirmacion_fisica` permanece `false`.
- Ningún acuse elimina `ADMIN-DEMO43` ni habilita compradores, invitados o movimientos.
- No copiar el secreto a un repositorio público, ni escribirlo en parámetros de procesos visibles.
- El firmware de estudio también necesita revisión de bloqueo de movimientos antes de instalarse en el ESP8266.
