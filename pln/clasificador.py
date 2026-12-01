# Detecta la intencion del mensaje con el clasificador textcat que entrenamos
# (entrenamiento/entrenar.py). Devuelve la intencion y que tan seguro esta el modelo.

import os

import spacy

from pln.texto import normalizar, quitar_tildes

CARPETA_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_MODELO = os.path.join(CARPETA_PROYECTO, "modelo_intenciones")

# si el modelo esta menos seguro que esto, el bot pregunta en vez de adivinar
UMBRAL_CONFIANZA = 0.5
# entre este valor y UMBRAL_CONFIANZA el bot pregunta "quisiste decir...?";
# por debajo de este valor no adivina y muestra la ayuda
UMBRAL_CONFIRMAR = 0.3

_nlp = None


def zona_de_confianza(confianza):
    # "actuar" (0.5 o mas), "confirmar" (de 0.3 a menos de 0.5) o "ayuda" (menos de 0.3)
    if confianza >= UMBRAL_CONFIANZA:
        return "actuar"
    if confianza >= UMBRAL_CONFIRMAR:
        return "confirmar"
    return "ayuda"


def preparar_texto(texto):
    return quitar_tildes(normalizar(texto))


def cargar_modelo():
    global _nlp
    if _nlp is None:
        if not os.path.exists(RUTA_MODELO):
            raise FileNotFoundError(
                "No existe el modelo de intenciones. Primero ejecuta: uv run python -m entrenamiento.entrenar"
            )
        _nlp = spacy.load(RUTA_MODELO)
    return _nlp


def predecir_intencion(texto):
    # devuelve (intencion, confianza), ej: ("registrar_gasto", 0.94)
    nlp = cargar_modelo()
    doc = nlp(preparar_texto(texto))
    intencion = max(doc.cats, key=doc.cats.get)
    return intencion, doc.cats[intencion]
