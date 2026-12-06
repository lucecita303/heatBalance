\# heatBalance — ThermoPC



\## Descripción del proyecto



heatBalance es una aplicación de escritorio desarrollada en Python

que permite estimar las temperaturas de equilibrio de la CPU y la GPU

de un computador mediante un sistema de ecuaciones lineales y métodos

numéricos iterativos.



El proyecto fue desarrollado para la asignatura de Algoritmos Numéricos,

aplicando una arquitectura de software de cinco capas.



\## Objetivo



Estimar el comportamiento térmico de los componentes de un computador

a partir de la temperatura ambiente y los porcentajes de utilización

de la CPU y la GPU.



\## Funcionalidades



\- Interfaz gráfica con tema claro y oscuro.

\- Configuración de temperatura ambiente y uso de CPU y GPU.

\- Validación de parámetros de entrada.

\- Construcción automática del sistema de ecuaciones.

\- Resolución mediante Gauss-Seidel.

\- Visualización del historial de iteraciones.

\- Gráfica de convergencia.

\- Alertas de temperaturas críticas estimadas.

\- Exportación de resultados en formatos CSV, TXT y PNG.

\- Gestión de errores y casos sin convergencia.



\## Arquitectura del software



El proyecto está organizado en cinco capas, cada una con

responsabilidades independientes.



| Capa | Responsabilidad |

|------|-----------------|

| Capa 1 - Interfaz | Captura de datos y presentación de resultados. |

| Capa 2 - Control | Validación, coordinación y gestión de errores. |

| Capa 3 - Traducción | Construcción del sistema de ecuaciones lineales. |

| Capa 4 - Métodos | Resolución matemática del sistema. |

| Capa 5 - Servicios | Exportación de resultados y generación de gráficas. |



\## Modelo matemático



El comportamiento térmico se representa mediante un sistema AX = B:



&#x20;   | 1.00  -0.08 | | T\_CPU |   | 0.92\*Ta + 0.45\*Uc |

&#x20;   |             | |       | = |                   |

&#x20;   |-0.10   1.00 | | T\_GPU |   | 0.90\*Ta + 0.50\*Ug |



Donde:



\- Ta: temperatura ambiente en grados Celsius.

\- Uc: porcentaje de utilización de CPU.

\- Ug: porcentaje de utilización de GPU.

\- T\_CPU: temperatura de equilibrio estimada de CPU.

\- T\_GPU: temperatura de equilibrio estimada de GPU.



\## Método numérico seleccionado



La capa de métodos implementa cuatro algoritmos iterativos:



\- Jacobi.

\- Gauss-Seidel.

\- SOR.

\- SSOR.



Para el funcionamiento definitivo de la aplicación se seleccionó

Gauss-Seidel, debido a su capacidad de utilizar inmediatamente los

valores actualizados durante cada iteración y a que la matriz del

modelo es estrictamente diagonalmente dominante.



Los demás métodos se conservan para pruebas y comparaciones.



\## Estructura del proyecto



&#x20;   heatBalance/

&#x20;   ├── capa1\_interfaz/

&#x20;   ├── capa2\_control/

&#x20;   ├── capa3\_traduccion/

&#x20;   ├── capa4\_metodo/

&#x20;   ├── capa5\_servicios/

&#x20;   ├── docs/

&#x20;   ├── resultados/

&#x20;   ├── test/

&#x20;   ├── main.py

&#x20;   ├── requirements.txt

&#x20;   ├── .gitignore

&#x20;   └── README.md



\## Tecnologías utilizadas



\- Python.

\- Tkinter y CustomTkinter.

\- Matplotlib.

\- Unittest.

\- Git y GitHub.





\## Lectura automática del hardware



La aplicación permite consultar los porcentajes de utilización

de la CPU y la GPU mediante el botón "Leer datos del equipo".



\### Implementación



\- CPU: lectura mediante la biblioteca psutil.

\- GPU: consulta de los contadores de rendimiento de Windows.

\- Procesamiento en segundo plano mediante threading.

\- Actualización automática de los campos de entrada.

\- Prevención de consultas simultáneas.

\- Gestión de datos no disponibles.



La utilización de GPU se estima a partir del motor gráfico

con mayor actividad.



La temperatura ambiente debe introducirse manualmente,

ya que requiere un sensor externo para su medición real.



Los datos obtenidos se utilizan como entradas del modelo

matemático resuelto mediante Gauss-Seidel.





\## Instalación



Clonar el repositorio:



&#x20;   git clone https://github.com/lucecita303/heatBalance.git



Ingresar al directorio:



&#x20;   cd heatBalance



Instalar las dependencias:



&#x20;   python -m pip install -r requirements.txt



\## Ejecución



Desde la raíz del proyecto:



&#x20;   python main.py



\## Ejemplo de funcionamiento



Datos de entrada:



| Parámetro | Valor |

|-----------|-------|

| Temperatura ambiente | 25 °C |

| Uso de CPU | 70 % |

| Uso de GPU | 90 % |

| Tolerancia porcentual | 0.000001 |

| Máximo de iteraciones | 1000 |



Resultados aproximados:



| Componente | Temperatura estimada |

|------------|----------------------|

| CPU | 60.38 °C |

| GPU | 73.54 °C |



\## Pruebas automatizadas



Ejecutar:



&#x20;   python -m unittest discover -s test -v



Se verificaron satisfactoriamente 20 pruebas automatizadas relacionadas

con los métodos numéricos, las validaciones de entrada, la integración

del modelo matemático y los casos sin convergencia.



También se realizaron pruebas manuales de integración y exportación.



\## Archivos de salida



Los resultados pueden exportarse al directorio resultados/:



\- historial.csv: historial de iteraciones.

\- reporte.txt: resumen del cálculo.

\- convergencia.png: gráfica de convergencia.



Las nuevas exportaciones pueden sobrescribir archivos anteriores.



\### Desarrollo colaborativo



El proyecto fue desarrollado mediante una distribución de

responsabilidades por capas, utilizando ramas independientes de Git

para facilitar el trabajo colaborativo y la integración del software.



\## Contexto académico



Universidad de Pamplona.



Programa: Ingeniería de Sistemas.



Asignatura: Algoritmos Numéricos.



Año: 2026.

