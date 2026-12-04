from pathlib import Path
from queue import Empty, Queue
import threading
import time
import flet as ft
from estilos import *
from controlador import ControladorCerradura
from puente_mqtt import PuenteMQTTFlet
from tablas import crear_tabla, agregar_fila_tabla
from vistas import (
    crear_vista_dashboard,
    crear_vista_hardware,
    crear_vista_registros,
    crear_vista_configuracion,
)
from navegacion import crear_navegacion


def main(page: ft.Page):
    ctrl = ControladorCerradura(max_intentos=3, pin_inicial="1410")
    cola_eventos = Queue()
    activo = {"running": True}

    def cambiar_seccion(e):
        indice = e.control.selected_index
        area_principal.content = vistas[indice]
        area_principal.update()
        page.update()

    controles_kpi = {
        "valor_estado": ft.Text("CERRADA", size=26, weight=ft.FontWeight.BOLD, color=ROJO),
        "icono_estado": ft.Icon(ft.Icons.LOCK, color=ROJO, size=32),
        "valor_intentos": ft.Text("0 / 3", size=26, weight=ft.FontWeight.BOLD, color=VERDE),
        "icono_intentos": ft.Icon(ft.Icons.SHIELD, color=VERDE, size=32),
        "valor_metodo": ft.Text("SISTEMA", size=26, weight=ft.FontWeight.BOLD, color=TEXTO),
        "icono_metodo": ft.Icon(ft.Icons.NFC, color=VERDE, size=32),
        "estado_mqtt": ft.Text(
            "MQTT: CONECTANDO...", size=13, weight=ft.FontWeight.BOLD, color=AMARILLO
        ),
    }

    barra_intentos = ft.ProgressBar(value=0.0, color=VERDE, bgcolor=PANEL_2)
    lbl_rango_intentos = ft.Text("0% del umbral de bloqueo (0 / 3 intentos)", color=TEXTO_SEC)

    txt_nuevo_pin = ft.TextField(
        label="Nuevo PIN (4 dígitos)",
        password=True,
        can_reveal_password=True,
        max_length=4,
        border=ft.OutlineInputBorder(),
        width=220,
    )
    lbl_estado_pin = ft.Text("PIN actual configurado: ****", size=13, color=TEXTO_SEC)
    switch_alarmas = ft.Switch(
        label="Activar bloqueo automático por intentos fallidos",
        value=True,
        active_color=VERDE,
    )

    tabla_dashboard = crear_tabla(ctrl.registros)
    tabla_completa, vista_registros = crear_vista_registros(ctrl.registros)

    puente = {"mqtt": None}

    def _refrescar_controles():
        for c in (
            controles_kpi["valor_estado"],
            controles_kpi["icono_estado"],
            controles_kpi["valor_intentos"],
            controles_kpi["icono_intentos"],
            controles_kpi["valor_metodo"],
            controles_kpi["estado_mqtt"],
            barra_intentos,
            lbl_rango_intentos,
            tabla_dashboard,
            tabla_completa,
        ):
            try:
                c.update()
            except Exception:
                pass
        try:
            page.update()
        except Exception:
            pass

    def sincronizar_vista(registro=None):
        if registro is not None:
            agregar_fila_tabla(tabla_dashboard, registro, limite=6)
            agregar_fila_tabla(tabla_completa, registro)

        abierta = ctrl.puerta_abierta
        controles_kpi["valor_estado"].value = "ABIERTA" if abierta else "CERRADA"
        controles_kpi["valor_estado"].color = VERDE if abierta else ROJO
        controles_kpi["icono_estado"].name = ft.Icons.LOCK_OPEN if abierta else ft.Icons.LOCK
        controles_kpi["icono_estado"].color = VERDE if abierta else ROJO
        controles_kpi["valor_metodo"].value = ctrl.ultimo_metodo

        intentos = ctrl.intentos_fallidos
        max_int = ctrl.max_intentos
        color_seg = ROJO if ctrl.bloqueado else (AMARILLO if intentos > 0 else VERDE)

        texto_intentos = f"{intentos} / {max_int}" + (" (BLOQUEADO)" if ctrl.bloqueado else "")
        controles_kpi["valor_intentos"].value = texto_intentos
        controles_kpi["valor_intentos"].color = color_seg
        barra_intentos.value = min(intentos / max_int, 1.0)
        barra_intentos.color = color_seg
        lbl_rango_intentos.value = (
            f"{int(min(intentos / max_int, 1.0) * 100)}% del umbral de bloqueo "
            f"({intentos} / {max_int} intentos)"
        )
        _refrescar_controles()

    def _aplicar_evento_en_ui(tipo, payload):
        if tipo == "conexion":
            conectado = payload
            controles_kpi["estado_mqtt"].value = (
                "MQTT: CONECTADO" if conectado else "MQTT: RECONECTANDO..."
            )
            controles_kpi["estado_mqtt"].color = VERDE if conectado else AMARILLO
            if conectado:
                reg = ctrl.registrar_evento_sistema(
                    "MQTT", "Conectado al broker", "AUTORIZADO"
                )
                sincronizar_vista(reg)
            else:
                _refrescar_controles()
        elif tipo == "mensaje":
            _, mensaje_texto = payload
            reg = ctrl.procesar_mensaje_mqtt(
                mensaje_texto, activar_alarma=switch_alarmas.value
            )
            sincronizar_vista(reg)

    def _consumidor_cola():
        while activo["running"]:
            hubo_cambio = False
            while True:
                try:
                    tipo, payload = cola_eventos.get_nowait()
                    _aplicar_evento_en_ui(tipo, payload)
                    hubo_cambio = True
                except Empty:
                    break
            if not hubo_cambio:
                time.sleep(0.08)

    def al_recibir_mqtt(topico, mensaje_texto):
        cola_eventos.put(("mensaje", (topico, mensaje_texto)))

    def al_cambiar_conexion_mqtt(conectado):
        cola_eventos.put(("conexion", conectado))

    def on_abrir(e):
        enviado = puente["mqtt"].enviar_comando("ABRIR") if puente["mqtt"] else False
        if not enviado:
            reg = ctrl.registrar_evento_sistema(
                "MQTT", "No hay conexión con el broker para enviar ABRIR", "DENEGADO"
            )
            sincronizar_vista(reg)

    def on_cerrar(e):
        enviado = puente["mqtt"].enviar_comando("CERRAR") if puente["mqtt"] else False
        if not enviado:
            reg = ctrl.registrar_evento_sistema(
                "MQTT", "No hay conexión con el broker para enviar CERRAR", "DENEGADO"
            )
            sincronizar_vista(reg)

    def on_establecer_pin(e):
        valido, msg_error, reg = ctrl.cambiar_pin(txt_nuevo_pin.value)
        txt_nuevo_pin.error_text = msg_error if not valido else None
        if valido:
            nuevo = txt_nuevo_pin.value.strip()
            enviado = puente["mqtt"].enviar_comando(f"PIN:{nuevo}") if puente["mqtt"] else False
            txt_nuevo_pin.value = ""
            if enviado:
                lbl_estado_pin.value = "PIN actual configurado: **** (Enviado a cerradura)"
                lbl_estado_pin.color = VERDE
            else:
                lbl_estado_pin.value = "PIN guardado en panel (sin conexión MQTT con ESP32)"
                lbl_estado_pin.color = AMARILLO
        sincronizar_vista(reg)

    def on_reiniciar_teclado(e):
        ctrl.reiniciar_teclado()
        enviado = puente["mqtt"].enviar_comando("DESBLOQUEAR") if puente["mqtt"] else False
        detalle = (
            "Acceso por teclado reiniciado y comando DESBLOQUEAR enviado"
            if enviado
            else "Acceso por teclado reiniciado en panel (sin conexión MQTT con ESP32)"
        )
        reg = ctrl.registrar_evento_sistema("TECLADO", detalle, "AUTORIZADO")
        sincronizar_vista(reg)

    def al_cerrar_ventana(e):
        activo["running"] = False
        if puente["mqtt"]:
            puente["mqtt"].detener()

    page.on_disconnect = al_cerrar_ventana
    page.window.width = 1200
    page.window.height = 720
    page.bgcolor = FONDO
    page.window.min_height = 600
    page.window.min_width = 900
    page.title = "Cerradura Inteligente - Panel de Control"
    page.theme_mode = ft.ThemeMode.DARK

    ruta_logo = Path(__file__).parent / "assets" / "logo.png"
    logo = (
        ft.Image(src="logo.png", width=110, height=110, fit=ft.BoxFit.CONTAIN)
        if ruta_logo.exists()
        else ft.Icon(ft.Icons.SECURITY, color=VERDE, size=48)
    )

    callbacks = {
        "abrir": on_abrir,
        "cerrar": on_cerrar,
    }
    btn_pin = ft.Button(
        content="Establecer PIN",
        icon=ft.Icons.KEY,
        bgcolor=VERDE,
        color=FONDO,
        on_click=on_establecer_pin,
    )

    vistas = [
        crear_vista_dashboard(controles_kpi, callbacks, tabla_dashboard),
        crear_vista_hardware(barra_intentos, lbl_rango_intentos, on_reiniciar_teclado),
        vista_registros,
        crear_vista_configuracion(txt_nuevo_pin, btn_pin, lbl_estado_pin, switch_alarmas),
    ]

    area_principal = ft.Container(
        expand=True,
        padding=30,
        content=vistas[0],
    )

    navegacion = crear_navegacion(cambiar_seccion, logo)

    barra_lateral = ft.Container(
        width=230,
        bgcolor=PANEL,
        padding=20,
        border_radius=15,
        content=navegacion,
    )

    page.add(
        ft.Row(
            expand=True,
            spacing=0,
            controls=[barra_lateral, area_principal],
        )
    )

    threading.Thread(target=_consumidor_cola, daemon=True).start()

    cliente_mqtt = PuenteMQTTFlet(
        broker="broker.hivemq.com",
        puerto=1883,
        topic_publicar="Prueba/suscribir_servo",
        topic_suscribir="prueba/103_servo",
        on_mensaje=al_recibir_mqtt,
        on_estado_conexion=al_cambiar_conexion_mqtt,
    )
    puente["mqtt"] = cliente_mqtt
    cliente_mqtt.iniciar()


ft.run(main, assets_dir="assets")