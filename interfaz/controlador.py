from datetime import datetime


class ControladorCerradura:
    def __init__(self, max_intentos=3, pin_inicial="1410"):
        self.puerta_abierta = False
        self.intentos_fallidos = 0
        self.max_intentos = max_intentos
        self.bloqueado = False
        self.pin_actual = pin_inicial
        self.ultimo_metodo = "SISTEMA"
        self.registros = [
            (self._hora_actual(), "SISTEMA", "Sistema inicializado", "AUTORIZADO"),
        ]

    def _hora_actual(self):
        return datetime.now().strftime("%H:%M:%S")

    def _registrar(self, metodo, detalle, estado):
        evento = (self._hora_actual(), metodo, detalle, estado)
        self.registros.insert(0, evento)
        return evento

    def registrar_evento_sistema(self, metodo, detalle, estado="AUTORIZADO"):
        return self._registrar(metodo, detalle, estado)

    def cambiar_pin(self, nuevo_pin):
        pin_limpio = (nuevo_pin or "").strip()
        if len(pin_limpio) != 4 or not pin_limpio.isdigit():
            reg = self._registrar(
                "CONFIGURACIÓN",
                "Intento de PIN inválido (debe tener 4 dígitos)",
                "DENEGADO",
            )
            return False, "El PIN debe tener exactamente 4 dígitos numéricos.", reg

        self.pin_actual = pin_limpio
        self.ultimo_metodo = "CONFIGURACIÓN"
        reg = self._registrar(
            "CONFIGURACIÓN",
            "PIN maestro actualizado (enviado a cerradura)",
            "AUTORIZADO",
        )
        return True, None, reg

    def reiniciar_teclado(self):
        self.intentos_fallidos = 0
        self.bloqueado = False
        self.ultimo_metodo = "TECLADO"

    def procesar_mensaje_mqtt(self, mensaje_texto, activar_alarma=True):
        texto = (mensaje_texto or "").strip()
        upper = texto.upper()

        if "DESBLOQUE" in upper or "TECLADO DESBLOQUEADO" in upper:
            self.intentos_fallidos = 0
            self.bloqueado = False
            self.ultimo_metodo = "TECLADO"
            return self._registrar("TECLADO", texto, "AUTORIZADO")

        if "RFID" in upper:
            if any(k in upper for k in ("DENEGAD", "NO AUTORIZ", "INVALID", "INVÁLID", "RECHAZ")):
                self.ultimo_metodo = "RFID"
                return self._registrar("RFID", texto, "DENEGADO")
            if any(k in upper for k in ("CONCED", "AUTORIZ", "VALID", "VÁLID", "ABIERT", "ACCESO")):
                self.puerta_abierta = True
                self.intentos_fallidos = 0
                self.bloqueado = False
                self.ultimo_metodo = "RFID"
                return self._registrar("RFID", texto, "AUTORIZADO")

        if "BLOQUE" in upper:
            if activar_alarma:
                self.bloqueado = True
                self.intentos_fallidos = max(self.intentos_fallidos, self.max_intentos)
            self.ultimo_metodo = "TECLADO"
            return self._registrar("TECLADO", texto, "DENEGADO")

        if any(
            k in upper
            for k in ("PIN INCORRECT", "CLAVE INCORRECT", "INCORRECT", "INTENTO FALLID", "ERROR PIN")
        ):
            self.intentos_fallidos += 1
            self.ultimo_metodo = "TECLADO"
            if activar_alarma and self.intentos_fallidos >= self.max_intentos:
                self.bloqueado = True
                return self._registrar(
                    "TECLADO",
                    f"{texto} — Bloqueo activado ({self.intentos_fallidos}/{self.max_intentos})",
                    "DENEGADO",
                )
            return self._registrar(
                "TECLADO",
                f"{texto} ({self.intentos_fallidos}/{self.max_intentos})",
                "DENEGADO",
            )

        if "ABIERTA" in upper or "ABIERTO" in upper:
            origen = "MQTT"
            if "TECLADO" in upper or "PIN" in upper:
                origen = "TECLADO"
                self.intentos_fallidos = 0
                self.bloqueado = False
            elif "CONSOLA" in upper:
                origen = "CONSOLA"
            self.puerta_abierta = True
            self.ultimo_metodo = origen
            return self._registrar(origen, texto, "AUTORIZADO")

        if "CERRADA" in upper or "CERRADO" in upper:
            origen = "MQTT"
            if "SENSOR" in upper or "BOTON" in upper or "BOTÓN" in upper:
                origen = "SENSOR PUERTA"
            elif "CONSOLA" in upper:
                origen = "CONSOLA"
            self.puerta_abierta = False
            self.ultimo_metodo = origen
            return self._registrar(origen, texto, "AUTORIZADO")

        if "PIN ACTUALIZADO" in upper or "CLAVE ACTUALIZADA" in upper:
            self.ultimo_metodo = "CONFIGURACIÓN"
            return self._registrar("CONFIGURACIÓN", texto, "AUTORIZADO")

        return self._registrar("MQTT", texto, "AUTORIZADO")