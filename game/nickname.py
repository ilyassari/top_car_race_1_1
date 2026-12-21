"""Local player selection and nickname entry."""
import pygame

from game.highscore import NAME_LENGTH
from game.local_data import read_json, write_json
from settings import SCREEN_WIDTH

_ALLOWED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZÇĞİÖŞÜ0123456789-_.!?+*@ ")
CENTER = SCREEN_WIDTH // 2


def valid_nickname(name):
    return (isinstance(name, str) and 1 <= len(name) <= NAME_LENGTH
            and name == name.strip() and all(char in _ALLOWED for char in name))


class NicknameInput:
    PREV = pygame.Rect(CENTER - 211, 181, 48, 48)
    NEXT = pygame.Rect(CENTER + 163, 181, 48, 48)
    PLAYER = pygame.Rect(CENTER - 144, 173, 288, 64)
    DELETE = pygame.Rect(CENTER - 173, 268, 163, 48)
    SELECT = pygame.Rect(CENTER + 10, 268, 163, 48)
    # Keep confirmation outside the original click targets in case of a double click.
    REMOVE = DELETE.move(0, 60)
    CANCEL = SELECT.move(0, 60)
    FIELD = pygame.Rect(CENTER - 173, 401, 346, 56)
    CREATE = pygame.Rect(CENTER - 140, 470, 280, 44)
    FIRST_FIELD = pygame.Rect(CENTER - 163, 302, 326, 56)
    FIRST_CREATE = pygame.Rect(CENTER - 140, 373, 280, 44)

    def __init__(self, path):
        self.path = path
        data = read_json(path)
        last = data.get("nickname")
        # Older profiles contain a single nickname without a player list.
        names = data.get("players")
        if not isinstance(names, list):
            names = [last]
        self.players = list(dict.fromkeys(n for n in names if valid_nickname(n)))
        self.index = self.players.index(last) if last in self.players else 0
        self.reset()

    def reset(self, current=""):
        if current in self.players:
            self.index = self.players.index(current)
        self.name = ""
        self.focus = self.default_focus
        self.error = ""

    @property
    def default_focus(self):
        if not self.players:
            return "new"
        return "player" if len(self.players) > 1 else "select"

    @property
    def selected(self):
        return self.players[self.index] if self.players else ""

    @property
    def confirming(self):
        return self.focus in ("remove", "cancel")

    def save(self, name):
        if name not in self.players:
            self.players.append(name)
        self.index = self.players.index(name)
        return write_json(self.path, {"nickname": name, "players": self.players})

    def remove_selected(self, current):
        remaining = self.players.copy()
        remaining.pop(self.index)
        idx = min(self.index, max(0, len(remaining) - 1))
        last = remaining[idx] if remaining else ""
        if current in remaining:
            last = current
        if not write_json(self.path, {"nickname": last, "players": remaining}):
            self.error = "Could not delete player. Try again."
            return False
        self.players = remaining
        self.index = idx
        self.reset()
        return True

    @property
    def can_submit(self):
        return valid_nickname(self.name.strip())

    def type_text(self, text):
        for char in text:
            if len(self.name) >= NAME_LENGTH:
                break
            char = char.upper()
            if char in _ALLOWED and (char != " " or self.name):
                self.focus = "new"
                self.name += char

    def _browse(self, step):
        self.index = (self.index + step) % len(self.players)
        self.focus = self.default_focus

    def _move(self, key):
        if not self.players:
            return
        step = 1 if key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB) else -1
        if self.confirming:
            if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                self.focus = "cancel" if self.focus == "remove" else "remove"
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            if self.focus in ("select", "delete"):
                self.focus = "delete" if self.focus == "select" else "select"
            elif self.focus == "player":
                self._browse(step)
        else:
            rows = ("player", "select", "new") if len(self.players) > 1 else ("select", "new")
            row = "select" if self.focus == "delete" else self.focus
            self.focus = rows[(rows.index(row) + step) % len(rows)]

    def _click(self, pos):
        if self.confirming:
            if self.REMOVE.collidepoint(pos):
                return "remove"
            if self.CANCEL.collidepoint(pos):
                return "cancel"
            return
        if self.players:
            if self.DELETE.collidepoint(pos):
                return "delete"
            if self.SELECT.collidepoint(pos):
                return "select"
            if self.PLAYER.collidepoint(pos):
                self.focus = self.default_focus
            if len(self.players) > 1:
                if self.PREV.collidepoint(pos):
                    self._browse(-1)
                elif self.NEXT.collidepoint(pos):
                    self._browse(1)
        field = self.FIELD if self.players else self.FIRST_FIELD
        create = self.CREATE if self.players else self.FIRST_CREATE
        if field.collidepoint(pos):
            self.focus = "new"
        if self.focus == "new" and self.can_submit and create.collidepoint(pos):
            return "new"

    def handle_event(self, event):
        action = None
        if event.type == pygame.TEXTINPUT and not self.confirming:
            self.type_text(event.text)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            action = self._click(event.pos)
        elif event.type == pygame.KEYDOWN:
            key = event.key
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                action = self.focus
            elif key == pygame.K_ESCAPE:
                action = "cancel" if self.confirming else "back"
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                self._move(key)
            elif key == pygame.K_DELETE and self.focus in ("player", "select", "delete"):
                action = "delete"
            elif key == pygame.K_BACKSPACE and self.focus == "new":
                self.name = self.name[:-1]
        if action == "delete":
            self.error = ""
            self.focus = "cancel"
        elif action == "cancel":
            self.error = ""
            self.focus = self.default_focus
        else:
            return action
