import threading
import time
import uuid
import paho.mqtt.client as mqtt


class PuenteMQTTFlet:
    def __init__(
        self,
        broker="broker.emqx.io",
        puerto=1883,
        topic_publicar="Prueba/suscribir_servo",
        topic_suscribir="prueba/103_servo",
        on_mensaje=None,
        on_estado_conexion=None,
    ):
        self.broker = broker
        self.puerto = puerto
        self.topic_publicar = topic_publicar
        self.topic_suscribir = topic_suscribir
        self.on_mensaje = on_mensaje
        self.on_estado_conexion = on_estado_conexion

        self.conectado = False
        self._detener = False
        self._hilo = None

        client_id = f"flet_cerradura_{uuid.uuid4().hex[:8]}"
        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            clean_session=True,
        )
        self._client.on_connect = self._al_conectar
        self._client.on_disconnect = self._al_desconectar
        self._client.on_message = self._al_recibir_mensaje
        self._client.reconnect_delay_set(min_delay=1, max_delay=5)

    def _al_conectar(self, client, userdata, flags, reason_code, properties=None):
        codigo = getattr(reason_code, "value", reason_code)
        ok = codigo == 0 or str(reason_code) == "0"
        self.conectado = ok
        if ok:
            client.subscribe(self.topic_suscribir, qos=1)
        if self.on_estado_conexion:
            self.on_estado_conexion(self.conectado)

    def _al_desconectar(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.conectado = False
        if self.on_estado_conexion:
            self.on_estado_conexion(self.conectado)

    def _al_recibir_mensaje(self, client, userdata, msg):
        texto = msg.payload.decode(errors="ignore").strip()
        if self.on_mensaje:
            self.on_mensaje(msg.topic, texto)

    def iniciar(self):
        if self._hilo and self._hilo.is_alive():
            return
        self._detener = False
        self._hilo = threading.Thread(target=self._bucle_conexion, daemon=True)
        self._hilo.start()

    def _bucle_conexion(self):
        while not self._detener:
            try:
                self._client.connect(self.broker, self.puerto, keepalive=60)
                self._client.loop_forever(retry_first_connection=True)
            except Exception:
                self.conectado = False
                if self.on_estado_conexion:
                    self.on_estado_conexion(False)
            if not self._detener:
                time.sleep(1)

    def enviar_comando(self, comando):
        if not self.conectado:
            return False
        try:
            info = self._client.publish(
                self.topic_publicar, comando.strip().upper(), qos=1
            )
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception:
            self.conectado = False
            return False

    def detener(self):
        self._detener = True
        try:
            self._client.disconnect()
        except Exception:
            pass