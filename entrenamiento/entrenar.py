# Entrena el clasificador de intenciones (textcat de spaCy).
# Ejecutar desde la carpeta del proyecto:  uv run python -m entrenamiento.entrenar
#
# Pasos:
#   1. Leer las frases de frases.json
#   2. Separar 3 frases por intencion para evaluar y el resto para entrenar
#   3. Entrenar: el modelo predice, compara con la etiqueta correcta y ajusta sus pesos
#   4. Evaluar con las frases que el modelo nunca vio
#   5. Guardar el modelo en la carpeta modelo_intenciones/

import json
import os
import random

import spacy
from spacy.training import Example
from spacy.util import fix_random_seed, minibatch

from pln.clasificador import RUTA_MODELO, preparar_texto

RUTA_FRASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frases.json")
FRASES_EVALUACION = 3   # por intencion
EPOCAS = 60             # vueltas completas sobre las frases de entrenamiento
                        # (con 60 la perdida ya casi no baja, se estabiliza)
TAMAÑO_LOTE = 8
SEMILLA = 42            # para que todos obtengan el mismo resultado

# Bag of Words con bigramas: el modelo mira que palabras (y pares de palabras) aparecen
CONFIG_MODELO = {
    "model": {
        "@architectures": "spacy.TextCatBOW.v3",
        "exclusive_classes": True,   # cada frase tiene una sola intencion
        "ngram_size": 2,
        "no_output_layer": False,
    }
}


def leer_frases():
    with open(RUTA_FRASES, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


def separar(frases):
    # de cada intencion se toman 3 frases al azar para evaluar y el resto para entrenar
    aleatorio = random.Random(SEMILLA)
    entrenamiento = []
    evaluacion = []
    for intencion, lista in frases.items():
        lista = list(lista)
        aleatorio.shuffle(lista)
        for frase in lista[:FRASES_EVALUACION]:
            evaluacion.append((frase, intencion))
        for frase in lista[FRASES_EVALUACION:]:
            entrenamiento.append((frase, intencion))
    return entrenamiento, evaluacion


def crear_ejemplos(nlp, datos, intenciones):
    ejemplos = []
    for frase, intencion in datos:
        # la intencion correcta vale 1.0 y las demas 0.0
        cats = {nombre: 1.0 if nombre == intencion else 0.0 for nombre in intenciones}
        doc = nlp.make_doc(preparar_texto(frase))
        ejemplos.append(Example.from_dict(doc, {"cats": cats}))
    return ejemplos


def entrenar(nlp, ejemplos):
    optimizador = nlp.initialize(lambda: ejemplos)
    aleatorio = random.Random(SEMILLA)
    print("Entrenando...")
    for epoca in range(1, EPOCAS + 1):
        aleatorio.shuffle(ejemplos)
        perdidas = {}
        for lote in minibatch(ejemplos, size=TAMAÑO_LOTE):
            nlp.update(lote, sgd=optimizador, losses=perdidas)
        print(f"  epoca {epoca:2d}   perdida (loss): {perdidas['textcat']:.4f}")


def evaluar(nlp, evaluacion, intenciones):
    aciertos = 0
    errores = []
    # para precision y recall por intencion
    verdaderos_positivos = {i: 0 for i in intenciones}
    predichos = {i: 0 for i in intenciones}
    reales = {i: 0 for i in intenciones}

    for frase, real in evaluacion:
        doc = nlp(preparar_texto(frase))
        predicha = max(doc.cats, key=doc.cats.get)
        predichos[predicha] += 1
        reales[real] += 1
        if predicha == real:
            aciertos += 1
            verdaderos_positivos[real] += 1
        else:
            errores.append((frase, real, predicha, doc.cats[predicha]))

    print(f"\nAccuracy: {aciertos}/{len(evaluacion)} = {aciertos / len(evaluacion):.2%}\n")
    print(f"{'intencion':22} {'precision':>10} {'recall':>8}")
    for intencion in intenciones:
        # precision: de las que el modelo dijo que eran X, cuantas eran X
        # recall: de las que eran X, cuantas encontro el modelo
        precision = verdaderos_positivos[intencion] / predichos[intencion] if predichos[intencion] else 0
        recall = verdaderos_positivos[intencion] / reales[intencion] if reales[intencion] else 0
        print(f"{intencion:22} {precision:>10.2f} {recall:>8.2f}")

    if errores:
        print("\nFrases que fallo:")
        for frase, real, predicha, confianza in errores:
            print(f'  "{frase}"  era {real}, dijo {predicha} ({confianza:.2f})')


def main():
    fix_random_seed(SEMILLA)
    frases = leer_frases()
    intenciones = list(frases.keys())
    entrenamiento, evaluacion = separar(frases)
    print(f"{len(intenciones)} intenciones, {len(entrenamiento)} frases para entrenar, "
          f"{len(evaluacion)} para evaluar\n")

    nlp = spacy.blank("es")
    textcat = nlp.add_pipe("textcat", config=CONFIG_MODELO)
    for intencion in intenciones:
        textcat.add_label(intencion)

    entrenar(nlp, crear_ejemplos(nlp, entrenamiento, intenciones))
    evaluar(nlp, evaluacion, intenciones)

    nlp.to_disk(RUTA_MODELO)
    print(f"\nModelo guardado en {RUTA_MODELO}")


if __name__ == "__main__":
    main()
