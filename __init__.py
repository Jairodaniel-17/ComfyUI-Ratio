# latent_size_es_final.py
# Nodo ComfyUI (español) — Selector de ancho/altura por modelo, ratio y escala
# Devuelve: ancho (INT), altura (INT)

# =========================
# Ratios disponibles (incluye pares "al revés")
# =========================
ASPECTOS_LISTA = [
    "1:1",
    "4:3",
    "3:4",
    "3:2",
    "2:3",
    "16:9",
    "9:16",
    "21:9",
    "9:21",
    "5:4",
    "4:5",
    "7:4",
    "4:7",
]

# =========================
# Tabla base (x1) por modelo y ratio (mantenemos múltiplos correctos)
# =========================
BASE_SIZES = {
    # SD 1.5 (múltiplo 64)
    "SD 1.5": {
        "1:1": (512, 512),
        "4:3": (768, 576),
        "3:4": (576, 768),
        "3:2": (768, 512),
        "2:3": (512, 768),
        "16:9": (1024, 576),
        "9:16": (576, 1024),
        "21:9": (1344, 576),
        "9:21": (576, 1344),  # <- añadido
        "5:4": (640, 512),
        "4:5": (512, 640),
        "7:4": (896, 512),
        "4:7": (512, 896),
    },
    # SDXL (múltiplo 32)
    "SDXL": {
        "1:1": (1024, 1024),
        "4:3": (1152, 896),
        "3:4": (896, 1152),
        "3:2": (1216, 832),
        "2:3": (832, 1216),
        "16:9": (1344, 768),
        "9:16": (768, 1344),
        "21:9": (1536, 640),
        "9:21": (640, 1536),  # <- añadido
        "5:4": (1280, 1024),
        "4:5": (1024, 1280),
        "7:4": (1568, 896),
        "4:7": (896, 1568),
    },
    # Illustrious (≈ SDXL * 1.5) — múltiplo 64
    "Illustrious": {
        "1:1": (1536, 1536),
        "4:3": (1728, 1344),
        "3:4": (1344, 1728),
        "3:2": (1824, 1248),
        "2:3": (1248, 1824),
        "16:9": (2016, 1152),
        "9:16": (1152, 2016),
        "21:9": (2304, 960),
        "9:21": (960, 2304),  # <- añadido
        "5:4": (1920, 1536),
        "4:5": (1536, 1920),
        "7:4": (2352, 1344),
        "4:7": (1344, 2352),
    },
    # Pony (SDXL-like) — múltiplo 32
    "Pony": {
        "1:1": (1024, 1024),
        "4:3": (1152, 896),
        "3:4": (896, 1152),
        "3:2": (1216, 832),
        "2:3": (832, 1216),
        "16:9": (1344, 768),
        "9:16": (768, 1344),
        "21:9": (1536, 640),
        "9:21": (640, 1536),  # <- añadido
        "5:4": (1280, 1024),
        "4:5": (1024, 1280),
        "7:4": (1568, 896),
        "4:7": (896, 1568),
    },
}

# Múltiplos por modelo
MULTIPLE_BY_MODEL = {
    "SD 1.5": 64,
    "SDXL": 32,
    "Illustrious": 64,
    "Pony": 32,
}

# Escalas (x0.5, x1,x2,x3)
ESCALAS = {
    "Pequeño": 0.5,
    "Regular": 1,
    "Grande": 2,
    "Extra grande": 3,
}

MAX_DIMENSION = 8192  # seguridad


def _round_to_multiple(x: int, m: int) -> int:
    if m <= 0:
        return x
    q = int(round(float(x) / m))
    q = max(1, q)
    return max(m, q * m)


def _get_base_size(modelo: str, relacion: str):
    """Devuelve (w,h) para ratio; si no existe, intenta el inverso intercambiando."""
    tabla = BASE_SIZES.get(modelo, {})
    if relacion in tabla:
        return tabla[relacion]

    # intentar inverso
    if ":" in relacion:
        a, b = relacion.split(":")
        inv = f"{b}:{a}"
        if inv in tabla:
            w, h = tabla[inv]
            return (h, w)  # invertimos
    # fallback cuadrado
    return tabla.get("1:1", (1024, 1024))


class SelectorAnchoAlturaFinal:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "modelo": (
                    list(BASE_SIZES.keys()),
                    {"default": "SDXL", "label": "Modelo"},
                ),
                "relacion": (
                    ASPECTOS_LISTA,
                    {"default": "16:9", "label": "Relación de aspecto"},
                ),
                "escala": (
                    list(ESCALAS.keys()),
                    {"default": "Regular", "label": "Escala (detalle)"},
                ),
            }
        }

    RETURN_TYPES = ("INT", "INT")
    RETURN_NAMES = ("ancho", "altura")
    FUNCTION = "calcular_ancho_altura"
    CATEGORY = "latent"

    def calcular_ancho_altura(self, modelo: str, relacion: str, escala: str):
        if modelo not in BASE_SIZES:
            print(
                f"[SelectorAnchoAlturaFinal] Modelo desconocido '{modelo}', usando SDXL."
            )
            modelo = "SDXL"
        if relacion not in ASPECTOS_LISTA:
            print(
                f"[SelectorAnchoAlturaFinal] Relación '{relacion}' no listada; usando 1:1."
            )
            relacion = "1:1"
        if escala not in ESCALAS:
            print(
                f"[SelectorAnchoAlturaFinal] Escala '{escala}' no válida; usando 'Regular'."
            )
            escala = "Regular"

        base_w, base_h = _get_base_size(modelo, relacion)
        factor = ESCALAS[escala]
        multiple = MULTIPLE_BY_MODEL.get(modelo, 32)

        # Escala entera
        w_raw = base_w * factor
        h_raw = base_h * factor

        # Ajuste a múltiplo
        w = _round_to_multiple(w_raw, multiple)
        h = _round_to_multiple(h_raw, multiple)

        # Clamp opcional
        if w > MAX_DIMENSION or h > MAX_DIMENSION:
            ratio = w / max(1, h)
            if w >= h:
                w = MAX_DIMENSION
                h = int(round(w / ratio))
            else:
                h = MAX_DIMENSION
                w = int(round(h * ratio))
            w = _round_to_multiple(w, multiple)
            h = _round_to_multiple(h, multiple)
            print(
                f"[SelectorAnchoAlturaFinal] Aviso: recortado a {w}x{h} (múltiplo={multiple})"
            )

        w = max(w, multiple)
        h = max(h, multiple)

        print(
            f"[SelectorAnchoAlturaFinal] Modelo={modelo}, Relación={relacion}, Escala={escala} -> {w}x{h} (múltiplo={multiple})"
        )
        return (w, h)


# Registro ComfyUI
NODE_CLASS_MAPPINGS = {"SelectorAnchoAlturaFinal": SelectorAnchoAlturaFinal}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SelectorAnchoAlturaFinal": "Selector Ancho/Altura (ratio)"
}

# Test rápido
# if __name__ == "__main__":
#     n = SelectorAnchoAlturaFinal()
#     casos = [
#         ("SD 1.5", "21:9", "Pequeño"),
#         ("Illustrious", "9:21", "Pequeño"),   # inverso
#         ("SDXL", "9:21", "Regular"),
#         ("Illustrious", "4:7", "Grande"),
#         ("Pony", "7:4", "Extra grande"),
#     ]
#     for c in casos:
#         print(n.calcular_ancho_altura(*c))
#
