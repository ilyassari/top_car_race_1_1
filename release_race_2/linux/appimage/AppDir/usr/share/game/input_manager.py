"""Keyboard input state management."""
import pygame

class InputManager:
    def __init__(self):
        self.pressed_keys = set()
        self.row = 0
        self.col = 0
        self.chars = []
    
    def reset(self):
        self.pressed_keys.clear()
        self.row, self.col, self.chars = 0, 0, []
    
    def is_pressed(self, key):
        return key in self.pressed_keys
    
    def was_just_pressed(self, key):
        # This method can be implemented if needed
        pass
    
    def key_down(self, key):
        self.pressed_keys.add(key)
    
    def key_up(self, key):
        self.pressed_keys.discard(key)
    
    def set_key_state(self, key, pressed):
        if pressed:
            self.pressed_keys.add(key)
        else:
            self.pressed_keys.discard(key)
    
    def reset_vk(self):
        self.row, self.col, self.chars = 0, 0, []