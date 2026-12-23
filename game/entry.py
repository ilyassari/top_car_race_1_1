"""Overhead walk to the driver's side, boarding and the pullback to the grid."""
import math

import pygame as pg
from pygame import Vector2 as Vec


ENTRY_DURATION = 5.4
FOOTFALLS = tuple(.18 + i * .26 for i in range(6))
LATCH, BUCKLE, SHUT, IGNITION = 1.65, 3.04, 3.91, 4.30
CUES = tuple((t, "step") for t in FOOTFALLS) + (
    (LATCH, "open"), (BUCKLE, "belt"), (SHUT, "close"), (IGNITION, "start"),
)

INK = (11, 17, 26)
SUIT = (233, 239, 242)
TRIM = (92, 116, 137)


def _ease(t, start, end):
    p = max(0., min(1., (t - start) / (end - start)))
    return p * p * (3 - 2 * p)


def _tint(rgb, amount):
    return tuple(min(255, round(c * amount)) for c in rgb[:3])


class _Layer:
    """Local coordinates in car pixels, supersampled for the close-up."""
    def __init__(self, width, height):
        self.surface = pg.Surface((width * 6, height * 6), pg.SRCALPHA)
        self.center = Vec(self.surface.get_rect().center)

    def point(self, v):
        return self.center + v * 6

    def dot(self, color, pos, radius):
        pg.draw.circle(self.surface, color, self.point(pos), round(radius * 6))

    def line(self, color, a, b, width):
        pg.draw.line(self.surface, color, self.point(a), self.point(b), round(width * 6))
        for p in (a, b):
            self.dot(color, p, width / 2)

    def poly(self, color, points):
        pg.draw.polygon(self.surface, color, [self.point(p) for p in points])

    def blit(self, screen, center, zoom=3):
        image = pg.transform.smoothscale_by(self.surface, zoom / 6)
        screen.blit(image, image.get_rect(center=center))


def _helmet(layer, at, heading, paint):
    """Car-paint shell, center stripe, smoked visor and reflected sky."""
    forward = Vec(1, 0).rotate(heading)
    across = Vec(-forward.y, forward.x)

    def p(x, y):
        return at + forward * x + across * y

    # Darker shade for shell base
    shell_dark = tuple(max(0, c - 60) for c in paint)
    # Lighter highlight
    shell_light = tuple(min(255, c + 40) for c in paint)
    # Bright stripe
    stripe = tuple(min(255, c + 80) for c in paint)

    layer.dot(INK, at, 8.6)
    layer.dot(shell_dark, at, 8.05)
    layer.dot(paint, at - Vec(.45, .55), 7.65)
    layer.dot(shell_light, at - Vec(1.6, 1.55), 5.8)
    layer.line(INK, p(-7.3, 0), p(5, 0), 2.8)
    layer.line(stripe, p(-7.4, 0), p(4, 0), 1.15)
    layer.poly(INK, [p(x, y) for x, y in (
        (0, -7.5), (4.4, -7), (7.5, -4.4), (8.5, 0), (7.5, 4.4),
        (4.4, 7), (0, 7.5), (2.9, 3.5), (3.4, 0), (2.9, -3.5))])
    layer.poly((41, 79, 104), [p(2, -6.5), p(5.3, -5.3), p(7.5, 0),
                                p(6.7, 3), p(4.4, 1.5), p(4, -2.7)])
    layer.line((137, 226, 248), p(3.2, -5.5), p(4.8, -2.5), .7)
    layer.line((255, 248, 183), p(-4.3, -4.3), p(-2.2, -5.6), 1.1)
    for sign in (-1, 1):
        layer.dot((151, 164, 170), p(.4, 7 * sign), .65)


def _walk(screen, center, t, handle, paint):
    """Plant alternating feet, reach with the left hand, then duck under the roof."""
    if t >= 3.02:
        return
    phase = (t - FOOTFALLS[0]) / .26
    walk = min(1., t / 1.56)
    follow = _ease(t, 1.76, 2.16)
    enter = _ease(t, 2.18, 2.99)
    reach = _ease(t, 1.30, LATCH) * (1 - _ease(t, 2.34, 2.61))
    stride = 1 - _ease(t, 1.28, 1.60)
    swing = math.cos(phase * math.pi) * stride
    body = Vec(-163 + 113 * walk, 33 - 12 * walk + 1.2 * swing)
    body += Vec(-11, -7) * follow
    body = body.lerp(Vec(-16, -12), enter)
    heading = -6 - 16 * _ease(t, 1.24, 1.65) - 65 * _ease(t, 2.48, 3.01)
    front = Vec(1, 0).rotate(heading)
    side = Vec(-front.y, front.x)
    layer = _Layer(76, 76)

    def p(x, y):
        return front * x + side * y

    for r, alpha in ((17, 30), (14, 53), (11, 77)):
        layer.dot((0, 3, 9, alpha), Vec(1.7, 4), r)
    for sign in (-1, 1):
        # A leading foot is planted while the opposite arm swings forward.
        foot_phase = (phase + (1 if sign < 0 else 0)) % 2
        # During ground contact the foot moves back at the body's forward speed.
        step = (1 - 2 * foot_phase if foot_phase < 1
                else 2 * _ease(foot_phase, 1, 2) - 1) * stride
        ankle = p(9.4 * step - 3 - 6 * math.sin(math.pi * enter), sign * 5)
        toe = ankle + p(6, sign * .45)
        knee = p(3 + 5.4 * step, sign * 4.6)
        layer.line(INK, ankle, toe, 5.8)
        layer.line((58, 68, 84), ankle, toe - front * .6, 4)
        layer.line(SUIT, toe - front * .9, toe, 3.3)
        layer.line(INK, ankle, knee, 6)
        layer.line((74, 92, 111), ankle, knee, 4.5)
        layer.line(INK, p(0, sign * 3.7), knee, 6.8)
        layer.line(TRIM, p(0, sign * 3.7), knee, 5)

    layer.line(INK, p(0, -7), p(0, 7), 13)
    layer.line(TRIM, p(-.5, -7), p(-.5, 7), 11)
    layer.line(SUIT, p(.3, -7.6), p(.3, 7.6), 9)
    for sign in (-1, 1):
        swing_arm = -sign * swing
        shoulder = p(1.7 * swing_arm, sign * 9)
        elbow = p(-2 + 5.7 * swing_arm, sign * 13.1)
        glove = p(4 + 8.8 * swing_arm, sign * 12.3)
        if sign < 0:
            glove = glove.lerp(handle - body, reach)
            elbow = elbow.lerp((shoulder + glove) * .5 + p(-1, -3), reach)
        else:
            glove = glove.lerp(p(10, 7), enter)
        for a, b in ((elbow, glove), (shoulder, elbow)):
            layer.line(INK, a, b, 6.6)
            layer.line(TRIM, a, b, 5.5)
            layer.line(SUIT, a - Vec(.45, .5), b - Vec(.45, .5), 4.2)
        layer.dot(INK, glove, 3.45)
        layer.line((65, 76, 96), glove - front, glove + front, 3.5)
        layer.dot(SUIT, glove + side * sign - Vec(.45, .55), 1.15)
        layer.line(paint, shoulder, shoulder.lerp(elbow, .38), 4.5)
    nod = .75 * abs(swing) + 2.9 * math.sin(math.pi * enter)
    _helmet(layer, p(1 + nod, 0), heading + 3 * swing, paint)
    layer.blit(screen, center + body * 3)


def _door(screen, center, hinge, angle, paint):
    """The door, trim, window, mirror and handle rotate about the front post."""
    layer = _Layer(104, 100)
    axis = Vec(0, 1).rotate(angle)
    normal = Vec(axis.y, -axis.x)

    def pt(x, y):
        return normal * x + axis * y

    def panel(color, *points):
        layer.poly(color, [pt(*point) for point in points])

    edge = ((-2, 0), (1, -1), (6.6, 7), (7, 37), (4.5, 40), (-2, 39))
    panel(INK, *edge)
    panel(paint, (-1.6, .4), (.5, .4), (3.6, 7), (3.8, 39), (-1.6, 38.3))
    panel(_tint(paint, .55), (-1.6, 36), (4, 36.5), (4.4, 39.4), (-1.7, 38.3))
    panel((35, 54, 74), (1.1, 2.6), (6, 7.6), (6.2, 36.7), (1.2, 36.5))
    panel((88, 123, 142), (1.4, 6), (5.9, 10.1), (5.9, 19.5), (1.4, 15))
    panel((103, 135, 148), (1.4, 17), (6, 22), (6, 24), (1.4, 19))
    layer.line(SUIT, pt(.6, 3.5), pt(.6, 35.5), .55)
    layer.line((118, 135, 147), pt(6.1, 8), pt(6.1, 36.6), .6)
    panel(_tint(paint, .50), (-.8, .2), (-6.7, 2.8), (-7.3, 7.5), (-.2, 5.7))
    panel(paint, (-.7, .4), (-6.3, 2.9), (-7, 6.5), (-1.1, 4.6))
    layer.line(INK, pt(-.5, 29), pt(-.5, 34), 1.6)
    layer.line((196, 209, 213), pt(-.85, 29), pt(-.85, 33), .7)
    layer.blit(screen, center + hinge * 3)


def _cockpit(screen, center, zoom, t, paint):
    """The driver settles behind the tinted windshield and pulls the belt across."""
    visibility = _ease(t, 2.67, 2.98) * (1 - _ease(t, 4.55, 5.19))
    if not visibility:
        return
    glass = _Layer(60, 32)
    pull = _ease(t, BUCKLE, BUCKLE + .26)
    buckle = Vec(-10, -1).lerp(Vec(8, 11), pull)
    glass.line(INK, Vec(-10, 5), Vec(10, 5), 10)
    glass.line(SUIT, Vec(-9, 4), Vec(9, 4), 8)
    glass.line(INK, Vec(-10, -1), buckle, 3.2)
    glass.line((216, 40, 35), Vec(-10, -1), buckle, 1.7)
    hand = Vec(10, -3).lerp(buckle, _ease(t, 2.95, 3.05) * (1 - _ease(t, 3.3, 3.5)))
    glass.line(TRIM, Vec(10, 5), hand, 4)
    glass.dot(INK, hand, 2.7)
    _helmet(glass, Vec(.65, -3.1 - 2 * math.sin(math.pi * pull)), -90 - 24 * (1 - pull), paint)
    glass.surface.set_alpha(round(107 * visibility))
    old_clip = screen.get_clip()
    screen.set_clip(pg.Rect(center.x - 25 * zoom, center.y - 34 * zoom, 27 * zoom, 19.5 * zoom))
    glass.blit(screen, center + Vec(-13, -19) * zoom, zoom)
    screen.set_clip(old_clip)


def _lights(screen, center, zoom, t):
    """Warm headlamps catch on ignition, then blend back into the ordinary sprite."""
    power = _ease(t, IGNITION + .30, IGNITION + .42) * (1 - _ease(t, 4.99, ENTRY_DURATION))
    if power <= 0:
        return
    beam = pg.Surface((120, 166))
    for row in range(128):
        intensity = (row / 128) ** 2
        spread = 58 - 44 * row / 128
        pg.draw.line(beam, _tint((61, 58, 38), intensity),
                     (60 - spread, row), (60 + spread, row))
    for radius in range(36, 0, -1):
        pg.draw.circle(beam, _tint((254, 226, 156), math.exp(-radius / 13)), (60, 128), radius)
    pg.draw.line(beam, (255, 249, 218), (48, 128), (72, 128), 6)
    beam = pg.transform.smoothscale_by(beam, zoom / 3)
    beam.fill(_tint((255, 255, 255), power), special_flags=pg.BLEND_RGB_MULT)
    for side in (-1, 1):
        origin = center + Vec(side * 22, -74) * zoom
        screen.blit(beam, origin - Vec(60, 128) * (zoom / 3), special_flags=pg.BLEND_RGB_ADD)


class DriverEntry:
    """Keep the original car sprite and all collision data untouched."""
    def __init__(self, player):
        self.car = player.normal_image
        self.paint = self.car.get_at((22, 23))[:3]
        self.hinge = Vec(-34, -25) if player.model_index else Vec(-32.5, -26)
        self.closed = pg.transform.smoothscale_by(self.car, 3)
        self.open = self.closed.copy()
        # The mirror travels with the door. Expose a dark sill below the roof.
        hinge_x = round((40 + self.hinge.x) * 3)
        self.open.fill((0, 0, 0, 0), (0, 154, hinge_x, 42))
        pg.draw.polygon(self.open, INK, ((hinge_x, 168), (40, 201), (41, 282),
                                         (hinge_x + 2, 286), (hinge_x, 277)))
        pg.draw.line(self.open, (84, 98, 109), (hinge_x + 3, 194), (hinge_x + 3, 280), 3)

    def draw(self, screen, player, t):
        # Scale the stationary track about a point near the rear of the car.
        # At 1x this matches the exact first frame of the countdown.
        zoom = 3 - 2 * _ease(t, 4.62, ENTRY_DURATION)
        pivot = Vec(player.rect.centerx - 66, screen.get_height())
        center = pivot + (Vec(player.rect.center) - pivot) * zoom
        size = Vec(screen.get_size())
        origin = pivot * (1 - 1 / zoom)
        view = pg.Rect(int(origin.x), int(origin.y),
                       math.ceil(size.x / zoom) + 2, math.ceil(size.y / zoom) + 2)
        view = view.clip(screen.get_rect())
        road = pg.transform.smoothscale_by(screen.subsurface(view), zoom)
        screen.blit(road, pivot + (Vec(view.topleft) - pivot) * zoom)

        opening = _ease(t, LATCH + .07, 2.19)
        closing = _ease(t, 3.48, SHUT)
        angle = 69 * opening * (1 - closing)
        if angle > 0:
            tip = self.hinge + Vec(0, 39).rotate(angle)
            shade = _Layer(112, 108)
            shade.line((0, 0, 0, 80), Vec(0, 5), tip - self.hinge + Vec(0, 5), 10)
            shade.blit(screen, center + self.hinge * 3)
        handle = self.hinge + Vec(0, 32).rotate(angle)
        _walk(screen, center, t, handle, self.paint)
        image = self.open if angle > 0 else self.closed
        if SHUT < t < SHUT + .22:
            dt = t - SHUT
            center.x += 3 * math.sin(dt * 30) * math.exp(-dt * 13)
        if zoom < 3:
            image = pg.transform.smoothscale_by(self.car, zoom)
        screen.blit(image, image.get_rect(center=center))
        _cockpit(screen, center, zoom, t, self.paint)
        if angle > 0:
            # The left glove takes the inside pull, then slips beneath the roof.
            grip = _ease(t, 3.32, 3.52) * (1 - _ease(t, 3.68, 3.84))
            if grip:
                arm = _Layer(84, 74)
                pull = Vec(5, 18).rotate(angle) * grip
                elbow = pull * .45 + Vec(2, 8)
                arm.line(INK, Vec(3, 10), elbow, 6)
                arm.line(INK, elbow, pull, 6)
                arm.line(SUIT, elbow, pull, 4)
                arm.dot(INK, pull, 3.4)
                arm.blit(screen, center + self.hinge * 3)
            _door(screen, center, self.hinge, angle, self.paint)
        _lights(screen, center, zoom, t)
