# Sistema de Control de Acceso Inteligente con ESP32

Proyecto de cerradura inteligente multi-modal desarrollado en MicroPython utilizando un microcontrolador ESP32 (simulado en Wokwi) conectado en tiempo real mediante protocolo MQTT a una interfaz gráfica de supervisión y control desarrollada en Python con **Flet**. El sistema integra múltiples métodos de autenticación local (teclado matricial y tarjetas RFID), detección física de cierre mediante sensor de puerta y conectividad IoT bidireccional.

---

## Componentes Utilizados

- **Microcontrolador:** ESP32 NodeMCU (MicroPython / simulación en Wokwi).
- **Lector RFID:** MFRC522 (Interfaz SPI).
- **Teclado Matricial:** 4x4 (Para autenticación local por PIN).
- **Sensor de Puerta:** Pulsador / sensor de contacto conectado en `PULL_UP` (GPIO 15) para detectar cierre físico automático.
- **Actuador:** Servomotor controlado por PWM (`duty_u16`, simulando el mecanismo de bloqueo/cerrojo del pestillo).
- **Conectividad:** Módulo Wi-Fi interno del ESP32 (`STA_IF`) y broker MQTT público (`broker.emqx.io`, con soporte dinámico para cambio de broker desde la interfaz).
- **Interfaz Gráfica:** Aplicación de escritorio/web desarrollada en Python con **Flet** y cliente **Paho-MQTT**.

---

## Funcionalidades Implementadas

### 1. Autenticación Local por PIN (Teclado Matricial 4x4)
- Ingreso de contraseña de 4 dígitos mediante el teclado matricial (`teclado.py`).
- Sistema de seguridad con bloqueo tras 3 intentos fallidos consecutivos (`MAX_INTENTOS = 3`).
- Notificación inmediata vía MQTT de cada intento fallido y de la alerta de bloqueo del sistema.

### 2. Autenticación por Tarjeta / Llavero RFID
- Lectura de UID único mediante protocolo SPI (`mfrc522.py`).
- Validación contra tarjeta maestra autorizada (`TARJETA_AUTORIZADA`) con apertura automática y reseteo del contador de intentos fallidos del teclado.
- Publicación de eventos de acceso concedido o RFID denegado con su respectivo UID.

### 3. Sensor Físico de Puerta y Consola Serial
- Detección con antirrebote (*debounce*) del cierre físico de la puerta, regresando el servomotor a `0°` y notificando el cambio de estado al dashboard.
- Soporte para comandos locales por consola serial (`ABRIR` / `CERRAR`).

### 4. Control Remoto y Monitoreo IoT vía MQTT + Interfaz Flet
- **Comandos Remotos (Flet $\rightarrow$ ESP32):**
  - `ABRIR`: Abre la cerradura (`90°`).
  - `CERRAR`: Cierra la cerradura (`0°`).
  - `DESBLOQUEAR`: Reinicia el bloqueo del teclado tras 3 intentos fallidos.
  - `PIN:xxxx`: Actualiza de forma remota la clave maestra de 4 dígitos en el firmware.
- **Monitoreo en Tiempo Real (ESP32 $\rightarrow$ Flet):**
  - Publicación automática de estados, alertas de seguridad, intentos fallidos, accesos por teclado/RFID y eventos del sensor.
  - Visualización en vivo en la interfaz Flet mediante KPIs, indicadores de estado, tabla de historial de eventos y cambio dinámico de broker MQTT.

---

## Arquitectura del Proyecto

### Firmware ESP32 (MicroPython)
- `config.py`: Configuración centralizada de pines (servo, RFID SPI, sensor de puerta), credenciales Wi-Fi, broker/tópicos MQTT, clave maestra, tarjeta autorizada y límite de intentos.
- `red.py`: Gestión de conexión a la red Wi-Fi.
- `cliente_mqtt.py`: Cliente MQTT sobre `umqtt.simple` para conexión, suscripción, publicación y revisión de mensajes entrantes.
- `cerradura.py`: Lógica funcional directa del actuador y reglas de acceso (`mover_servo`, `inicializar_cerradura`, `abrir_puerta_manual`, `cerrar_puerta_manual`, `cerrar_por_sensor_puerta`, `abrir_por_acceso`, `validar_pin`, `validar_rfid`, `desbloquear_sistema` y `actualizar_pin_maestro`).
- `teclado.py`: Escaneo matricial 4x4 y lectura de teclas.
- `mfrc522.py`: Controlador del lector RFID MFRC522.
- `main.py`: Orquestación del bucle principal del ESP32 (teclado, RFID, sensor, reconexión/lectura MQTT y consola serial).

### Interfaz Gráfica y Puente de Red (Flet)
- `puente_mqtt.py`: Puente MQTT ejecutado en un hilo secundario (`daemon=True`) con identificador único por sesión (`uuid.uuid4()`), callbacks de conexión/desconexión/recepción (`_al_conectar`, `_al_desconectar`, `_al_recibir_mensaje`), reconexión estable y cambio de broker.
- `controlador.py`: Procesamiento de mensajes entrantes del broker, actualización del estado lógico de la cerradura (abierta/cerrada, bloqueada, intentos fallidos, último método de acceso) y registro de historial.
- `main.py` / `vistas.py` / `tablas.py` / `navegacion.py` / `estilos.py`: Interfaz de usuario en Flet sincronizada mediante una cola segura entre hilos (`Queue`) para actualizar KPIs, alertas y controles sin bloquear la UI.

---

## Evolución del Proyecto y Seguimiento de Entregas

### Parcial 2: Desarrollo del Firmware Base e Integración de Hardware
- **Trabajo realizado:** Se partió de ejemplos individuales suministrados en clase (lectura de sensores, control de servomotor por PWM, teclado matricial, lector RFID y comunicación básica por MQTT) y se unificaron en una arquitectura funcional para el ESP32.
- **Observaciones del profesor:**
  1. Mejorar la organización y modularización del código (separando configuración, red, MQTT, periféricos y lógica de cerradura).
  2. Mantener un historial adecuado de **commits** en GitHub que refleje el avance progresivo del desarrollo (ya que inicialmente se había realizado un único commit).
- **Acciones tomadas:** Se reorganizó el firmware en módulos independientes (`config.py`, `red.py`, `cliente_mqtt.py`, `cerradura.py`, `teclado.py`, `main.py`) y se adoptó el registro incremental de cambios en el repositorio.

### Parcial 3: Diseño y Construcción de la Interfaz Gráfica en Flet
- **Trabajo realizado:** Desarrollo progresivo de la interfaz de supervisión y control en Flet:
  1. Construcción de la estructura base y navegación de pantallas.
  2. Aplicación de identidad visual, paleta de colores y estilos (`estilos.py`).
  3. Incorporación de tarjetas de indicadores clave (**KPIs**) y tablas de registros (`tablas.py`).
  4. Implementación de simulaciones locales en la interfaz para validar el flujo visual de eventos antes de enlazar el hardware real/simulado.
- **Observaciones del profesor:**
  1. Evaluación positiva del avance funcional y visual de la interfaz.
  2. Solicitud de **actualizar el archivo `README`** del repositorio para documentar de forma completa todos los avances realizados hasta esa etapa.

### Entrega Final (Último Parcial): Correcciones e Integración Total (Flet + Wokwi/ESP32)
- **Trabajo realizado:**
  1. Aplicación de las correcciones indicadas por el profesor, preservando la simplicidad y claridad de la lógica funcional del firmware (`cerradura.py` y `teclado.py`) sin introducir abstracciones innecesarias.
  2. Eliminación de las simulaciones aisladas de la interfaz para conectar **Flet directamente con el firmware en Wokwi/ESP32** mediante el broker MQTT.
  3. Implementación de `puente_mqtt.py` con manejo de hilos en segundo plano, cola de eventos (`Queue`) para sincronización segura con la UI, reconexión estable y soporte para cambio de broker en caliente.
  4. Incorporación de los comandos remotos completos (`ABRIR`, `CERRAR`, `DESBLOQUEAR` y `PIN:xxxx`) y actualización integral de esta documentación (`README`).