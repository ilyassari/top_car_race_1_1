"""Arcade-style virtual keyboard: arrow keys/mouse select a 6-character name.

Layout includes all 29 Turkish uppercase letters plus Q, W, X (32 letters),
digits 0-9, and basic symbols, along with SPACE, DELETE, and OK keys.
Rows are centered and wrap around for navigation.
"""
import pygame

# Keys
KEY_DELETE = "DELETE"
KEY_OK = "OK"
KEY_SPACE = "SPACE"  # adds a single space character to the name

# 4 balanced rows: 32 uppercase letters + 10 digits + 8 basic symbols + 3 special keys
_ROWS = (
    ("A", "B", "C", "Ç", "D", "E", "F", "G", "Ğ", "H", "I", "İ", "J", "K"),
    ("L", "M", "N", "O", "Ö", "P", "Q", "R", "S", "Ş", "T", "U", "Ü", "V"),
    ("W", "X", "Y", "Z", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"),
    ("-", "_", ".", "!", "?", "+", "*", "@", KEY_SPACE, KEY_DELETE, KEY_OK),
)

CELL_W = 48
CELL_H = 40
GAP = 6
ROWS = len(_ROWS)
MAX_COLS = max(len(row) for row in _ROWS)
GRID_W = MAX_COLS * CELL_W + (MAX_COLS - 1) * GAP
GRID_H = ROWS * CELL_H + (ROWS - 1) * GAP


def key_label(key):
    """Label to display in the cell."""
    return key


class VirtualKeyboard:
    """Selected cell position and typed name (max 6 characters)."""
    
    def __init__(self):
        self.row = 0
        self.col = 0
        self.chars = []
    
    def reset(self):
        self.row = 0
        self.col = 0
        self.chars = []
    
    @property
    def name(self):
        return "".join(self.chars)
    
    @property
    def is_complete(self):
        return len(self.chars) >= 6
    
    @property
    def current_key(self):
        return _ROWS[self.row][self.col]
    
    def move(self, dx, dy):
        """Navigate within row (wraps), change row (clamp col)."""
        if dx:
            row_len = len(_ROWS[self.row])
            self.col = (self.col + dx) % row_len
        if dy:
            self.row = (self.row + dy) % ROWS
            self.col = min(self.col, len(_ROWS[self.row]) - 1)
    
    def select(self):
        """Apply the selected key. Returns True if OK confirmed."""
        key = self.current_key
        if key == KEY_OK:
            return self.is_complete
        if key == KEY_DELETE:
            self.backspace()
        elif len(self.chars) < 6:
            self.chars.append(" " if key == KEY_SPACE else key)
        return False
    
    def backspace(self):
        if self.chars:
            self.chars.pop()
    
    # -- Geometry (drawing and mouse clicks use the same rects) -- #
    # "layout" = (screen_width, top_y): each row is centered on screen.
    
    @staticmethod
    def grid_layout(screen_w, top):
        return (screen_w, top)
    
    # Backward compatibility
    grid_origin = grid_layout
    
    def key_rect(self, row, col, layout):
        screen_w, top = layout
        row_len = len(_ROWS[row])
        row_w = row_len * CELL_W + (row_len - 1) * GAP
        x = (screen_w - row_w) // 2 + col * (CELL_W + GAP)
        y = top + row * (CELL_H + GAP)
        return pygame.Rect(x, y, CELL_W, CELL_H)
    
    def key_rects(self, layout):
        """Yield (row, col, key, Rect) tuples."""
        for row in range(ROWS):
            for col in range(len(_ROWS[row])):
                yield row, col, _ROWS[row][col], self.key_rect(row, col, layout)
    
    def key_at(self, pos, layout):
        """Return (row, col, key) for the cell at pos, or None."""
        for row, col, key, rect in self.key_rects(layout):
            if rect.collidepoint(pos):
                return row, col, key
        return None
    
    def click(self, pos, layout):
        """Apply the clicked key; return True if OK confirmed."""
        hit = self.key_at(pos, layout)
        if hit is None:
            return False
        self.row, self.col, _key = hit
        return self.select()


def default_name():
    return "PLAYER"