"""Skor takibi."""

CHECKPOINT_DISTANCE = 1000  # her 1000 pikselde bir checkpoint


class ScoreCounter:
    """Mesafe checkpoint'lerinden ve rakip geçişlerinden puan toplar.

    En iyi skor burada tutulmaz; tek kaynak ``highscore.HighScore``
    (``highscore.json``) üzerinden okunur.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.score = 0
        self.count = 0          # geçilen checkpoint sayısı
        self.distance = 0.0     # toplam gidilen yol (piksel)
        self.jump_count = 0     # bu oyundaki zıplama sayısı
        self.rivals_passed = 0  # geçilen rakip araba sayısı
        self._next_checkpoint = CHECKPOINT_DISTANCE

    @property
    def distance_m(self):
        """Gidilen yolun metre cinsinden yaklaşık değeri (10px = 1m)."""
        return int(self.distance / 10)

    def update(self, distance_px):
        """Gidilen mesafeyi işler, checkpoint puanı ekler."""
        self.distance += distance_px
        while self.distance >= self._next_checkpoint:
            self.count += 1
            self.score += 10
            self._next_checkpoint += CHECKPOINT_DISTANCE

    def add(self, points):
        self.score += points

    def add_rival_pass(self, points=25):
        self.rivals_passed += 1
        self.add(points)

    def apply_jump_penalty(self):
        """Zıplama cezası uygular ve silinen puanı döndürür.

        1. zıplama 10, 2. si 20, 3. sü 30 puan siler... Puan 0'a
        inerse altına inmez; 0'da daha fazla silinmez.
        """
        self.jump_count += 1
        penalty = 10 * self.jump_count
        removed = min(penalty, self.score)
        self.score -= removed
        return removed
