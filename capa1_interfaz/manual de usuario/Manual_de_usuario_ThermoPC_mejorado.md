THERMOPC

MANUAL DE USUARIO

Estimación de temperaturas de equilibrio de CPU y GPU\
Método iterativo de Gauss-Seidel

![Captura de ThermoPC](manual_thermopc_assets/imagen_1.png)

Vista de ThermoPC con un cálculo realizado y sus resultados.

Proyecto heatBalance\
Algoritmos Numéricos · Ingeniería de Sistemas\
Universidad de Pamplona · 2026

Elaborado por: Duvan Alexander Contreras Vera\
Diseño de interfaz y documentación · Capa 1

## Contenido

-   1.  ¿Qué es ThermoPC?
-   2.  Requisitos, instalación y arranque
-   3.  Conoce la pantalla principal
-   4.  Paso a paso: calcular una temperatura
-   5.  Cómo interpretar los resultados
-   6.  Exportar los resultados
-   7.  Tema claro y oscuro
-   8.  Monitoreo en vivo
-   9.  Problemas frecuentes
-   10. Resumen rápido y recomendaciones

  -----------------------------------------------------------------------
  Antes de comenzar ThermoPC es una herramienta académica de estimación.
  Los coeficientes del modelo son ilustrativos y no están calibrados de
  fábrica para representar con exactitud todos los computadores.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

## 1. ¿Qué es ThermoPC?

ThermoPC es una aplicación de escritorio desarrollada en Python que
estima las temperaturas de equilibrio de la CPU y la GPU de un
computador. Para realizar el cálculo utiliza tres datos de entrada: el
porcentaje de uso de la CPU, el porcentaje de uso de la GPU y la
temperatura ambiente.

Con esos datos, la aplicación construye un sistema de ecuaciones
lineales AX = B y lo resuelve mediante el método iterativo de
Gauss-Seidel. Además del valor estimado, permite consultar el historial
de iteraciones, observar la convergencia, visualizar indicadores de
temperatura y exportar los resultados.

### ¿Qué puedes hacer con ThermoPC?

-   Estimar las temperaturas de equilibrio de CPU y GPU.

-   Obtener automáticamente el porcentaje de uso de CPU y, cuando exista
    una fuente compatible, de GPU.

-   Configurar la tolerancia y el número máximo de iteraciones.

-   Consultar la gráfica de convergencia y el historial del cálculo.

-   Identificar alertas cuando las temperaturas estimadas superan los
    umbrales del proyecto.

-   Exportar el historial y el reporte en CSV y TXT, y guardar la
    gráfica en PNG.

-   Comparar las temperaturas calculadas con lecturas disponibles del
    equipo mediante Monitoreo en vivo.

-   Alternar entre tema oscuro y tema claro.

  -----------------------------------------------------------------------
  Importante Una temperatura estimada no sustituye la lectura de un
  sensor físico ni el diagnóstico del fabricante.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

## 2. Requisitos, instalación y arranque

Se requiere Python y las dependencias declaradas en requirements.txt. La
lectura automática de algunos sensores depende del hardware, los
controladores y las fuentes de medición disponibles.

### Instalación y ejecución

1.  Clona el repositorio:

``` bash
git clone https://github.com/lucecita303/heatBalance.git
```

2.  Ingresa a la carpeta:

``` bash
cd heatBalance
```

3.  Instala las dependencias:

``` bash
python -m pip install -r requirements.txt
```

4.  Ejecuta la aplicación:

``` bash
python main.py
```

  -----------------------------------------------------------------------
  Consejo Si python no se reconoce, comprueba que Python esté instalado y
  agregado al PATH. Ejecuta los comandos desde la carpeta heatBalance.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

## 3. Conoce la pantalla principal

La ventana principal concentra las acciones, los campos de entrada y la
presentación de resultados.

![Captura de ThermoPC](manual_thermopc_assets/imagen_2.png)

Figura 1. Pantalla inicial de ThermoPC en tema oscuro.

  -----------------------------------------------------------------------
  Zona                    Ubicación               Función
  ----------------------- ----------------------- -----------------------
  Panel izquierdo         Columna izquierda       Acciones, datos del
                                                  equipo, parámetros y
                                                  medidores.

  Franja de estado        Parte superior central  Informa si hay
                                                  resultados, alertas o
                                                  condiciones normales.

  Área de resultados      Centro y derecha        Presenta la gráfica de
                                                  convergencia y el
                                                  historial.

  Selector de tema        Esquina superior        Permite cambiar entre
                          derecha                 tema oscuro y claro.
  -----------------------------------------------------------------------

### Botones principales

  -----------------------------------------------------------------------
  Botón                               Función
  ----------------------------------- -----------------------------------
  Leer datos del equipo               Consulta el uso actual de CPU y GPU
                                      cuando las fuentes lo permiten.

  Calcular equilibrio                 Valida las entradas y ejecuta
                                      Gauss-Seidel.

  Monitoreo en vivo                   Abre la comparación entre el modelo
                                      y las lecturas disponibles.

  Restablecer                         Restaura los valores iniciales y
                                      limpia los resultados.

  Guardar gráfica                     Guarda la gráfica de convergencia.

  Exportar CSV / TXT                  Genera el historial y el reporte.
  -----------------------------------------------------------------------

Datos del equipo y Parámetros del método son apartados desplegables:
selecciona sus encabezados para mostrar u ocultar los campos.

## 4. Paso a paso: calcular una temperatura

### Paso 1. Ingresa los datos del equipo

Despliega Datos del equipo y completa los campos. Puedes escribir los
porcentajes manualmente o utilizar la lectura automática para los datos
de uso que estén disponibles.

![Captura de ThermoPC](manual_thermopc_assets/imagen_3.png)

Figura 2. Campos de datos del equipo y parámetros del método.

  Campo                  Unidad   Rango permitido
  ---------------------- -------- -----------------
  Uso de CPU             \%       0 a 100
  Uso de GPU             \%       0 a 100
  Temperatura ambiente   °C       0 a 60

La temperatura ambiente se introduce manualmente. El programa no la
obtiene automáticamente mediante un sensor ambiental.

  -----------------------------------------------------------------------
  Si una lectura no está disponible El campo puede quedar vacío y la
  interfaz muestra un aviso. Escribe manualmente el valor antes de
  calcular.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

### Paso 2. Ajusta los parámetros del método

  -----------------------------------------------------------------------
  Parámetro               Significado             Condición
  ----------------------- ----------------------- -----------------------
  Tolerancia (%)          Error relativo máximo   Mayor que 0 y menor que
                          permitido para detener  1.
                          las iteraciones.        

  Máx. iteraciones        Cantidad máxima de      Número entero mayor que
                          iteraciones permitidas. 0.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------
  Valores para reproducir el ejemplo Al abrir la aplicación, los valores
  iniciales del código son CPU 70 %, GPU 90 %, ambiente 25 °C, tolerancia
  0.01 y máximo 100 iteraciones. Para reproducir el ejemplo de este
  manual, cambia la tolerancia a 0.000001 y el máximo a 1000 iteraciones.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

### Paso 3. Ejecuta el cálculo

Pulsa Calcular equilibrio. La aplicación valida los datos, construye el
sistema matemático y ejecuta Gauss-Seidel. Si el cálculo finaliza
correctamente, actualiza la franja de estado, los medidores, la gráfica
y la tabla.

### Paso 4. Revisa el resultado

Para reproducir el ejemplo, utiliza temperatura ambiente de 25 °C, uso
de CPU de 70 %, uso de GPU de 90 %, tolerancia 0.000001 y máximo de 1000
iteraciones.

  Componente   Temperatura estimada aproximada
  ------------ ---------------------------------
  CPU          60.38 °C
  GPU          73.54 °C

![Captura de ThermoPC](manual_thermopc_assets/imagen_1.png)

Figura 3. Ejemplo de resultados, convergencia e historial.

## 5. Cómo interpretar los resultados

### Franja de estado y alertas

El proyecto considera crítica una temperatura estimada superior a 85 °C
para la CPU o superior a 90 °C para la GPU. También puede aparecer una
advertencia ámbar cuando se detecta una condición numérica que requiere
atención.

### Medidores de temperatura

Los medidores semicirculares muestran las temperaturas estimadas de CPU
y GPU en una escala visual de 0 a 100 °C. El color de alerta ayuda a
identificar cuándo se supera el umbral.

### Gráfica de convergencia

Representa la evolución del error relativo porcentual a medida que
avanzan las iteraciones. Permite observar si el error disminuye y si el
método alcanza la tolerancia configurada.

### Historial y estadísticas

La tabla registra las temperaturas calculadas de CPU y GPU y los errores
de cada iteración. Cuando están disponibles, las estadísticas muestran
el número de iteraciones, el tiempo de procesamiento y el estado de
convergencia. Si no se alcanza la tolerancia antes del límite
configurado, el cálculo se informa como no convergente.

## 6. Exportar los resultados

Primero debes contar con un cálculo válido. Después utiliza los
controles ubicados junto a la gráfica y al historial.

  -----------------------------------------------------------------------
  Acción                  Archivo generado        Contenido
  ----------------------- ----------------------- -----------------------
  Guardar gráfica         convergencia.png        Imagen de la gráfica de
                                                  convergencia.

  Exportar CSV / TXT      historial.csv           Datos del historial de
                                                  iteraciones.

  Exportar CSV / TXT      reporte.txt             Resumen del cálculo y
                                                  datos principales.
  -----------------------------------------------------------------------

Los archivos se guardan en resultados/. Las exportaciones posteriores
pueden reemplazar archivos con el mismo nombre; copia los resultados que
quieras conservar.

## 7. Tema claro y oscuro

El selector Tema permite cambiar entre Oscuro y Claro. El cambio
modifica la apariencia de la interfaz y no elimina los datos ni los
resultados actuales.

![Captura de ThermoPC](manual_thermopc_assets/imagen_4.png)

Figura 4. ThermoPC con el tema claro activado.

## 8. Monitoreo en vivo

Esta ventana compara la temperatura estimada por el modelo con las
temperaturas reales que el equipo consiga proporcionar mediante sensores
o fuentes compatibles. La disponibilidad depende del hardware, los
controladores y la configuración del sistema.

![Captura de ThermoPC](manual_thermopc_assets/imagen_5.png)

Figura 5. Ventana de monitoreo antes de iniciar la captura de muestras.

### Controles de monitoreo

  -----------------------------------------------------------------------
  Control                             Descripción
  ----------------------------------- -----------------------------------
  Temp. ambiente                      Temperatura ambiente utilizada por
                                      el modelo.

  Cada                                Intervalo, en segundos, entre
                                      muestras.

  Calibrar modelo con la temperatura  Ajusta el modelo tomando como
  real                                referencia la lectura real
                                      disponible.

  Exigir al CPU                       Selector de intensidad de la carga
                                      artificial.

  Encender carga                      Activa una carga artificial de CPU;
                                      no es necesaria para un cálculo
                                      normal.

  Iniciar / Detener monitoreo         Comienza o finaliza la toma de
                                      muestras.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------
  Precaución con la carga artificial Aumenta deliberadamente el trabajo
  del procesador. No es necesaria para usar ThermoPC. Evita activarla si
  el equipo presenta temperaturas elevadas, ventilación deficiente o
  inestabilidad. La implementación contempla apagado automático a los 3
  minutos o al alcanzar 92 °C en CPU.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

### Datos que aparecen en las tarjetas

![Captura de ThermoPC](manual_thermopc_assets/imagen_6.png)

Figura 6. Ejemplo de monitoreo con muestras y comparación de curvas.

  -----------------------------------------------------------------------
  Dato                                Significado
  ----------------------------------- -----------------------------------
  Uso                                 Porcentaje de utilización
                                      observado.

  Modelo                              Temperatura calculada por el
                                      modelo.

  Real                                Temperatura obtenida desde una
                                      fuente del equipo, si está
                                      disponible.

  Desvío                              Diferencia entre la temperatura del
                                      modelo y la temperatura real.
  -----------------------------------------------------------------------

La franja Fuentes identifica el origen de las lecturas y el estado de
calibración. En Modelo vs. real se comparan las curvas disponibles. Si
no existe una fuente de temperatura compatible, algunos valores pueden
aparecer como no disponibles.

## 9. Problemas frecuentes

  -----------------------------------------------------------------------
  Mensaje o situación     Causa probable          Qué hacer
  ----------------------- ----------------------- -----------------------
  Datos no válidos        Campo vacío, texto no   Revisa los campos y sus
                          numérico o valor fuera  rangos.
                          de rango.               

  Uso CPU/GPU fuera de    Porcentaje fuera de     Introduce un valor
  0--100 %                rango.                  entre 0 y 100.

  Temperatura ambiente    Temperatura fuera de    Introduce un valor
  fuera de 0--60 °C       rango.                  entre 0 y 60 °C.

  Tolerancia entre 0 y 1  Tolerancia igual o      Introduce un valor
                          inferior a 0, o         mayor que 0 y menor que
                          igual/superior a 1.     1.

  Gauss-Seidel no alcanzó No alcanzó el error     Revisa parámetros;
  la tolerancia           solicitado en las       aumenta iteraciones o
                          iteraciones             usa tolerancia menos
                          disponibles.            exigente.

  Primero realiza un      Se intentó exportar sin Ejecuta primero un
  cálculo válido          resultado.              cálculo correcto.

  Lectura no disponible   No se encontró fuente   Escribe manualmente el
                          compatible.             uso cuando corresponda.

  Franja roja             Se superó un umbral de  Interpreta la alerta y
                          alerta.                 revisa la ventilación.
  -----------------------------------------------------------------------

## 10. Resumen rápido y recomendaciones

1.  Abre una terminal en la carpeta del proyecto y ejecuta python
    main.py.

2.  Completa el uso de CPU, el uso de GPU y la temperatura ambiente.

3.  Configura la tolerancia y el máximo de iteraciones.

4.  Pulsa Calcular equilibrio.

5.  Revisa la franja de estado, los medidores, la gráfica y el
    historial.

6.  Guarda la gráfica y exporta CSV/TXT si necesitas conservar los
    resultados.

7.  Utiliza Monitoreo en vivo para comparar el modelo con las lecturas
    disponibles.

  -----------------------------------------------------------------------
  Recuerda Los resultados dependen de los datos introducidos y de los
  coeficientes del modelo. No uses la estimación como sustituto de una
  medición física o de las recomendaciones del fabricante.
  -----------------------------------------------------------------------

  -----------------------------------------------------------------------

### Información del proyecto

  Elemento      Detalle
  ------------- --------------------------------------------
  Aplicación    ThermoPC
  Proyecto      heatBalance
  Asignatura    Algoritmos Numéricos
  Programa      Ingeniería de Sistemas
  Institución   Universidad de Pamplona
  Año           2026
  Repositorio   https://github.com/lucecita303/heatBalance
