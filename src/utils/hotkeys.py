import threading
import ctypes
from typing import Callable, Optional, Tuple, Dict

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
WM_HOTKEY = 0x0312

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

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
        self._ready_event: Optional[threading.Event] = None
        self._thread_id: Optional[int] = None
        self._start_id = 1
        self._pause_id = 2
        self._main_id = 3
        self._callbacks = {self._start_id: None, self._pause_id: None, self._main_id: None}
        self._registered = False
        # 最近一次注册错误信息
        self.last_error: str = ''
        self.last_error_code: int = 0
        self.last_error_hotkey_name: str = ''
        self.last_error_hotkey_value: str = ''
        self._hk_start: Optional[str] = None
        self._hk_pause: Optional[str] = None
        self._hk_main: Optional[str] = None

    def start(self, start_hotkey: str, pause_hotkey: str,
              on_start: Callable[[], None], on_pause: Callable[[], None],
              main_hotkey: Optional[str] = None, on_main: Optional[Callable[[], None]] = None):
        """在专用消息循环线程中注册全局快捷键并开始监听"""
        self.stop()
        self._callbacks[self._start_id] = on_start
        self._callbacks[self._pause_id] = on_pause
        if main_hotkey and on_main:
            self._callbacks[self._main_id] = on_main
        self._hk_start = start_hotkey
        self._hk_pause = pause_hotkey
        self._hk_main = main_hotkey
        self._running = True
        self._ready_event = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        # 等待注册完成（或失败）
        self._ready_event.wait(timeout=2.0)
        return self._registered

    def _loop(self):
        """消息线程：先注册，再进入消息循环"""
        try:
            # 记录线程ID用于停止时投递消息
            try:
                self._thread_id = kernel32.GetCurrentThreadId()
            except Exception:
                self._thread_id = None

            # 注册开始与暂停快捷键
            mod_s, vk_s = parse_hotkey(self._hk_start or '')
            mod_p, vk_p = parse_hotkey(self._hk_pause or '')
            if not (mod_s and vk_s and mod_p and vk_p):
                self._registered = False
                self._record_error('快捷键', f"{self._hk_start} / {self._hk_pause}")
                if self._ready_event:
                    self._ready_event.set()
                return
            if not user32.RegisterHotKey(None, self._start_id, mod_s, vk_s):
                self._record_error('开始发送热键', self._hk_start or '')
                self._registered = False
                if self._ready_event:
                    self._ready_event.set()
                return
            if not user32.RegisterHotKey(None, self._pause_id, mod_p, vk_p):
                self._record_error('暂停/继续热键', self._hk_pause or '')
                user32.UnregisterHotKey(None, self._start_id)
                self._registered = False
                if self._ready_event:
                    self._ready_event.set()
                return

            # 注册主面板快捷键（可选）
            if self._hk_main and self._callbacks.get(self._main_id):
                mod_m, vk_m = parse_hotkey(self._hk_main)
                if mod_m and vk_m:
                    if not user32.RegisterHotKey(None, self._main_id, mod_m, vk_m):
                        self._record_error('主面板热键', self._hk_main)
                        user32.UnregisterHotKey(None, self._start_id)
                        user32.UnregisterHotKey(None, self._pause_id)
                        self._registered = False
                        if self._ready_event:
                            self._ready_event.set()
                        return

            self._registered = True
            if self._ready_event:
                self._ready_event.set()

            # 进入消息循环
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
        finally:
            # 清理注册
            try:
                user32.UnregisterHotKey(None, self._start_id)
                user32.UnregisterHotKey(None, self._pause_id)
                user32.UnregisterHotKey(None, self._main_id)
            except Exception:
                pass

    def is_registered(self) -> bool:
        return self._registered

    def get_last_error(self) -> str:
        return self.last_error

    def get_last_error_detail(self) -> Dict[str, str]:
        return {
            'message': self.last_error,
            'code': str(self.last_error_code),
            'hotkey_name': self.last_error_hotkey_name,
            'hotkey_value': self.last_error_hotkey_value,
        }

    def update_hotkeys(self, start_hotkey: str, pause_hotkey: str) -> bool:
        return self.start(start_hotkey, pause_hotkey, self._callbacks[self._start_id], self._callbacks[self._pause_id])

    def stop(self):
        if self._registered:
            user32.UnregisterHotKey(None, self._start_id)
            user32.UnregisterHotKey(None, self._pause_id)
            user32.UnregisterHotKey(None, self._main_id)
            self._registered = False
        self._running = False
        # 通知消息线程退出
        try:
            if self._thread_id:
                user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)  # WM_QUIT
        except Exception:
            pass
        self._thread = None

    def _record_error(self, hotkey_name: str, hotkey_value: str):
        """记录Windows RegisterHotKey失败的详细信息"""
        try:
            code = kernel32.GetLastError()
        except Exception:
            code = 0
        self.last_error_code = int(code)
        self.last_error_hotkey_name = hotkey_name
        self.last_error_hotkey_value = hotkey_value
        if self.last_error_code == 1409:
            self.last_error = f"快捷键冲突: {hotkey_name} '{hotkey_value}' 已被占用 (错误码 1409)"
        else:
            self.last_error = f"快捷键注册失败: {hotkey_name} '{hotkey_value}' (错误码 {self.last_error_code})"
