"""Oyuncu ve rakip araba sınıfları."""

import random
from functools import cache

import pygame

import settings
from settings import LANES
from game.assets import load_image
from game.paint import player_image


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
    """Seçilen renkteki oyuncu arabası."""

    JUMP_DURATION = 0.9       # saniye (rakipsiz/minimum havada kalma)
    MAX_JUMP_DURATION = 6.0   # saniye (tam araç geçişinde üst sınır)
    JUMP_COOLDOWN = 1.0       # saniye (ilk iniş beklemesinin tabanı)
    COOLDOWN_STEP = 0.1       # saniye (her zıplamada taban bekleme artışı)
    MAX_BASE_COOLDOWN = 5.0   # saniye (artan parametrenin üst sınırı)
    MOVE_SPEED = 14        # şerit merkezine yaklaşma hızı (px/kare)
    MAX_TILT = 12          # şerit değiştirirken azami yatma açısı (derece)
    # Çarpışma gövdesi x sınırları (aynalar/yan boşluklar hariç, uçlar dâhil)
    # Her model için normal ve zıplama görsellerinin sınırları.
    BODY_BOUNDS = (
        (settings.BODY_X_NORMAL, settings.BODY_X_JUMP),
        ((5, 74), (6, 93)),
    )

    def __init__(self, x, y, paint_index=0, model_index=0):
        super().__init__()
        self.model_index = model_index
        self.normal_image = player_image(paint_index, False, model_index)
        self.jump_image = player_image(paint_index, True, model_index)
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
        # Hız düşerse rakibi geçebilmek için havada kalma süresi uzayabilir.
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

        # Hasar puanı (6 = sağlam, 0 = kaza)
        self.max_damage = 6
        self.damage = self.max_damage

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

    def ensure_airtime(self, remaining):
        """Hızlanma biterse havada kalma süresini gerekirse uzat."""
        elapsed = self._time - self._jump_start
        self._jump_duration = min(self.MAX_JUMP_DURATION,
                                  max(self._jump_duration, elapsed + remaining))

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
            normal, jump = self.BODY_BOUNDS[self.model_index]
            self._clip_cache[is_jump] = _clip_body_x(base, *(jump if is_jump else normal))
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
        if self.damage < self.max_damage:
            image = self.damage_overlay(image)
        if image is not self.image:
            centerx, bottom = self.rect.centerx, self.rect.bottom
            self.image = image
            self.rect = self.image.get_rect()
            self.rect.centerx = centerx
            self.rect.bottom = bottom
            self._sync_collision(base)
        # Görsel değişmese de şerit hareketi hitbox'u kaydırır.
        self._place_hit_rect()

    def apply_damage(self, amount: int, shield_active: bool = False) -> int:
        """Hasar puanını alır ve kalkan aktifse 3 puan indirir (minimum 0).
        
        Returns the remaining damage level.
        """
        if shield_active:
            amount = max(0, amount - 3)
        self.damage = max(0, self.damage - amount)
        return self.damage

    def damage_overlay(self, image):
        """Hasar seviyesine göre araba üzerine çizik ve koyulaşma overlay üretir.
        
        image: pygame.Surface (normal veya zıplama halindeki sprite)
        Yönetim: bu overlay, main.py'de blit edilir.
        """
        if self.damage <= 0 or image is None:
            return image
        dmg = image.copy()
        w, h = dmg.get_size()
        cx, cy = w // 2, h // 2
        if self.damage <= 4:
            # Hafif çizikler (can 4-5) - daha açık renk, daha geniş
            pygame.draw.line(dmg, (160, 160, 160), (cx - 20, cy - 20), (cx - 5, cy - 5), 2)
            pygame.draw.line(dmg, (160, 160, 160), (cx + 5, cy + 5), (cx + 15, cy + 15), 2)
        elif self.damage <= 3:
            # Orta çizikler ve hafif koyulaşma (can 2-3)
            pygame.draw.line(dmg, (140, 140, 140), (cx - 30, cy - 10), (cx + 10, cy + 30), 3)
            pygame.draw.rect(dmg, (120, 120, 120), (cx - 15, cy - 15, 30, 30), border_radius=5)
        elif self.damage <= 2:
            # Orta çizikler (can 2-3)
            pygame.draw.line(dmg, (120, 120, 120), (cx - 40, cy), (cx + 40, cy), 4)
            pygame.draw.line(dmg, (100, 100, 100), (cx, cy - 40), (cx, cy + 40), 4)
            pygame.draw.polygon(dmg, (100, 100, 100), [(cx - 20, cy - 10), (cx + 10, cy - 30), (cx + 20, cy - 10)])
        else:
            # Ağır çizikler ve çökmüş kaporta görünümü (can 1)
            pygame.draw.line(dmg, (80, 80, 80), (cx - 50, cy), (cx + 50, cy), 6)
            pygame.draw.line(dmg, (80, 80, 80), (cx, cy - 50), (cx, cy + 50), 6)
            pygame.draw.polygon(dmg, (70, 70, 70), [(cx - 25, cy - 35), (cx + 25, cy - 35), (cx, cy - 55)])
        return dmg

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
    """Farklı şeritlerde aynı hizada doğan rakip araçlar."""

    ROW_SIZE_WEIGHTS = settings.ROW_SIZE_WEIGHTS
    ROW_GAP_MIN = settings.ROW_GAP_MIN
    ROW_GAP_MAX = settings.ROW_GAP_MAX

    # Görsel, seçilme ağırlığı, aynalar hariç gövdenin x sınırları.
    VEHICLES = (
        ("white_car", 15, settings.BODY_X_WHITE),
        ("white_car_suv", 15, (7, 72)),
        ("red_car_sport", 15, (5, 74)),
        ("blue_car_gt", 15, (8, 71)),
        ("yellow_taxi", 15, (6, 73)),
        ("orange_truck", 10, (7, 72)),
        ("green_motorbike", 7.5, (2, 43)),
        ("blue_motorbike", 7.5, (2, 43)),
    )
    VEHICLE_WEIGHTS = tuple(weight for _, weight, _ in VEHICLES)

    @staticmethod
    @cache
    def _collision_data(image, body_x):
        """Aynı görseli kullanan araçlar maskeyi paylaşır."""
        clipped = _clip_body_x(image, *body_x)
        return pygame.mask.from_surface(clipped), clipped.get_bounding_rect(128)

    @classmethod
    def spawn_row(cls, y, group):
        """y hizasında, farklı şeritlerde bir satır rakibi gruba ekler."""
        sizes = [size for size, _ in cls.ROW_SIZE_WEIGHTS]
        weights = [weight for _, weight in cls.ROW_SIZE_WEIGHTS]
        count = random.choices(sizes, weights=weights)[0]
        row = [cls(x, y) for x in random.sample(LANES, count)]
        if group:
            # Keep the original minimum bumper-to-bumper landing space even
            # when a longer truck is in this row or the preceding one.
            clearance = cls.ROW_GAP_MIN - load_image("images/white_car.png").get_height()
            limit = min(r.rect.top for r in group) - clearance
            shift = limit - max(r.rect.bottom for r in row)
            if shift < 0:
                for rival in row:
                    rival.update(speed=shift)
        group.add(*row)
        return count

    def __init__(self, x, y):
        super().__init__()
        self.model, _, body_x = random.choices(self.VEHICLES, self.VEHICLE_WEIGHTS)[0]
        self.image = load_image(f"images/{self.model}.png")
        self.rect = self.image.get_rect(center=(x, y))
        # Hasar puanı: motorsiklet -1, otomobil -2, tır -4
        if self.model in ("green_motorbike", "blue_motorbike"):
            self.damage_value = 1
        elif self.model == "orange_truck":
            self.damage_value = 4
        else:
            self.damage_value = 2
        # Kesirli hızlarda konum birikimini tut (LaneLine ile aynı neden).
        self._y = float(y)
        self.passed = False  # oyuncuyu geçti mi? (puan için)

        self.mask, self._hit_bbox = self._collision_data(self.image, body_x)
        self.hit_rect = self._hit_bbox.move(self.rect.topleft)

    def update(self, speed=5, *args, **kwargs):
        if abs(self._y - self.rect.centery) > 1:
            self._y = float(self.rect.centery)
        self._y += speed
        self.rect.centery = int(round(self._y))
        self.hit_rect.topleft = (self.rect.x + self._hit_bbox.x,
                                 self.rect.y + self._hit_bbox.y)
        # Ekrandan çıkarma Game tarafında yapılır (bkz. Game.update);
        # yeni satırları da Game (_ensure_rival_rows) üretir.
