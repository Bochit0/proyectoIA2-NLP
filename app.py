# Pagina del chat. La logica esta en asistente.py.
# Sin JavaScript: cada mensaje y cada boton es un formulario.

from flask import Flask, redirect, render_template, request, url_for

import asistente
from finanzas import almacen

app = Flask(__name__)
app.config["RUTA_DATOS"] = almacen.RUTA_DATOS

# la conversacion queda en memoria y se borra al reiniciar
mensajes = []
# lo que el asistente espera en el siguiente mensaje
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
    # "#final" baja hasta la caja de texto
    return redirect(url_for("chat") + "#final")


@app.route("/boton", methods=["POST"])
def boton():
    valor = request.form.get("valor", "")
    # el texto del boton se muestra como mensaje del usuario
    mensajes.append({"quien": "usuario", "texto": request.form.get("texto", valor)})
    agregar_respuesta(asistente.elegir(valor, pendiente, ruta=app.config["RUTA_DATOS"]))
    return redirect(url_for("chat") + "#final")


@app.route("/limpiar", methods=["POST"])
def limpiar():
    reiniciar()
    return redirect(url_for("chat"))


if __name__ == "__main__":
    app.run(debug=True)
