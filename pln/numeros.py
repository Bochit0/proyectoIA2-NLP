# Numeros escritos con palabras ("ciento veinte" -> 120)

from text_to_num import text2num

# solo para "hace una semana", no como monto
UNO = {"un", "una"}


def palabras_a_numero(palabras):
    # ["treinta", "y", "cinco"] -> 35; None si no es un numero
    try:
        return text2num(" ".join(palabras), "es")
    except ValueError:
        return None


def es_palabra_numero(palabra):
    return palabra not in UNO and palabras_a_numero([palabra]) is not None


def texto_a_numero(texto):
    # "9", "2.50", "1.500" o "nueve"; None si no es numero
    valor = palabras_a_numero([texto])
    if valor is not None:
        return valor

    # punto de miles: "1.500" -> 1500
    partes = texto.split(".")
    if len(partes) > 1 and all(len(p) == 3 for p in partes[1:]) and partes[0].isdigit():
        texto = texto.replace(".", "")

    try:
        return float(texto)
    except ValueError:
        return None
