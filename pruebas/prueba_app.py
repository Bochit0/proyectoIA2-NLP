# Pruebas de app.py (las rutas de la pagina del chat)
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_app
#
# Usa el cliente de pruebas de Flask: no abre ningun navegador ni servidor.
# Como en prueba_asistente.py, el clasificador es de mentira y los datos van a un archivo temporal.
# "hoy" es el de verdad (la pagina usa la fecha de la computadora), por eso aqui no se prueban fechas.

import json
import os
import tempfile
from datetime import date

import app as pagina
from finanzas import almacen
from pln import clasificador, respuestas

PREDECIR_VERDADERO = clasificador.predecir_intencion


def preparar(carpeta, intencion="registrar_gasto", confianza=0.9):
    # deja la pagina limpia, con los datos en una carpeta temporal y el clasificador de mentira
    pagina.app.config["RUTA_DATOS"] = os.path.join(carpeta, "datos_prueba.json")
    pagina.reiniciar()
    clasificador.predecir_intencion = lambda texto: (intencion, confianza)
    return pagina.app.test_client()


def ver(cliente):
    return cliente.get("/").get_data(as_text=True)


def prueba_pagina_inicial():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        respuesta = cliente.get("/")
        assert respuesta.status_code == 200
        pagina_html = respuesta.get_data(as_text=True)
        assert "<title>KONTROLA</title>" in pagina_html and "<h1>KONTROLA</h1>" in pagina_html
        assert "Limpiar chat" in pagina_html and "Borrar conversación" not in pagina_html
        assert "¡Hola!" in pagina_html
        assert 'action="/mensaje"' in pagina_html and 'name="texto"' in pagina_html
        # la caja de texto es el destino de "#final": asi tras enviar la pagina baja y se puede seguir escribiendo
        assert 'id="final"' in pagina_html
        # no usa JavaScript (regla del proyecto)
        assert "<script" not in pagina_html.lower()


def prueba_ejemplos_para_empezar():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "saludo_ayuda")
        # con el chat vacio hay ejemplos: cada uno es un boton que envia ese mensaje
        pagina_html = ver(cliente)
        assert 'class="sugerencias"' in pagina_html
        assert 'name="texto" value="cuánto me queda"' in pagina_html
        assert "<script" not in pagina_html.lower()

        # tocar un ejemplo es lo mismo que escribirlo
        cliente.post("/mensaje", data={"texto": "ayuda"})
        pagina_html = ver(cliente)
        assert respuestas.AYUDA.split("\n")[0] in pagina_html
        # ya hay conversacion: los ejemplos desaparecen
        assert 'class="sugerencias"' not in pagina_html

        # y al limpiar el chat vuelven
        cliente.post("/limpiar")
        assert 'class="sugerencias"' in ver(cliente)


def prueba_las_rutas_que_cambian_cosas_solo_aceptan_post():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        for ruta in ("/mensaje", "/boton", "/limpiar"):
            assert cliente.get(ruta).status_code == 405, ruta


def prueba_mensaje_registra_un_gasto():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        # despues de enviar vuelve a la pagina, abajo del todo (y asi no se repite el envio al recargar)
        respuesta = cliente.post("/mensaje", data={"texto": "esta mañana gasté 2 bs en pan"})
        assert respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/#final")

        pagina_html = ver(cliente)
        assert "esta mañana gasté 2 bs en pan" in pagina_html          # lo que escribio el usuario
        assert "Anoté Bs 2 en canasta (necesario) para hoy." in pagina_html
        assert 'name="valor" value="cat:1:canasta"' in pagina_html      # botones para cambiar la categoria

        guardados = almacen.cargar_datos(pagina.app.config["RUTA_DATOS"])["movimientos"]
        assert [(m["monto"], m["categoria"]) for m in guardados] == [(2, "canasta")]


def prueba_botones():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        cliente.post("/mensaje", data={"texto": "compre pollo por 30 bs"})
        assert "No reconocí la categoría" in ver(cliente)

        # el usuario toca el boton "canasta"
        cliente.post("/boton", data={"valor": "cat:1:canasta", "texto": "canasta"})
        pagina_html = ver(cliente)
        assert "Listo, ahora ese gasto está en canasta (necesario)." in pagina_html
        guardados = almacen.cargar_datos(pagina.app.config["RUTA_DATOS"])["movimientos"]
        assert (guardados[0]["categoria"], guardados[0]["necesario"]) == ("canasta", True)
        # lo que se toco aparece como mensaje del usuario, y los botones viejos ya no se muestran
        assert '<p>canasta</p>' in pagina_html
        assert 'value="cat:1:canasta"' not in pagina_html


def prueba_lo_pendiente_pasa_de_un_mensaje_al_otro():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        cliente.post("/mensaje", data={"texto": "compre pan"})
        assert respuestas.PEDIR_MONTO in ver(cliente)
        assert almacen.cargar_datos(pagina.app.config["RUTA_DATOS"])["movimientos"] == []

        cliente.post("/mensaje", data={"texto": "15"})
        guardados = almacen.cargar_datos(pagina.app.config["RUTA_DATOS"])["movimientos"]
        assert [(m["monto"], m["texto"]) for m in guardados] == [(15, "compre pan")]


def prueba_confirmar_con_botones():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "borrar_ultimo")
        ruta = pagina.app.config["RUTA_DATOS"]
        almacen.agregar_movimiento("gasto", 9, "pasajes", True, "2026-01-05", "pasaje", ruta)

        cliente.post("/mensaje", data={"texto": "borra el ultimo"})
        assert "¿Borro el último movimiento?" in ver(cliente)
        assert len(almacen.cargar_datos(ruta)["movimientos"]) == 1

        cliente.post("/boton", data={"valor": "si", "texto": "Sí"})
        assert "Borré el gasto de Bs 9" in ver(cliente)
        assert almacen.cargar_datos(ruta)["movimientos"] == []


def prueba_tabla_en_la_pagina():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "ver_tabla")
        ruta = pagina.app.config["RUTA_DATOS"]
        # fecha de hoy de verdad, porque la pagina usa la fecha de la computadora
        almacen.agregar_movimiento("gasto", 9, "pasajes", True, date.today().isoformat(), "pague el pasaje", ruta)

        cliente.post("/mensaje", data={"texto": "dame los gastos de hoy"})
        pagina_html = ver(cliente)
        assert "<table>" in pagina_html and "<th>Fecha</th>" in pagina_html and "<th>Categoría</th>" in pagina_html
        assert "<td>Bs 9</td>" in pagina_html and "<td>pague el pasaje</td>" in pagina_html


def prueba_una_tabla_larga_no_llena_la_pagina():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "ver_tabla")
        ruta = pagina.app.config["RUTA_DATOS"]
        hoy = date.today().isoformat()
        gastos = [{"id": i, "tipo": "gasto", "monto": 1, "categoria": "comida", "necesario": True,
                   "fecha": hoy, "texto": f"gasto {i}"} for i in range(1, 251)]
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump({"ingresos_fijos": [], "movimientos": gastos}, archivo)

        cliente.post("/mensaje", data={"texto": "dame los gastos de hoy"})
        pagina_html = ver(cliente)
        # 100 filas y la cabecera, no las 250; y un boton para ver las que faltan
        assert pagina_html.count("<tr>") == 101
        assert "Ver 100 anteriores" in pagina_html and "Total gastado: Bs 250." in pagina_html
        assert len(pagina_html) < 40000

        # el boton trae las 100 anteriores como otro globo
        cliente.post("/boton", data={"valor": f"mas:{hoy}:{hoy}:gasto:-:150", "texto": "Ver 100 anteriores"})
        pagina_html = ver(cliente)
        assert "Movimientos del 51 al 150 de 250" in pagina_html
        # los botones viejos ya no se muestran: solo el del ultimo mensaje
        assert f'value="mas:{hoy}:{hoy}:gasto:-:50"' in pagina_html
        assert f'value="mas:{hoy}:{hoy}:gasto:-:150"' not in pagina_html


def prueba_mensaje_vacio_y_texto_peligroso():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "saludo_ayuda")
        # un mensaje vacio no agrega nada
        cliente.post("/mensaje", data={"texto": "   "})
        assert pagina.mensajes == []

        # lo que escribe el usuario no se interpreta como HTML
        cliente.post("/mensaje", data={"texto": "<b>hola</b> <script>alert(1)</script>"})
        pagina_html = ver(cliente)
        assert "&lt;b&gt;hola&lt;/b&gt;" in pagina_html
        assert "<script" not in pagina_html.lower()


def prueba_borrar_la_conversacion():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta, "saludo_ayuda")
        cliente.post("/mensaje", data={"texto": "hola"})
        assert respuestas.AYUDA.split("\n")[0] in ver(cliente)

        cliente.post("/limpiar")
        pagina_html = ver(cliente)
        assert "¡Hola!" in pagina_html and respuestas.AYUDA.split("\n")[0] not in pagina_html
        assert pagina.mensajes == [] and pagina.pendiente is None


def prueba_modelo_sin_entrenar():
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)

        def sin_modelo(texto):
            raise FileNotFoundError("No existe el modelo de intenciones")

        clasificador.predecir_intencion = sin_modelo
        cliente.post("/mensaje", data={"texto": "hola"})
        # la pagina no se cae: le dice al usuario que hacer
        assert "python -m entrenamiento.entrenar" in ver(cliente)


def prueba_los_datos_de_verdad_no_se_tocan():
    # las pruebas usan una carpeta temporal: el datos.json de cada persona queda como estaba
    antes = open(almacen.RUTA_DATOS, "rb").read() if os.path.exists(almacen.RUTA_DATOS) else None
    with tempfile.TemporaryDirectory() as carpeta:
        cliente = preparar(carpeta)
        cliente.post("/mensaje", data={"texto": "gasté 2 bs en pan"})
    despues = open(almacen.RUTA_DATOS, "rb").read() if os.path.exists(almacen.RUTA_DATOS) else None
    assert antes == despues


if __name__ == "__main__":
    pruebas = [
        prueba_pagina_inicial,
        prueba_ejemplos_para_empezar,
        prueba_las_rutas_que_cambian_cosas_solo_aceptan_post,
        prueba_mensaje_registra_un_gasto,
        prueba_botones,
        prueba_lo_pendiente_pasa_de_un_mensaje_al_otro,
        prueba_confirmar_con_botones,
        prueba_tabla_en_la_pagina,
        prueba_una_tabla_larga_no_llena_la_pagina,
        prueba_mensaje_vacio_y_texto_peligroso,
        prueba_borrar_la_conversacion,
        prueba_modelo_sin_entrenar,
        prueba_los_datos_de_verdad_no_se_tocan,
    ]
    try:
        for prueba in pruebas:
            prueba()
            print("OK ", prueba.__name__)
    finally:
        clasificador.predecir_intencion = PREDECIR_VERDADERO
    print(f"\n{len(pruebas)} pruebas pasaron")
