"""Built-in palettes. All colors are original values chosen for this project,
not copied from any proprietary artwork."""

PALETTES: dict[str, list[tuple[int, int, int]]] = {
    "monochrome": [(0, 0, 0), (255, 255, 255)],
    "retro8": [
        (0, 0, 0), (255, 0, 0), (0, 255, 0), (0, 0, 255),
        (255, 255, 0), (255, 0, 255), (0, 255, 255), (255, 255, 255),
    ],
    # Four-shade green LCD look, inspired by handheld LCD consoles.
    "gameboy": [(15, 56, 15), (48, 98, 48), (139, 172, 15), (155, 188, 15)],
    "pastel": [
        (255, 209, 220), (255, 240, 200), (200, 235, 210),
        (190, 220, 255), (230, 200, 255), (60, 60, 80),
    ],
    "limited": [(40, 30, 25), (120, 80, 50), (200, 150, 90), (245, 230, 200)],
    # Warm skin and cream tones, from light cream to deep brown.
    "skin-warm": [
        (255, 241, 224), (247, 222, 198), (236, 196, 165), (221, 170, 133),
        (196, 141, 107), (166, 113, 82), (128, 84, 62), (88, 58, 45), (52, 36, 30),
    ],
    "earth": [
        (46, 34, 22), (94, 67, 44), (143, 103, 70), (190, 150, 105),
        (222, 196, 150), (238, 226, 200),
    ],
    "sunset": [
        (40, 20, 60), (120, 40, 90), (200, 70, 80), (240, 130, 70),
        (250, 200, 110), (255, 240, 190),
    ],
    "ocean": [
        (5, 25, 50), (15, 70, 110), (30, 130, 160), (90, 190, 190),
        (180, 230, 220), (240, 252, 250),
    ],
    "neon": [
        (20, 0, 40), (255, 0, 128), (0, 255, 200), (255, 230, 0),
        (120, 80, 255), (255, 255, 255), (0, 0, 0),
    ],
    "gray8": [(v, v, v) for v in range(0, 256, 36)],
}

PALETTE_LABELS: dict[str, str] = {
    "auto": "Auto (ambil dari gambar)",
    "monochrome": "Monochrome",
    "retro8": "8-bit Retro",
    "gameboy": "Game Boy Inspired",
    "pastel": "Pastel",
    "limited": "Limited Color",
    "skin-warm": "Skin & Cream (kulit/krem)",
    "earth": "Earth Tones",
    "sunset": "Sunset",
    "ocean": "Ocean",
    "neon": "Neon",
    "gray8": "Grayscale 8 level",
}
