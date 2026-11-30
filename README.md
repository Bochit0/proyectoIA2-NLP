# Controlador de gastos con PLN

Proyecto de Inteligencia Artificial II - UMSS, Grupo 1.

Aplicacion web para llevar el control de gastos e ingresos chateando en lenguaje natural, por ejemplo:

- "esta mañana gaste 2 bs en pan"
- "mi sueldo es 3000 bs al mes"
- "cuanto me queda?"
- "dame los gastos de la semana"

Usa **spaCy** para procesar el texto, **Flask** para la pagina web y **matplotlib** para los graficos. Los datos se guardan en un archivo `datos.json`.

## Instalacion

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Entrenar el modelo (una vez)

El modelo que entiende que quiere decir cada mensaje (la intencion) no se sube al repositorio: cada persona lo entrena en su computadora, y tarda menos de un minuto.

```bash
python -m entrenamiento.entrenar
```

Hay que volver a entrenarlo si se cambia `entrenamiento/frases.json`. Si falta, el chat avisa y no se cae.

## Datos

Copiar `datos_ejemplo.json` como `datos.json` para tener datos de prueba (o empezar sin el archivo y se crea solo). `datos.json` no se sube al repositorio y queda en la carpeta del proyecto, sin importar desde donde se ejecute python.

## Ejecutar

```bash
python app.py
```

Abrir http://127.0.0.1:5000 en el navegador. La conversacion se guarda en memoria: se borra al reiniciar el programa (los gastos si quedan en `datos.json`).

## Que se le puede decir

| Para | Ejemplo |
|---|---|
| Anotar un gasto | "esta mañana gaste 2 bs en pan" |
| Anotar un ingreso | "me pagaron 150 bs por un trabajito" |
| Un ingreso fijo | "mi mesada es 600 al mes" ("ya no tengo mesada" lo quita) |
| Cuanto gaste | "cuanto gaste este mes", "cuanto he gastado en total" |
| Cuanto queda | "cuanto me queda" |
| Ver una tabla | "dame los gastos de la semana" (muestra las 100 filas mas recientes y un boton "Ver anteriores" para las demas; los totales cuentan todas) |
| Borrar | "borra el ultimo" (pregunta antes de borrar) |
| Ver la ayuda | "ayuda" |

Si el modelo no esta seguro de la intencion, pregunta "quisiste decir...?". Si no reconoce la categoria de un gasto, lo guarda en "otros" y ofrece botones para elegir la correcta. Los graficos, las estadisticas y las estimaciones llegan en las proximas fases.

## Pruebas

Desde la carpeta del proyecto:

```bash
python -m pruebas.prueba_almacen
python -m pruebas.prueba_calculos
python -m pruebas.prueba_pln_reglas
python -m pruebas.prueba_respuestas
python -m pruebas.prueba_asistente
python -m pruebas.prueba_app
```

No hace falta tener el modelo entrenado para correrlas.

## Estructura

```
app.py              rutas de la pagina (el chat)
asistente.py        recibe el mensaje, decide que hacer y responde
pln/                procesamiento de lenguaje natural (spaCy): intencion, monto, fecha, categoria, textos
entrenamiento/      frases y programa para entrenar el modelo de intenciones
finanzas/           datos, calculos y graficos
pruebas/            pruebas
templates/          paginas HTML
static/             estilos
```
