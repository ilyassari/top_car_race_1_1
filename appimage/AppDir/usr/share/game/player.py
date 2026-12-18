"""Oyuncu ve rakip araba sınıfları."""

import random

import pygame

from settings import LANES, BODY_X_NORMAL, BODY_X_JUMP
from game.assets import load_image


def _clip_body_x(image, left, right):
    """Yan kolonları (ayna/boşluk) saydamlaştırılmış görsel kopyası.

    left..right aralığı (uçlar dâhil) gövde kabul edilir; dışındaki
    piksellerin alfası 0 yapılır. Orijinal görsel değişmez.
    """
    clipped = image.copy()
    for x in range(clipped.get_width()):
        if left <= x <= right:
            continue
        for y in range(clipped.get_height()):
            r, g, b, _a = clipped.get_at((x, y))
            clipped.set_at((x, y), (r, g, b, 0))
    return clipped


class PlayerCar(pygame.sprite.Sprite):
    """Kırmızı oyuncu arabası. Şeritler arasında yumuşakça geçiş yapar."""

    JUMP_DURATION = 0.9       # saniye (rakipsiz/minimum havada kalma)
    MAX_JUMP_DURATION = 6.0   # saniye (tam araç geçişinde üst sınır)
    JUMP_COOLDOWN = 1.0       # saniye (ilk iniş beklemesinin tabanı)
    COOLDOWN_STEP = 0.1       # saniye (her zıplamada taban bekleme artışı)
    MAX_BASE_COOLDOWN = 5.0   # saniye (artan parametrenin üst sınırı)
    MOVE_SPEED = 14        # şerit merkezine yaklaşma hızı (px/kare)
    MAX_TILT = 12          # şerit değiştirirken azami yatma açısı (derece)
    # Çarpışma gövdesi x sınırları (aynalar/yan boşluklar hariç, uçlar dâhil)
    BODY_X_NORMAL = (7, 72)  # red_car.png, 80 px genişlik
    BODY_X_JUMP = (9, 91)    # red_car_jump.png, 100 px genişlik

    def __init__(self, x, y):
        super().__init__()
        self.normal_image = load_image("images/red_car.png")
        self.jump_image = load_image("images/red_car_jump.png")
        self.image = self.normal_image
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.bottom = y

        # En yakın şeritten başla.
        self.lane_index = min(
            range(len(LANES)), key=lambda i: abs(LANES[i] - x)
        )
        self.target_x = LANES[self.lane_index]

        # Dahili saat: main döngüsü update(dt) ile ilerletir.
        # (Test edilebilirlik için time.time() yerine dt tabanlı.)
        self._time = 0.0
        self._jump_start = -1000.0
        # O anki zıplama için bir kez hesaplanan süreler. Her karede
        # yeniden hesaplanmaz; böylece dolum göstergesi kararlı ilerler.
        self._jump_duration = self.JUMP_DURATION
        self._cooldown_duration = self.JUMP_COOLDOWN
        self._base_cooldown = self.JUMP_COOLDOWN
        self._jumps_started = 0

        # Yana yatma (tilt): pozitif = saat yönünün tersi (sola yatış)
        self.tilt = 0.0
        self._rotated_cache = {}

        # Çarpışma: kırpılmış (aynasız) gövde maskesi + küçültülmüş hitbox.
        self._clip_cache = {}
        self._collision_rotated_cache = {}
        self._hit_bbox = pygame.Rect(0, 0, 0, 0)
        self.hit_rect = pygame.Rect(self.rect)
        self.mask = None
        self._sync_collision(self.normal_image)

    @property
    def is_airborne(self):
        """Araba şu anda zıplıyor mu?"""
        return (self._time - self._jump_start) < self._jump_duration

    @property
    def jump_progress(self):
        """Zıplamanın tamamlanma oranı (0..1); yerdeyse 0."""
        if not self.is_airborne:
            return 0.0
        elapsed = self._time - self._jump_start
        return max(0.0, min(1.0, elapsed / self._jump_duration))

    @property
    def current_jump_duration(self):
        """Son zıplama için hesaplanan havada kalma süresi (saniye)."""
        return self._jump_duration

    @property
    def current_cooldown(self):
        """Son zıplamanın iniş sonrası toplam bekleme süresi (saniye)."""
        return self._cooldown_duration

    @property
    def next_base_cooldown(self):
        """Bir sonraki zıplamada kullanılacak artan bekleme parametresi."""
        return self._base_cooldown

    @property
    def jump_recharge_progress(self):
        """Tekrar zıplayabilmeye ne kadar kaldığı (0..1); hazırsa 1."""
        if self.can_jump:
            return 1.0
        elapsed = self._time - self._jump_start
        total = self._jump_duration + self._cooldown_duration
        return max(0.0, min(1.0, elapsed / total))

    @property
    def can_jump(self):
        return not self.is_airborne and (
            self._time - self._jump_start
            >= self._jump_duration + self._cooldown_duration
        )

    def switch_left(self):
        if self.lane_index > 0:
            self.lane_index -= 1
            self.target_x = LANES[self.lane_index]

    def switch_right(self):
        if self.lane_index < len(LANES) - 1:
            self.lane_index += 1
            self.target_x = LANES[self.lane_index]

    def start_jump(self, duration=None):
        """Zıplamayı başlatır. Başarılıysa True döner.

        duration verilmezse 0,9 saniyelik varsayılan havada kalma kullanılır;
        Game, yakındaki bir aracı geçmek için gereken süreyi hesaplayıp verir.

        İniş beklemesi iki parametreden oluşur:
        - artan taban: 1,0 sn'den başlar, her zıplamada 0,1 sn artar, en fazla 5 sn;
        - rastgele ek: bu zıplama için bir kez, 0 ile taban-2sn arasındaki
          değerden üretilir (taban 2sn'nin altındaysa 0).
        Toplam bekleme bu ikisinin toplamıdır ve sonraki zıplamaya kadar sabittir.
        """
        if not self.can_jump:
            return False

        requested = self.JUMP_DURATION if duration is None else duration
        self._jump_duration = max(
            self.JUMP_DURATION,
            min(self.MAX_JUMP_DURATION, float(requested)),
        )

        random_max = max(0.0, self._base_cooldown - 2.0)
        random_extra = random.uniform(0.0, random_max) if random_max > 0 else 0.0
        self._cooldown_duration = self._base_cooldown + random_extra
        self._base_cooldown = min(
            self.MAX_BASE_COOLDOWN,
            self._base_cooldown + self.COOLDOWN_STEP,
        )

        self._jumps_started += 1
        self._jump_start = self._time
        self._refresh_image()
        return True

    def _tilted_image(self, base_image):
        """Açıya göre döndürülmüş görseli döndürür (cache'li)."""
        angle = int(round(self.tilt))
        if angle == 0:
            return base_image
        key = (base_image is self.jump_image, angle)
        if key not in self._rotated_cache:
            rotated = pygame.transform.rotate(base_image, angle)
            try:
                rotated = rotated.convert_alpha()
            except pygame.error:
                pass
            self._rotated_cache[key] = rotated
        return self._rotated_cache[key]

    def _clipped_image(self, base):
        """Aynaları/yan boşlukları atılmış çarpışma kopyası (cache'li)."""
        is_jump = base is self.jump_image
        if is_jump not in self._clip_cache:
            left, right = self.BODY_X_JUMP if is_jump else self.BODY_X_NORMAL
            self._clip_cache[is_jump] = _clip_body_x(base, left, right)
        return self._clip_cache[is_jump]

    def _collision_image(self, base):
        """Kırpılmış görselin mevcut yatış açısıyla döndürülmüş hâli."""
        clipped = self._clipped_image(base)
        angle = int(round(self.tilt))
        if angle == 0:
            return clipped
        key = (base is self.jump_image, angle)
        if key not in self._collision_rotated_cache:
            rotated = pygame.transform.rotate(clipped, angle)
            try:
                rotated = rotated.convert_alpha()
            except pygame.error:
                pass
            self._collision_rotated_cache[key] = rotated
        return self._collision_rotated_cache[key]

    def _place_hit_rect(self):
        self.hit_rect.topleft = (
            self.rect.left + self._hit_bbox.x,
            self.rect.top + self._hit_bbox.y,
        )

    def _sync_collision(self, base):
        """Maske ve hitbox boyutunu aktif görsele göre yeniler."""
        collision_image = self._collision_image(base)
        self.mask = pygame.mask.from_surface(collision_image)
        self._hit_bbox = collision_image.get_bounding_rect()
        self.hit_rect = pygame.Rect(
            self._hit_bbox.x, self._hit_bbox.y,
            self._hit_bbox.w, self._hit_bbox.h,
        )
        self._place_hit_rect()

    def _refresh_image(self):
        """Aktif görseli (normal/zıplama + eğim) konum koruyarak uygular."""
        base = self.jump_image if self.is_airborne else self.normal_image
        image = self._tilted_image(base)
        if image is not self.image:
            centerx, bottom = self.rect.centerx, self.rect.bottom
            self.image = image
            self.rect = self.image.get_rect()
            self.rect.centerx = centerx
            self.rect.bottom = bottom
            self._sync_collision(base)
        # Görsel değişmese de şerit hareketi hitbox'u kaydırır.
        self._place_hit_rect()

    def update(self, dt=1 / 60, *args, **kwargs):
        self._time += dt

        # Şerit değişiminde yana yatma: sağa giderse saat yönü (negatif
        # açı), sola giderse tersi; hedefe oturunca düzelir.
        diff = self.target_x - self.rect.centerx
        desired = max(-self.MAX_TILT, min(self.MAX_TILT, -diff * 0.12))
        self.tilt += (desired - self.tilt) * 0.3

        # Hedef şerit merkezine yumuşak hareket.
        if diff:
            step = max(-self.MOVE_SPEED, min(self.MOVE_SPEED, diff))
            self.rect.centerx += step

        self._refresh_image()


class RivalCar(pygame.sprite.Sprite):
    """Beyaz rakip araba. Satır hâlinde doğar (bkz. spawn_row).

    Her satırda ağırlıklı rastgele 1-5 araba aynı hizada, farklı
    şeritlerde çıkar. Satırlar arası aralık araba boyundan (163 px)
    büyük tutulduğu için hiçbir araba diğerinin üzerine binemez.
    Bütün rakipler aynı hızla hareket ettiği için satır düzeni ekranı
    kat ederken korunur.
    """

    # Satırdaki araba sayısı dağılımı: (araç sayısı, ağırlık)
    ROW_SIZE_WEIGHTS = ((1, 70), (2, 20), (3, 5), (4, 4), (5, 1))
    ROW_GAP_MIN = 360  # ardışık satırlar arası en küçük düşey aralık (px)
    ROW_GAP_MAX = 460  # ardışık satırlar arası en büyük düşey aralık (px)
    # Çarpışma gövdesi x sınırları (aynalar/yan boşluklar hariç, uçlar dâhil)
    BODY_X_WHITE = (6, 73)  # white_car.png, 80 px genişlik

    @classmethod
    def spawn_row(cls, y, group):
        """y hizasında, farklı şeritlerde bir satır rakibi gruba ekler."""
        sizes = [size for size, _ in cls.ROW_SIZE_WEIGHTS]
        weights = [weight for _, weight in cls.ROW_SIZE_WEIGHTS]
        count = random.choices(sizes, weights=weights)[0]
        for lane_x in random.sample(LANES, count):
            group.add(cls(lane_x, y))
        return count

    def __init__(self, x, y):
        super().__init__()
        self.image = load_image("images/white_car.png")
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y
        # Kesirli hızlarda konum birikimini tut (LaneLine ile aynı neden).
        self._y = float(y)
        self.passed = False  # oyuncuyu geçti mi? (puan için)

        # Çarpışma: aynaları/yan boşlukları atılmış gövde maskesi + hitbox.
        clipped = _clip_body_x(self.image, *self.BODY_X_WHITE)
        self.mask = pygame.mask.from_surface(clipped)
        self.hit_rect = clipped.get_bounding_rect().move(self.rect.topleft)

    def update(self, speed=5, *args, **kwargs):
        if abs(self._y - self.rect.centery) > 1:
            self._y = float(self.rect.centery)
        self._y += speed
        self.rect.centery = int(round(self._y))
        self.hit_rect.center = self.rect.center
        # Ekrandan çıkarma Game tarafında yapılır (bkz. Game.update);
        # yeni satırları da Game (_ensure_rival_rows) üretir.
