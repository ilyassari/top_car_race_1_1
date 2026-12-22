"""Short, locally synthesized sounds for the driver and engine."""
from array import array
from functools import lru_cache
from io import BytesIO
from math import exp, sin, tau
from random import Random
import sys
import wave

import pygame

from game.sounds import SoundEffects
from settings import SFX_DEFAULT_VOLUME


_RATE = 22050
# Clip length (seconds), peak level before the game's effects volume.
_CLIPS = {
    "step": (.15, .55), "step_alt": (.15, .50), "open": (.31, .68),
    "belt": (.40, .66), "close": (.38, .80), "start": (1.14, .63), "rev": (1.05, .58),
}


def _impact(samples, noise, at, frequency, decay, level, grit):
    """A brief contact sound followed by the material's damped resonance."""
    first = round(at * _RATE)
    for i in range(first, min(len(samples), first + round(decay * 7 * _RATE))):
        t = (i - first) / _RATE
        phase = tau * frequency * t
        body = sin(phase) + .36 * sin(phase * 2.37)
        edge = grit * noise() * exp(-t * 95)
        samples[i] += level * exp(-t / decay) * (body + edge)


def _motor(samples, noise, ignition):
    phase = air = 0.0
    for i in range(len(samples)):
        t = i / _RATE
        air = .84 * air + .16 * noise()
        if ignition and t < .42:
            # Starter whine rises and dips with compression.
            pulse = .6 + .4 * sin(tau * (8 * t + 5 * t * t))
            whine = sin(tau * (245 * t + 173 * t * t) + 2.5 * pulse)
            samples[i] += pulse * (.38 * whine + air + .1 * noise())
        run = t - .385 if ignition else t
        if run < 0:
            continue
        if ignition:
            hz = 49 + 66 * exp(-run * 6) + 2 * sin(run * 34)
            power = .50 + .62 * exp(-run * 6)
        else:
            hz = 62 + 162 * (1 - exp(-run * 2.5))
            power = .52 + .42 * min(1, run * 3)
        phase += tau * hz / _RATE
        rumble = sin(phase) + .47 * sin(phase * 2 + .6) + .23 * sin(phase * 3)
        exhaust = (.5 + .5 * sin(phase)) ** 4
        samples[i] += (rumble + exhaust * (1.7 * air + .2 * sin(phase * 6))) * (
            power * min(1, run * 40, (len(samples) - i) / (_RATE * .24)))


@lru_cache(maxsize=len(_CLIPS))
def _clip(name):
    seconds, peak = _CLIPS[name]
    samples = [0.0] * round(seconds * _RATE)
    rng = Random(name)

    def noise():
        return rng.random() * 2 - 1

    def hit(*args):
        _impact(samples, noise, *args)

    if name.startswith("step"):
        # Heel, then sole. Alternate shoes instead of repeating a single tap.
        pitch = 1.0 if name == "step" else .93
        hit(0, 183 * pitch, .023, .72, 1.1)
        hit(.002, 1080 * pitch, .005, .55, .8)
        hit(.049, 310 * pitch, .013, .36, 1.8)
    elif name == "open":
        hit(0, 820, .009, .55, 1.3)
        hit(.067, 363, .021, .92, 1.3)
        hit(.077, 137, .043, .62, .4)
        hit(.108, 1590, .012, .22, .25)
    elif name == "belt":
        for i in range(round(.24 * _RATE)):
            t = i / _RATE
            samples[i] = noise() * sin(tau * t / .48) * (.11 + .034 * sin(tau * t * 94))
        hit(.238, 2100, .005, .45, .6)
        hit(.260, 1210, .009, .74, 1.3)
        hit(.267, 418, .017, .52, .6)
        hit(.298, 1730, .006, .24, .45)
    elif name == "close":
        hit(0, 361, .013, .55, 1.2)
        hit(.012, 84, .064, 1.2, .5)
        hit(.016, 148, .038, .73, .8)
        hit(.032, 670, .013, .49, 1.25)
    else:
        if name == "start":
            hit(0, 920, .008, .62, 1.1)
            hit(.383, 94, .055, .96, .7)
        _motor(samples, noise, name == "start")

    # SDL converts this in-memory mono WAV to the active mixer's format.
    gain = 32767 * peak / max(map(abs, samples))
    pcm = array("h", (round(s * gain) for s in samples))
    if sys.byteorder != "little":
        pcm.byteswap()
    stream = BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, _RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    return stream.getvalue()


class EntryAudio:
    def __init__(self, volume=SFX_DEFAULT_VOLUME):
        self.sounds = {}
        self._alternate = False
        if not pygame.mixer.get_init():
            return
        for name in _CLIPS:
            try:
                sound = pygame.mixer.Sound(file=BytesIO(_clip(name)))
                sound.set_volume(volume)
                self.sounds[name] = sound
            except pygame.error:
                continue

    def play(self, name):
        if name == "step":
            if self._alternate:
                name = "step_alt"
            self._alternate = not self._alternate
        sound = self.sounds.get(name)
        if sound and pygame.mixer.get_init():
            # Leave the numbered countdown, jump and collision channels untouched.
            index = len(SoundEffects.FILES)
            if index < pygame.mixer.get_num_channels():
                pygame.mixer.Channel(index).play(sound)
            else:
                sound.play()

    def stop(self):
        self._alternate = False
        if pygame.mixer.get_init():
            for sound in self.sounds.values():
                sound.stop()
