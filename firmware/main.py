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
from cerradura import (
    inicializar_cerradura,
    abrir_puerta_manual,
    cerrar_puerta_manual,
    cerrar_por_sensor_puerta,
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
    comando = mensaje.decode().strip().upper()
    print("Comando recibido por MQTT:", comando)

    if comando == "ABRIR":
        abrir_puerta_manual(mqtt, TOPIC_PUBLICAR, "MQTT")
    elif comando == "CERRAR":
        cerrar_puerta_manual(mqtt, TOPIC_PUBLICAR, "MQTT")
    else:
        print("Comando no reconocido. Use 'ABRIR' o 'CERRAR'.")


def inicializar_mqtt():
    global mqtt
    conectar(WIFI_SSID, WIFI_PASS)
    mqtt = ClienteMQTT(ID_CLIENTE_MQTT, BROKER_MQTT)
    mqtt.conectar()
    mqtt.suscribirse(TOPIC_SUSCRIBIR, manejar_mqtt)
    mqtt.publicar(TOPIC_PUBLICAR, "Cerradura inteligente conectada y lista")


def procesar_teclado():
    global intentos_actual
    tecla = leer_teclado()
    if tecla is None or tecla.strip() == "":
        return

    intentos_actual += tecla
    print(f"Tecla presionada: {tecla}")

    if len(intentos_actual) == 4:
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
        mqtt.revizarmensaje()
        procesar_consola()
        time.sleep_ms(20)


main()