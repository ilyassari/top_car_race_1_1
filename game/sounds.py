"""Arka plan müziği ve ses efektleri (güvenli yükleme ile).

Üst üste binmeyi önleme:
- BackgroundMusic dosyayı bir kez yükler; play() zaten çalıyorsa
  hiçbir şey yapmaz (menüde başlayan müzik oyuna geçince yeniden başlamaz).
- Geri sayımda her adım önceki sesi keser. Diğer efektler kendi
  kanallarında çalarken tekrar başlatılmaz.
"""

import pygame
from pathlib import Path

from settings import ASSETS_DIR, SFX_DEFAULT_VOLUME, SFX_VOLUMES


class BackgroundMusic:
    def __init__(self, volume=0.45):
        self.volume = volume
        self.path = str(ASSETS_DIR / "sounds/background.mp3")
        self._loaded = False
        self._playing = False
        try:
            pygame.mixer.music.load(self.path)
            pygame.mixer.music.set_volume(self.volume)
            self._loaded = True
        except pygame.error:
            self._loaded = False

    @property
    def playing(self):
        return self._playing

    def play(self):
        """Müziği başlatır. Zaten çalıyorsa hiçbir şey yapmaz."""
        if self._playing:
            return
        try:
            if not self._loaded:
                pygame.mixer.music.load(self.path)
                pygame.mixer.music.set_volume(self.volume)
                self._loaded = True
            pygame.mixer.music.play(loops=-1)
            self._playing = True
        except pygame.error:
            self._playing = False

    def stop(self):
        self._playing = False
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def set_muted(self, muted):
        try:
            pygame.mixer.music.set_volume(0.0 if muted else self.volume)
        except pygame.error:
            pass


class SoundEffects:
    """Ses dosyalarından biri eksikse oyun yine de çalışır (ses=None).
    
    Geri sayım adımları ortak bir kanal kullanır.
    """
    
    FILES = {
        "countdown": "sounds/countdown.wav",
        "jumping": "sounds/jumping.wav",
        "passing": "sounds/passing.wav",
        "hit_rival": "sounds/hit_rival.wav",
        "gather_fuel": "sounds/gather_fuel.wav",
        "game_over": "sounds/game_over.wav",
    }
    
    def __init__(self, volume=SFX_DEFAULT_VOLUME):
        self.volume = volume
        self._sounds = {
            name: self._load(filename, volume) for name, filename in self.FILES.items()
        }
        self._countdown_steps = self._split_countdown(self._sounds.pop("countdown", None))
        try:
            available = pygame.mixer.get_num_channels()
            self._channels = {
                name: pygame.mixer.Channel(index)
                for index, name in enumerate(self.FILES) if index < available
            }
        except pygame.error:
            self._channels = {}

    @staticmethod
    def _split_countdown(sound):
        """Split the decoded WAV at quiet boundaries around 3, 2, 1 and GO."""
        mixer = pygame.mixer.get_init()
        if sound is None or mixer is None:
            return ()
        rate, bits, channels = mixer
        frame_bytes = channels * (abs(bits) // 8)
        # Seconds in the original recording. Use the mixer's resampled format.
        spans = ((0.045, 0.760), (1.134, 1.850), (2.225, 2.945), (3.325, 5.220))
        try:
            raw = sound.get_raw()
            clips = []
            for start, end in spans:
                first = round(start * rate) * frame_bytes
                last = round(end * rate) * frame_bytes
                if first >= len(raw):
                    return ()
                clip = pygame.mixer.Sound(buffer=raw[first:last])
                clip.set_volume(sound.get_volume())
                clips.append(clip)
            return tuple(clips)
        except (pygame.error, ValueError):
            return ()

    @classmethod
    def _load(cls, filename, base_volume=SFX_DEFAULT_VOLUME):
        try:
            sound = pygame.mixer.Sound(str(ASSETS_DIR / filename))
            name = cls._name_from_filename(filename)
            sound.set_volume(base_volume * SFX_VOLUMES.get(name, 1.0))
            return sound
        except (pygame.error, FileNotFoundError):
            return None

    @staticmethod
    def _name_from_filename(filename):
        """'sounds/countdown.wav' -> 'countdown'"""
        stem = Path(filename).stem
        return stem

    def set_volume(self, volume):
        """Set base volume for all sound effects (individual ratios are kept)."""
        self.volume = volume
        self._apply_volume(volume)

    def set_muted(self, muted):
        """Mute/unmute all sound effects while keeping individual volume ratios."""
        self._apply_volume(0.0 if muted else self.volume)

    def _apply_volume(self, volume):
        for name, sound in self._sounds.items():
            if sound is None:
                continue
            try:
                sound.set_volume(volume * SFX_VOLUMES.get(name, 1.0))
            except pygame.error:
                pass

        for clip in self._countdown_steps:
            try:
                clip.set_volume(volume * SFX_VOLUMES["countdown"])
            except pygame.error:
                pass

    def _play(self, name):
        sound = self._sounds.get(name)
        if sound is None:
            return
        channel = self._channels.get(name)
        try:
            if channel is not None:
                if channel.get_busy():
                    return  # bu efekt zaten çalıyor; üst üste bindirme
                channel.play(sound)
            else:
                sound.play()
        except pygame.error:
            pass

    def play_countdown(self, step):
        """Play step 0..3 immediately, including when a race is restarted."""
        channel = self._channels.get("countdown")
        if (channel is None or not 0 <= step < len(self._countdown_steps)
                or pygame.mixer.get_init() is None):
            return
        try:
            channel.play(self._countdown_steps[step])
        except pygame.error:
            pass

    def play_jump(self):
        self._play("jumping")

    def play_passing(self):
        self._play("passing")

    def play_hit(self):
        self._play("hit_rival")

    def play_gather_fuel(self):
        self._play("gather_fuel")

    def play_game_over(self):
        self._play("game_over")
