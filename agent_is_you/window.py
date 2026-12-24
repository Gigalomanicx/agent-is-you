"""Windows control limited to the configured SDL window. No global keyboard input."""

import ctypes
import os
import time
from ctypes import wintypes

import pywintypes
import win32api
import win32con as c
import win32gui as gui
import win32process
from PIL import ImageGrab

from .bridge import EXE

KEYS = {
    "left": c.VK_LEFT,
    "right": c.VK_RIGHT,
    "up": c.VK_UP,
    "down": c.VK_DOWN,
    "wait": c.VK_SPACE,
    "undo": ord("Z"),
    "restart": ord("R"),
    "pause": ord("P"),
    "confirm": c.VK_RETURN,
    "back": c.VK_ESCAPE,
}
_query = ctypes.WinDLL("kernel32", use_last_error=True).QueryFullProcessImageNameW
_query.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_query.restype = wintypes.BOOL


def matches(hwnd):
    try:
        if gui.GetClassName(hwnd) != "SDL_app" or not gui.IsWindowVisible(hwnd):
            return False
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        proc = win32api.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        try:
            path = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(path))
            return bool(_query(int(proc), 0, path, ctypes.byref(length))) and EXE.samefile(
                path.value
            )
        finally:
            proc.Close()
    except (OSError, pywintypes.error):
        return False


def find():
    found = []

    def visit(hwnd, _):
        if matches(hwnd):
            found.append(hwnd)

    gui.EnumWindows(visit, None)
    if len(found) > 1:
        raise RuntimeError("Multiple game windows found. Close the extra instances.")
    return found[0] if found else None


def require():
    hwnd = find()
    if not hwnd:
        raise RuntimeError("No game window matches the configured path. Use baba_launch first.")
    return hwnd


def launch():
    hwnd = find()
    if not hwnd:
        if not EXE.is_file():
            raise RuntimeError(f"Game executable missing at {EXE}")
        os.startfile("steam://rungameid/736260")
        deadline = time.monotonic() + 30
        while not hwnd and time.monotonic() < deadline:
            time.sleep(0.4)
            hwnd = find()
        if not hwnd:
            raise RuntimeError(
                "Timed out waiting for the game window. Check Steam login and the game path."
            )
        time.sleep(1)
    return hwnd


def foreground(hwnd):
    return gui.GetForegroundWindow() == hwnd and not gui.IsIconic(hwnd)


def restore_after_launch(hwnd, previous):
    """Steam can activate a newly created SDL window. Don't undo the user's own switch."""
    if not previous or hwnd == previous or not foreground(hwnd):
        return
    if not gui.IsWindow(previous) or not gui.IsWindowVisible(previous) or gui.IsIconic(previous):
        return
    try:
        gui.SetForegroundWindow(previous)
    except pywintypes.error:
        pass
    time.sleep(0.06)
    if foreground(hwnd) and matches(hwnd):
        # On Windows the foreground lock may reject SetForegroundWindow.
        gui.ShowWindow(hwnd, c.SW_MINIMIZE)
        time.sleep(0.35)
        gui.ShowWindow(hwnd, c.SW_SHOWNOACTIVATE)
        time.sleep(0.2)


def tap(hwnd, action, hold=0.08):
    if not matches(hwnd) or not foreground(hwnd):
        raise RuntimeError(
            "This action requires the game in the foreground. No key was sent and focus was left unchanged."
        )
    _post_key(hwnd, action, hold)


def dismiss_splash(hwnd, state):
    """One targeted key on the native startup logo screen only. No activation."""
    if (
        not matches(hwnd)
        or state.get("scene") != "splash"
        or state.get("menu_page") != "intro"
        or state.get("menu_active")
        or state.get("world")
        or state.get("level")
        or state.get("selected")
    ):
        raise RuntimeError("Could not confirm the startup logo. No key was sent.")
    _post_key(hwnd, "confirm", 0.065)


def _post_key(hwnd, action, hold):
    key = KEYS[action]
    flags = 1 | (win32api.MapVirtualKey(key, 0) << 16) | (int(37 <= key <= 40) << 24)
    gui.PostMessage(hwnd, c.WM_KEYDOWN, key, flags)
    try:
        time.sleep(hold)
    finally:
        if matches(hwnd):
            gui.PostMessage(hwnd, c.WM_KEYUP, key, flags - 0x40000000)


def capture(hwnd):
    if not matches(hwnd) or gui.IsIconic(hwnd):
        raise RuntimeError("The game window is not visible. Restore it before capturing.")
    image = ImageGrab.grab(window=hwnd)
    image.thumbnail((1440, 900))
    return image
