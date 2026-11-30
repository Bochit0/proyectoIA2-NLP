# Pruebas de finanzas/almacen.py
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_almacen

import os
import tempfile

from finanzas import almacen


def ruta_temporal(carpeta):
    return os.path.join(carpeta, "datos_prueba.json")


def prueba_archivo_que_no_existe():
    with tempfile.TemporaryDirectory() as carpeta:
        datos = almacen.cargar_datos(ruta_temporal(carpeta))
        assert datos == {"ingresos_fijos": [], "movimientos": []}


def prueba_agregar_y_leer():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        m1 = almacen.agregar_movimiento("gasto", 9, "pasajes", True, "2026-11-28", "gaste 9 bs en pasaje", ruta)
        m2 = almacen.agregar_movimiento("gasto", 2, "canasta", True, "2026-11-29", "esta mañana gaste 2 bs en pan", ruta)
        m3 = almacen.agregar_movimiento("ingreso", 150, "extra", None, "2026-11-30", "me pagaron 150", ruta)
        assert (m1["id"], m2["id"], m3["id"]) == (1, 2, 3)

        # se guarda la ñ tal cual
        with open(ruta, encoding="utf-8") as archivo:
            assert "mañana" in archivo.read()

        assert len(almacen.obtener_movimientos(ruta=ruta)) == 3
        assert len(almacen.obtener_movimientos(tipo="gasto", ruta=ruta)) == 2
        assert len(almacen.obtener_movimientos(desde="2026-11-29", ruta=ruta)) == 2
        assert len(almacen.obtener_movimientos(desde="2026-11-29", hasta="2026-11-29", ruta=ruta)) == 1


def prueba_monto_invalido():
    with tempfile.TemporaryDirectory() as carpeta:
        try:
            almacen.agregar_movimiento("gasto", 0, "pasajes", True, "2026-11-28", "", ruta_temporal(carpeta))
            assert False, "deberia fallar con monto 0"
        except ValueError:
            pass


def prueba_borrar_ultimo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        assert almacen.borrar_ultimo(ruta) is None
        almacen.agregar_movimiento("gasto", 9, "pasajes", True, "2026-11-28", "", ruta)
        almacen.agregar_movimiento("gasto", 5, "canasta", True, "2026-11-28", "", ruta)
        borrado = almacen.borrar_ultimo(ruta)
        assert borrado["monto"] == 5
        assert len(almacen.obtener_movimientos(ruta=ruta)) == 1


def prueba_ingreso_fijo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 500, "mensual", "2026-10-01", ruta)
        # la mesada sube: la anterior se cierra, no se borra
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        almacen.definir_ingreso_fijo("quincena", 200, "quincenal", "2026-11-01", ruta)

        datos = almacen.cargar_datos(ruta)
        assert len(datos["ingresos_fijos"]) == 3
        assert datos["ingresos_fijos"][0]["hasta"] == "2026-11-01"
        assert len(almacen.ingresos_fijos_activos(datos)) == 2

        # "ya no tengo mesada"
        quitado = almacen.quitar_ingreso_fijo("mesada", "2026-11-30", ruta)
        assert quitado["monto"] == 600
        datos = almacen.cargar_datos(ruta)
        assert [i["nombre"] for i in almacen.ingresos_fijos_activos(datos)] == ["quincena"]

        # sin nombre y con un solo activo, se quita ese
        assert almacen.quitar_ingreso_fijo(None, "2026-12-01", ruta)["nombre"] == "quincena"
        assert almacen.quitar_ingreso_fijo("sueldo", "2026-12-01", ruta) is None


def prueba_frecuencia_invalida():
    with tempfile.TemporaryDirectory() as carpeta:
        try:
            almacen.definir_ingreso_fijo("mesada", 500, "diaria", "2026-11-01", ruta_temporal(carpeta))
            assert False, "deberia fallar con frecuencia diaria"
        except ValueError:
            pass


def prueba_archivo_dañado():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write("{esto no es json")
        datos = almacen.cargar_datos(ruta)
        assert datos == {"ingresos_fijos": [], "movimientos": []}
        assert os.path.exists(os.path.join(carpeta, "datos_dañado.json"))
        assert not os.path.exists(ruta)


if __name__ == "__main__":
    pruebas = [
        prueba_archivo_que_no_existe,
        prueba_agregar_y_leer,
        prueba_monto_invalido,
        prueba_borrar_ultimo,
        prueba_ingreso_fijo,
        prueba_frecuencia_invalida,
        prueba_archivo_dañado,
    ]
    for prueba in pruebas:
        prueba()
        print("OK ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasaron")
