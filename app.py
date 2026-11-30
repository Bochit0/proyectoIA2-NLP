# La pagina web: un chat.
# Toda la logica esta en asistente.py; aqui solo se reciben los mensajes y se muestran las respuestas.
# No usa JavaScript: cada mensaje y cada boton es un formulario que recarga la pagina.

from flask import Flask, redirect, render_template, request, url_for

import asistente
from finanzas import almacen

app = Flask(__name__)
app.config["RUTA_DATOS"] = almacen.RUTA_DATOS

# la conversacion se guarda aqui, en memoria: se borra al reiniciar el programa
mensajes = []
# lo que el asistente espera en el siguiente mensaje (confirmar, un monto...)
pendiente = None


def reiniciar():
    global pendiente
    mensajes.clear()
    pendiente = None


def agregar_respuesta(respuesta):
    global pendiente
    pendiente = respuesta["pendiente"]
    mensajes.append({
        "quien": "bot",
        "texto": respuesta["texto"],
        "tabla": respuesta["tabla"],
        "botones": respuesta["botones"],
    })


@app.route("/")
def chat():
    return render_template("chat.html", mensajes=mensajes)


@app.route("/mensaje", methods=["POST"])
def mensaje():
    texto = request.form.get("texto", "").strip()
    if texto:
        mensajes.append({"quien": "usuario", "texto": texto})
        agregar_respuesta(asistente.responder(texto, pendiente, ruta=app.config["RUTA_DATOS"]))
    # "#final" es la caja de texto: la pagina baja hasta el ultimo mensaje y se puede seguir escribiendo
    return redirect(url_for("chat") + "#final")


@app.route("/boton", methods=["POST"])
def boton():
    valor = request.form.get("valor", "")
    # lo que se ve en el boton aparece como mensaje del usuario
    mensajes.append({"quien": "usuario", "texto": request.form.get("texto", valor)})
    agregar_respuesta(asistente.elegir(valor, pendiente, ruta=app.config["RUTA_DATOS"]))
    return redirect(url_for("chat") + "#final")


@app.route("/limpiar", methods=["POST"])
def limpiar():
    reiniciar()
    return redirect(url_for("chat"))


if __name__ == "__main__":
    app.run(debug=True)
