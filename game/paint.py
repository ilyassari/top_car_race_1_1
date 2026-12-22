"""Body paint for both player models, including their jump frames."""
from functools import cache

from game.assets import load_image


MODEL_NAMES = ("Classic", "Sport")
# Sprite stem, sampled red body paint and minimum red excess. Sport's
# off-white racing stripes have a slight red cast which should stay intact.
_MODEL_PAINT = (
    ("red_car", (200, 31, 48), 6),
    ("red_car_sport", (200, 14, 30), 16),
)

PAINTS = (
    ("Racing Red", (222, 38, 55)),
    ("Orange", (255, 116, 31)),
    ("Sun Yellow", (255, 208, 35)),
    ("Lime", (133, 225, 47)),
    ("Turquoise", (22, 216, 202)),
    ("Ocean Blue", (35, 122, 255)),
    ("Violet", (157, 90, 254)),
    ("Pearl White", (232, 238, 245)),
)


@cache
def player_image(paint_index, jumping=False, model_index=0):
    """Keep alpha, stripes, highlights and glass intact on the shared sprites."""
    stem, base, threshold = _MODEL_PAINT[model_index]
    suffix = "_jump" if jumping else ""
    original = load_image(f"images/{stem}{suffix}.png")
    if paint_index == 0:
        return original

    color = PAINTS[paint_index][1]
    image = original.copy()
    # Red excess measures how much paint shows through shadows and reflections.
    strength = int(base[0] - (base[1] + base[2]) / 2)
    delta = tuple((new - old) / strength for new, old in zip(color, base))
    for y in range(image.get_height()):
        for x in range(image.get_width()):
            r, g, b, a = image.get_at((x, y))
            pigment = r - (g + b) / 2
            if a and pigment > threshold:
                rgb = [max(0, min(255, round(v + pigment * d)))
                       for v, d in zip((r, g, b), delta)]
                image.set_at((x, y), (*rgb, a))
    return image
