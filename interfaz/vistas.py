import flet as ft
from estilos import *


def _crear_tarjeta_kpi(titulo, control_valor, control_icono):
    return ft.Container(
        expand=True,
        bgcolor=PANEL,
        border=ft.Border.all(1, BORDE),
        border_radius=14,
        padding=18,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text(titulo, size=13, color=TEXTO_SEC),
                        control_valor,
                    ],
                ),
                control_icono,
            ],
        ),
    )


def crear_vista_dashboard(controles_kpi, callbacks, tabla_dashboard):
    tarjeta_estado = _crear_tarjeta_kpi(
        "Estado de Cerradura",
        controles_kpi["valor_estado"],
        controles_kpi["icono_estado"],
    )
    tarjeta_intentos = _crear_tarjeta_kpi(
        "Intentos Fallidos",
        controles_kpi["valor_intentos"],
        controles_kpi["icono_intentos"],
    )
    tarjeta_metodo = _crear_tarjeta_kpi(
        "Último Método",
        controles_kpi["valor_metodo"],
        controles_kpi["icono_metodo"],
    )

    fila_kpis = ft.Row(
        spacing=16,
        controls=[tarjeta_estado, tarjeta_intentos, tarjeta_metodo],
    )

    btn_abrir = ft.Button(
        content="Abrir Cerradura",
        icon=ft.Icons.LOCK_OPEN,
        bgcolor=VERDE,
        color=FONDO,
        height=44,
        on_click=callbacks["abrir"],
    )
    btn_cerrar = ft.Button(
        content="Cerrar Cerradura",
        icon=ft.Icons.LOCK,
        bgcolor=ROJO,
        color=TEXTO,
        height=44,
        on_click=callbacks["cerrar"],
    )

    panel_control = ft.Container(
        bgcolor=PANEL,
        border=ft.Border.all(1, BORDE),
        border_radius=14,
        padding=20,
        content=ft.Column(
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "Control Remoto MQTT",
                            size=17,
                            weight=ft.FontWeight.BOLD,
                            color=TEXTO,
                        ),
                        controles_kpi["estado_mqtt"],
                    ],
                ),
                ft.Text(
                    "Envía comandos directos a la cerradura conectada al broker.",
                    size=13,
                    color=TEXTO_SEC,
                ),
                ft.Row(spacing=14, controls=[btn_abrir, btn_cerrar]),
            ],
        ),
    )

    panel_tabla = ft.Container(
        expand=True,
        bgcolor=PANEL,
        border=ft.Border.all(1, BORDE),
        border_radius=14,
        padding=20,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                ft.Text("Actividad Reciente", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[tabla_dashboard]),
            ],
        ),
    )

    return ft.Column(
        expand=True,
        spacing=20,
        controls=[
            ft.Text("Panel Principal", size=24, weight=ft.FontWeight.BOLD, color=TEXTO),
            fila_kpis,
            panel_control,
            panel_tabla,
        ],
    )


def crear_vista_hardware(barra_intentos, lbl_rango_intentos, on_reiniciar_teclado):
    btn_reiniciar_teclado = ft.Button(
        content="Reiniciar Acceso por Teclado",
        icon=ft.Icons.LOCK_RESET,
        bgcolor=VERDE,
        color=FONDO,
        height=42,
        on_click=on_reiniciar_teclado,
    )

    return ft.Column(
        expand=True,
        spacing=18,
        controls=[
            ft.Text("Hardware y Seguridad", size=24, weight=ft.FontWeight.BOLD, color=TEXTO),
            ft.Container(
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=20,
                content=ft.Column(
                    spacing=12,
                    controls=[
                        ft.Text("Umbral de Bloqueo por PIN", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                        barra_intentos,
                        lbl_rango_intentos,
                        btn_reiniciar_teclado,
                    ],
                ),
            ),
            ft.Container(
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=20,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Text("Dispositivos Integrados", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                        ft.Text("• Microcontrolador: ESP32 ", size=14, color=TEXTO_SEC),
                        ft.Text("• Actuador: Servomotor (0° cerrado / 90° abierto)", size=14, color=TEXTO_SEC),
                        ft.Text("• Lector RFID: MFRC522 ", size=14, color=TEXTO_SEC),
                        ft.Text("• Teclado matricial 4x4", size=14, color=TEXTO_SEC),
                        ft.Text("• Sensor de cierre físico: Botón", size=14, color=TEXTO_SEC),
                    ],
                ),
            ),
        ],
    )


def crear_vista_registros(registros_iniciales):
    from tablas import crear_tabla

    tabla = crear_tabla(registros_iniciales)
    vista = ft.Column(
        expand=True,
        spacing=16,
        controls=[
            ft.Text("Historial Completo de Eventos", size=24, weight=ft.FontWeight.BOLD, color=TEXTO),
            ft.Container(
                expand=True,
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=20,
                content=ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[tabla]),
            ),
        ],
    )
    return tabla, vista


def crear_vista_configuracion(txt_nuevo_pin, btn_pin, lbl_estado_pin, switch_alarmas):
    return ft.Column(
        expand=True,
        spacing=18,
        controls=[
            ft.Text("Configuración", size=24, weight=ft.FontWeight.BOLD, color=TEXTO),
            ft.Container(
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=20,
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Text("PIN Maestro Local", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                        ft.Row(spacing=12, controls=[txt_nuevo_pin, btn_pin]),
                        lbl_estado_pin,
                    ],
                ),
            ),
            ft.Container(
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=20,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text("Seguridad y Alertas", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                        switch_alarmas,
                    ],
                ),
            ),
        ],
    )