
# CAPA 2 — Control

## Descripción

La capa de control de heatBalance es responsable
de validar las entradas, coordinar las capas del
software y organizar los resultados de la
simulación térmica.

## Responsabilidades

- Validar los parámetros numéricos.
- Validar los datos del hardware.
- Gestionar la selección del método iterativo.
- Coordinar la capa de traducción.
- Coordinar la capa de métodos numéricos.
- Gestionar resultados sin convergencia.
- Proporcionar información a la interfaz y servicios.

## Estructura

capa2_control/
    __init__.py
    controlador.py
    validaciones.py
    README.md

## Métodos disponibles

- Jacobi
- Gauss-Seidel
- SOR
- SSOR

## Funciones principales

### resolver()

Resuelve un sistema de ecuaciones AX = B
utilizando el método numérico seleccionado.

### resolver_hardware()

Coordina una simulación térmica completa a partir
de la temperatura ambiente y los porcentajes de
uso de CPU y GPU.

## Validaciones

- Temperatura ambiente: entre 0 y 60 grados Celsius.
- Uso de CPU y GPU: entre 0 y 100%.
- Tolerancia: mayor que 0 y menor que 1.
- Iteraciones: entero positivo.
- Omega: mayor que 0 y menor que 2.
- Matriz cuadrada con diagonal sin ceros.
- Dimensiones compatibles entre A y B.
- Valores numéricos finitos.

## Contrato de entrada

    from capa2_control import Controlador

    controlador = Controlador()

    resultado = controlador.resolver_hardware(
        temperatura_ambiente=25,
        uso_cpu=70,
        uso_gpu=90,
        metodo="gauss_seidel",
        tolerancia=0.000001,
        iteraciones=1000
    )

Para SOR y SSOR se debe proporcionar omega.

La tolerancia se interpreta según el criterio
de error porcentual relativo de la capa 4.

## Contrato de salida

El controlador devuelve un diccionario con:

- hardware: datos validados del hardware.
- sistema: matriz aumentada y datos del modelo.
- resultado_numerico: solución, historial,
  iteraciones, error y convergencia.
- temperaturas: resultados térmicos y alertas.

Si el método no converge, temperaturas será None.

Las entradas inválidas generan excepciones
ValueError que deben gestionarse desde la interfaz.

## Comunicación entre capas

- Capa 1: proporciona las entradas del usuario.
- Capa 2: valida y coordina la simulación.
- Capa 3: construye e interpreta el sistema.
- Capa 4: ejecuta los métodos numéricos.
- Capa 5: consume los resultados para generar
  gráficas, reportes y exportaciones.

## Pruebas automatizadas

Ejecutar desde la raíz del proyecto:

    py -m unittest discover -s test -v

Resultados obtenidos el 3 de diciembre de 2026:

- Pruebas ejecutadas: 20.
- Pruebas exitosas: 20.
- Pruebas fallidas: 0.
- Tiempo registrado: 0.003 segundos.

## Limitaciones

Las temperaturas obtenidas son estimaciones
matemáticas, no mediciones físicas del hardware.

Los coeficientes del modelo térmico requieren
justificación y validación experimental.

La integración definitiva con las capas 1 y 5
depende de la disponibilidad de sus componentes.
