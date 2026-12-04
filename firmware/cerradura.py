from machine import Pin, PWM
import time
import config
from config import PIN_SERVO, CLAVE_MAESTRA, TARJETA_AUTORIZADA, MAX_INTENTOS

servo = PWM(Pin(PIN_SERVO), freq=50)
puerta_abierta = False
intentos_fallidos = 0


def mover_servo(angulo):
    duty = int(1638 + (angulo / 180) * (7864 - 1638))
    servo.duty_u16(duty)


def inicializar_cerradura():
    mover_servo(0)


def desbloquear_sistema(mqtt, topic_publicar):
    global intentos_fallidos
    intentos_fallidos = 0
    print("Sistema desbloqueado remotamente.")
    if mqtt and topic_publicar:
        mqtt.publicar(topic_publicar, "Teclado desbloqueado")


def actualizar_pin_maestro(nuevo_pin, mqtt, topic_publicar):
    global CLAVE_MAESTRA, intentos_fallidos
    CLAVE_MAESTRA = nuevo_pin
    config.CLAVE_MAESTRA = nuevo_pin
    intentos_fallidos = 0
    print("PIN maestro actualizado.")
    if mqtt and topic_publicar:
        mqtt.publicar(topic_publicar, "PIN actualizado en cerradura")


def abrir_puerta_manual(mqtt, topic_publicar, origen="MQTT"):
    global puerta_abierta
    mover_servo(90)
    puerta_abierta = True
    mqtt.publicar(topic_publicar, f"Estado: Cerradura ABIERTA ({origen})")


def cerrar_puerta_manual(mqtt, topic_publicar, origen="MQTT"):
    global puerta_abierta
    mover_servo(0)
    puerta_abierta = False
    mqtt.publicar(topic_publicar, f"Estado: Cerradura CERRADA ({origen})")


def cerrar_por_sensor_puerta(mqtt, topic_publicar):
    global puerta_abierta
    mover_servo(0)
    puerta_abierta = False
    print("Puerta cerrada físicamente (botón sensor activado).")
    mqtt.publicar(topic_publicar, "Estado: Cerradura CERRADA (Sensor puerta)")


def abrir_por_acceso(mqtt, topic_publicar, mensaje_mqtt):
    global puerta_abierta
    mover_servo(90)
    puerta_abierta = True
    mqtt.publicar(topic_publicar, mensaje_mqtt)


def validar_pin(pin_ingresado, mqtt, topic_publicar):
    global intentos_fallidos

    if intentos_fallidos >= MAX_INTENTOS:
        print("Sistema Bloqueado: Use el panel o app para desbloquear.")
        mqtt.publicar(topic_publicar, "Alerta: Intento con teclado bloqueado")
        return False

    if pin_ingresado == CLAVE_MAESTRA:
        print("¡Acceso concedido por Teclado! Abriendo...")
        intentos_fallidos = 0
        abrir_por_acceso(
            mqtt,
            topic_publicar,
            "Acceso concedido por Teclado (Abierto)",
        )
        return True

    intentos_fallidos += 1
    restantes = MAX_INTENTOS - intentos_fallidos
    print(f"Clave incorrecta. Intentos restantes: {restantes}")
    mqtt.publicar(topic_publicar, f"PIN incorrecto ({intentos_fallidos}/{MAX_INTENTOS})")

    if intentos_fallidos == MAX_INTENTOS:
        print("¡Bloqueado por seguridad!")
        mqtt.publicar(topic_publicar, "Alerta: Sistema bloqueado por 3 intentos fallidos")

    return False


def validar_rfid(uid_str, mqtt, topic_publicar):
    global intentos_fallidos

    if uid_str == TARJETA_AUTORIZADA:
        print("¡Acceso concedido por Tarjeta RFID! Abriendo...")
        intentos_fallidos = 0
        abrir_por_acceso(
            mqtt,
            topic_publicar,
            f"Acceso concedido por RFID UID:{uid_str}",
        )
        return True

    print("Tarjeta RFID no autorizada.")
    mqtt.publicar(topic_publicar, f"RFID denegado UID:{uid_str}")
    return False