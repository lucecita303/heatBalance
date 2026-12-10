# heatBalance — ThermoPC

## Descripción del proyecto

heatBalance es una aplicación de escritorio desarrollada en Python que permite estimar las temperaturas de equilibrio de la CPU y la GPU de un computador mediante un sistema de ecuaciones lineales y métodos numéricos iterativos.

El proyecto fue desarrollado para la asignatura de Algoritmos Numéricos, aplicando una arquitectura de software de cinco capas.

## Objetivo

Estimar el comportamiento térmico de los componentes de un computador a partir de la temperatura ambiente y los porcentajes de utilización de la CPU y la GPU.

## Funcionalidades

- Interfaz gráfica con tema claro y oscuro.
- Configuración de temperatura ambiente y uso de CPU y GPU.
- Validación de parámetros de entrada.
- Construcción automática del sistema de ecuaciones.
- Resolución mediante Gauss-Seidel.
- Visualización del historial de iteraciones.
- Gráfica de convergencia.
- Alertas de temperaturas críticas estimadas.
- Exportación de resultados en formatos CSV, TXT y PNG.
- Gestión de errores y casos sin convergencia.

## Arquitectura del software

El proyecto está organizado en cinco capas, cada una con responsabilidades independientes.

| Capa | Responsabilidad |
| --- | --- |
| Capa 1 - Interfaz | Captura de datos y presentación de resultados. |
| Capa 2 - Control | Validación, coordinación y gestión de errores. |
| Capa 3 - Traducción | Construcción del sistema de ecuaciones lineales. |
| Capa 4 - Métodos | Resolución matemática del sistema. |
| Capa 5 - Servicios | Exportación de resultados y generación de gráficas. |

## Modelo matemático

El comportamiento térmico se representa mediante un sistema $AX = B$.

$$
\begin{bmatrix}
1.00 & -0.08 \\
-0.10 & 1.00
\end{bmatrix}
\begin{bmatrix}
T_{\mathrm{CPU}} \\
T_{\mathrm{GPU}}
\end{bmatrix}
=
\begin{bmatrix}
0.92\,T_a + 0.45\,U_c \\
0.90\,T_a + 0.50\,U_g
\end{bmatrix}
$$

- $T_a$ es la temperatura ambiente en grados Celsius.
- $U_c$ es el porcentaje de utilización de la CPU.
- $U_g$ es el porcentaje de utilización de la GPU.
- $T_{\mathrm{CPU}}$ es la temperatura de equilibrio estimada de la CPU.
- $T_{\mathrm{GPU}}$ es la temperatura de equilibrio estimada de la GPU.

## Método numérico seleccionado

La capa de métodos implementa cuatro algoritmos iterativos.

- Jacobi.
- Gauss-Seidel.
- SOR.
- SSOR.

Para el funcionamiento definitivo de la aplicación se seleccionó Gauss-Seidel, debido a su capacidad de utilizar inmediatamente los valores actualizados durante cada iteración y a que la matriz del modelo es estrictamente diagonalmente dominante.

Los demás métodos se conservan para pruebas y comparaciones.

## Estructura del proyecto

```text
heatBalance/
├── capa1_interfaz/
├── capa2_control/
├── capa3_traduccion/
├── capa4_metodo/
├── capa5_servicios/
├── docs/
├── resultados/
├── test/
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Tecnologías utilizadas

- Python.
- Tkinter y CustomTkinter.
- Matplotlib.
- Unittest.
- Git y GitHub.

## Lectura automática del hardware

La aplicación permite consultar los porcentajes de utilización de la CPU y la GPU mediante el botón **Leer datos del equipo**.

### Implementación

- Lectura de la CPU mediante la biblioteca `psutil`.
- Lectura de la GPU mediante los contadores de rendimiento de Windows.
- Procesamiento en segundo plano mediante `threading`.
- Actualización automática de los campos de entrada.
- Prevención de consultas simultáneas.
- Gestión de datos no disponibles.

La utilización de GPU se estima a partir del motor gráfico con mayor actividad.

La temperatura ambiente debe introducirse manualmente, ya que requiere un sensor externo para su medición real.

Los datos obtenidos se utilizan como entradas del modelo matemático resuelto mediante Gauss-Seidel.

## Monitoreo en vivo

El botón **Monitoreo en vivo** abre una ventana para comparar las temperaturas
estimadas por Gauss-Seidel con las lecturas de los sensores disponibles. Ingresa
la temperatura ambiente y el intervalo de lectura (de 1 a 60 segundos). Si
activas la calibración, la primera lectura disponible ajusta el punto de
partida del modelo; compara las muestras posteriores.

Si no hay sensor compatible, la app deja la temperatura real sin dato. La
lectura de temperatura real de GPU usa fuentes NVIDIA. La carga de CPU es
opcional, requiere un sensor de CPU y un intervalo de 1 a 5 segundos. Se
detiene al cerrar o detener el monitoreo, al llegar a 92 °C, si se pierde la
lectura del sensor o después de 3 minutos.

## Instalación

Clona el repositorio.

```bash
git clone https://github.com/lucecita303/heatBalance.git
```

Ingresa al directorio del proyecto.

```bash
cd heatBalance
```

Instala las dependencias.

```bash
python -m pip install -r requirements.txt
```

## Ejecución

Ejecuta la aplicación desde la raíz del proyecto.

```bash
python main.py
```

## Ejemplo de funcionamiento

**Datos de entrada**

| Parámetro | Valor |
| --- | --- |
| Temperatura ambiente | 25 °C |
| Uso de CPU | 70 % |
| Uso de GPU | 90 % |
| Tolerancia porcentual | 0.000001 |
| Máximo de iteraciones | 1000 |

**Resultados aproximados**

| Componente | Temperatura estimada |
| --- | --- |
| CPU | 60.38 °C |
| GPU | 73.54 °C |

## Pruebas automatizadas

Ejecuta las pruebas desde la raíz del proyecto.

```bash
python -m unittest discover -s test -v
```

Se verificaron satisfactoriamente 20 pruebas automatizadas relacionadas con los métodos numéricos, las validaciones de entrada, la integración del modelo matemático y los casos sin convergencia.

También se realizaron pruebas manuales de integración y exportación.

## Archivos de salida

Los resultados pueden exportarse al directorio `resultados/`.

| Archivo | Contenido |
| --- | --- |
| `historial.csv` | Historial de iteraciones. |
| `reporte.txt` | Resumen del cálculo. |
| `convergencia.png` | Gráfica de convergencia. |

Las nuevas exportaciones pueden sobrescribir archivos anteriores.

## Desarrollo colaborativo

El proyecto fue desarrollado mediante una distribución de responsabilidades por capas, utilizando ramas independientes de Git para facilitar el trabajo colaborativo y la integración del software.

## Contexto académico

| Dato | Detalle |
| --- | --- |
| Universidad | Universidad de Pamplona |
| Programa | Ingeniería de Sistemas |
| Asignatura | Algoritmos Numéricos |
| Año | 2026 |
