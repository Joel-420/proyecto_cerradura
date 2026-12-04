from machine import Pin, SPI
import time
import sys
import select

from config import (
    SPI_ID,
    SPI_BAUDRATE,
    PIN_SCK,
    PIN_MOSI,
    PIN_MISO,
    PIN_RFID_CS,
    PIN_RFID_RST,
    PIN_SENSOR_PUERTA,
    WIFI_SSID,
    WIFI_PASS,
    BROKER_MQTT,
    ID_CLIENTE_MQTT,
    TOPIC_PUBLICAR,
    TOPIC_SUSCRIBIR,
)
from red import conectar
from cliente_mqtt import ClienteMQTT
from teclado import leer_teclado
import mfrc522
import cerradura
from cerradura import (
    inicializar_cerradura,
    abrir_puerta_manual,
    cerrar_puerta_manual,
    cerrar_por_sensor_puerta,
    desbloquear_sistema,
    actualizar_pin_maestro,
    validar_pin,
    validar_rfid,
)

spi = SPI(
    SPI_ID,
    baudrate=SPI_BAUDRATE,
    polarity=0,
    phase=0,
    sck=Pin(PIN_SCK),
    mosi=Pin(PIN_MOSI),
    miso=Pin(PIN_MISO),
)
rdr = mfrc522.MFRC522(spi, cs_pin=PIN_RFID_CS, rst_pin=PIN_RFID_RST)
rdr.init()

sensor_puerta = Pin(PIN_SENSOR_PUERTA, Pin.IN, Pin.PULL_UP)

serial = select.poll()
serial.register(sys.stdin, select.POLLIN)

intentos_actual = ""
mqtt = None
ultimo_estado_sensor = 1
ultimo_tiempo_sensor = 0


def manejar_mqtt(topico, mensaje):
    global intentos_actual
    comando_raw = mensaje.decode().strip()
    comando = comando_raw.upper()
    print("Comando recibido por MQTT:", comando_raw)

    if comando == "ABRIR":
        abrir_puerta_manual(mqtt, TOPIC_PUBLICAR, "MQTT")
    elif comando == "CERRAR":
        cerrar_puerta_manual(mqtt, TOPIC_PUBLICAR, "MQTT")
    elif comando == "DESBLOQUEAR":
        intentos_actual = ""
        desbloquear_sistema(mqtt, TOPIC_PUBLICAR)
    elif comando.startswith("PIN:"):
        nuevo_pin = comando_raw.split(":", 1)[1].strip()
        if len(nuevo_pin) == 4 and nuevo_pin.isdigit():
            intentos_actual = ""
            actualizar_pin_maestro(nuevo_pin, mqtt, TOPIC_PUBLICAR)
        else:
            print("PIN inválido. Debe tener 4 dígitos numéricos.")
    else:
        print("Comando no reconocido. Use 'ABRIR', 'CERRAR', 'DESBLOQUEAR' o 'PIN:xxxx'.")


def inicializar_mqtt():
    global mqtt
    conectar(WIFI_SSID, WIFI_PASS)
    mqtt = ClienteMQTT(ID_CLIENTE_MQTT, BROKER_MQTT)
    mqtt.conectar()
    mqtt.suscribirse(TOPIC_SUSCRIBIR, manejar_mqtt)
    mqtt.publicar(TOPIC_PUBLICAR, "Cerradura inteligente conectada y lista")


def reconectar_mqtt_si_hace_falta():
    global mqtt
    try:
        conectar(WIFI_SSID, WIFI_PASS)
        mqtt = ClienteMQTT(ID_CLIENTE_MQTT, BROKER_MQTT)
        mqtt.conectar()
        mqtt.suscribirse(TOPIC_SUSCRIBIR, manejar_mqtt)
        print("Reconexión MQTT exitosa.")
    except Exception as e:
        print("Error reconectando MQTT:", e)
        time.sleep_ms(500)


def procesar_teclado():
    global intentos_actual
    tecla = leer_teclado()
    if tecla is None or tecla.strip() == "":
        return

    intentos_actual += tecla
    print(f"Tecla presionada: {tecla}")

    if len(intentos_actual) == len(cerradura.CLAVE_MAESTRA):
        validar_pin(intentos_actual, mqtt, TOPIC_PUBLICAR)
        intentos_actual = ""


def procesar_rfid():
    stat, _ = rdr.request(rdr.REQIDL)
    if stat != rdr.OK:
        return

    stat, raw_uid = rdr.anticoll()
    if stat != rdr.OK or not raw_uid:
        return

    uid_str = "".join("%02x" % x for x in raw_uid)
    print(f"¡Tarjeta RFID detectada! UID: {uid_str}")
    validar_rfid(uid_str, mqtt, TOPIC_PUBLICAR)
    time.sleep(1)


def procesar_sensor_puerta():
    global ultimo_estado_sensor, ultimo_tiempo_sensor

    estado_actual = sensor_puerta.value()
    ahora = time.ticks_ms()

    if estado_actual == 0 and ultimo_estado_sensor == 1:
        if time.ticks_diff(ahora, ultimo_tiempo_sensor) > 400:
            ultimo_tiempo_sensor = ahora
            cerrar_por_sensor_puerta(mqtt, TOPIC_PUBLICAR)

    ultimo_estado_sensor = estado_actual


def procesar_consola():
    if not serial.poll(0):
        return

    mensaje = sys.stdin.readline().strip().upper()
    if mensaje == "ABRIR":
        abrir_puerta_manual(mqtt, TOPIC_PUBLICAR, "Consola")
        print("Cerradura abierta desde consola local.")
    elif mensaje == "CERRAR":
        cerrar_puerta_manual(mqtt, TOPIC_PUBLICAR, "Consola")
        print("Cerradura cerrada desde consola local.")


def main():
    inicializar_cerradura()
    inicializar_mqtt()

    print("==========================================")
    print(" Cerradura Inteligente: Teclado + RFID + MQTT")
    print("==========================================")

    while True:
        procesar_teclado()
        procesar_rfid()
        procesar_sensor_puerta()
        try:
            mqtt.revizarmensaje()
        except Exception:
            reconectar_mqtt_si_hace_falta()
        procesar_consola()
        time.sleep_ms(20)


main()