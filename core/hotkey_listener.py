import threading
from pynput import keyboard


class HotkeyListener:
    def __init__(self):
        self._f1_callback = None
        self._f2_callback = None
        self._enabled = False
        self._listener = None
        self._thread = None

    def set_on_f1(self, callback):
        self._f1_callback = callback

    def set_on_f2(self, callback):
        self._f2_callback = callback

    def start(self):
        if self._listener is None:
            self._listener = keyboard.Listener(
                on_press=self._on_key_press,
                on_release=self._on_key_release
            )
            self._listener.start()

    def stop(self):
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def _on_key_press(self, key):
        try:
            if key == keyboard.Key.f1 and self._f1_callback:
                self._f1_callback()
            elif key == keyboard.Key.f2 and self._f2_callback:
                self._f2_callback()
        except Exception:
            pass

    def _on_key_release(self, key):
        pass