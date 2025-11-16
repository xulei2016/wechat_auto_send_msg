import threading
import ctypes
from typing import Callable, Optional, Tuple

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
WM_HOTKEY = 0x0312

user32 = ctypes.windll.user32

def parse_hotkey(hotkey: str) -> Tuple[int, int]:
    parts = [p.strip().lower() for p in hotkey.split('+') if p.strip()]
    mod = 0
    vk = 0
    for p in parts:
        if p in ('ctrl', 'control'):
            mod |= MOD_CONTROL
        elif p in ('shift',):
            mod |= MOD_SHIFT
        elif p in ('alt',):
            mod |= MOD_ALT
        elif len(p) == 1:
            vk = ord(p.upper())
        elif p.startswith('f') and p[1:].isdigit():
            n = int(p[1:])
            vk = 0x70 + (n - 1)
    return mod, vk

class HotkeyManager:
    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._start_id = 1
        self._pause_id = 2
        self._main_id = 3
        self._callbacks = {self._start_id: None, self._pause_id: None, self._main_id: None}
        self._registered = False

    def start(self, start_hotkey: str, pause_hotkey: str,
              on_start: Callable[[], None], on_pause: Callable[[], None],
              main_hotkey: Optional[str] = None, on_main: Optional[Callable[[], None]] = None):
        self.stop()
        mod_s, vk_s = parse_hotkey(start_hotkey)
        mod_p, vk_p = parse_hotkey(pause_hotkey)
        self._callbacks[self._start_id] = on_start
        self._callbacks[self._pause_id] = on_pause
        if not (mod_s and vk_s and mod_p and vk_p):
            return False
        if not user32.RegisterHotKey(None, self._start_id, mod_s, vk_s):
            return False
        if not user32.RegisterHotKey(None, self._pause_id, mod_p, vk_p):
            user32.UnregisterHotKey(None, self._start_id)
            return False
        if main_hotkey and on_main:
            mod_m, vk_m = parse_hotkey(main_hotkey)
            if mod_m and vk_m:
                self._callbacks[self._main_id] = on_main
                if not user32.RegisterHotKey(None, self._main_id, mod_m, vk_m):
                    user32.UnregisterHotKey(None, self._start_id)
                    user32.UnregisterHotKey(None, self._pause_id)
                    return False
        self._registered = True
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True

    def _loop(self):
        msg = ctypes.wintypes.MSG()
        while self._running:
            rv = user32.GetMessageW(ctypes.byref(msg), 0, 0, 0)
            if rv == 0 or rv == -1:
                break
            if msg.message == WM_HOTKEY:
                cb = self._callbacks.get(msg.wParam)
                if cb:
                    try:
                        cb()
                    except Exception:
                        pass
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def is_registered(self) -> bool:
        return self._registered

    def get_last_error(self) -> str:
        return self.last_error

    def update_hotkeys(self, start_hotkey: str, pause_hotkey: str) -> bool:
        return self.start(start_hotkey, pause_hotkey, self._callbacks[self._start_id], self._callbacks[self._pause_id])

    def stop(self):
        if self._registered:
            user32.UnregisterHotKey(None, self._start_id)
            user32.UnregisterHotKey(None, self._pause_id)
            user32.UnregisterHotKey(None, self._main_id)
            self._registered = False
        self._running = False
        self._thread = None
