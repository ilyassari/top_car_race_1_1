"""Persistent high scores: best score, longest distance/time, most rivals.

Data is stored in ``highscore.json`` as one record per category:
``{"value": number, "name": "6-letter name"}``. This is the single file
where records are kept; if the file is missing or broken, all records start from 0.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
HIGHSCORE_FILE = BASE_DIR.parent / "data" / "highscore.json"

CATEGORIES = ("score", "distance_m", "duration", "rivals")
DEFAULT_NAME = "PLAYER"
NAME_LENGTH = 6


class HighScore:
    """Yüksek skor defteri: yükleme, kırılan rekor hesabı ve isimli kayıt."""

    def __init__(self, path=HIGHSCORE_FILE):
        self.path = Path(path)
        self.data = {cat: {"value": 0, "name": ""} for cat in CATEGORIES}
        self._load()

    def _load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # yok/bozuk: sıfırdan başla
        if not isinstance(raw, dict):
            return
        for cat in CATEGORIES:
            entry = raw.get(cat)
            if not isinstance(entry, dict):
                continue
            try:
                value = int(entry.get("value", 0))
            except (TypeError, ValueError):
                continue
            name = entry.get("name", "")
            self.data[cat] = {
                "value": max(0, value),
                "name": name[:NAME_LENGTH] if isinstance(name, str) else "",
            }

    def evaluate(self, values):
        """``values`` sözlüğünde mevcut rekoru geçen kategorileri döndür.

        Eşitlik rekor sayılmaz; yalnızca sıkı büyüklük kırar.
        """
        broken = []
        for cat in CATEGORIES:
            try:
                value = int(values.get(cat, 0))
            except (TypeError, ValueError):
                continue
            if value > self.data[cat]["value"]:
                broken.append(cat)
        return broken

    def save(self, name, values, categories=None):
        """Kırılan (veya belirtilen) kategorileri isimle birlikte yaz."""
        clean = (name or DEFAULT_NAME).strip().upper()[:NAME_LENGTH]
        if not clean:
            clean = DEFAULT_NAME
        if categories is None:
            categories = self.evaluate(values)
        for cat in categories:
            try:
                value = int(values.get(cat, 0))
            except (TypeError, ValueError):
                continue
            if value > self.data[cat]["value"]:
                self.data[cat] = {"value": value, "name": clean}
        try:
            self.path.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass
        return categories

    def entry(self, category):
        return self.data[category]
