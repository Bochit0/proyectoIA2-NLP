# Controlador de gastos con PLN

Proyecto de Inteligencia Artificial II - UMSS, Grupo 1.

Aplicacion web para llevar el control de gastos e ingresos chateando en lenguaje natural, por ejemplo:

- "esta mañana gaste 2 bs en pan"
- "mi sueldo es 3000 bs al mes"
- "cuanto me queda?"
- "muestrame un grafico de torta del mes"

Usa **spaCy** para procesar el texto, **Flask** para la pagina web y **matplotlib** para los graficos. Los datos se guardan en un archivo `datos.json`.

## Instalacion

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Datos

Copiar `datos_ejemplo.json` como `datos.json` para tener datos de prueba (o empezar sin el archivo y se crea solo). `datos.json` no se sube al repositorio.

## Ejecutar

```bash
python app.py
```

Abrir http://127.0.0.1:5000 en el navegador.

## Estructura

```
app.py              rutas de la pagina
pln/                procesamiento de lenguaje natural (spaCy)
finanzas/           datos, calculos y graficos
templates/          paginas HTML
static/             estilos
```
