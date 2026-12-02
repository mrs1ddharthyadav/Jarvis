"""Universal app control through Windows UI Automation.

Reads the buttons, menus, tabs and links of whatever window is in front, so
"click Save" or "what can I click" works in any app, with no skill pack needed.
"""
import difflib
import threading
import time

from . import apps

CLICKABLE = {
    "ButtonControl", "MenuItemControl", "HyperlinkControl", "TabItemControl", "ListItemControl",
    "CheckBoxControl", "RadioButtonControl", "SplitButtonControl", "TreeItemControl",
    "ComboBoxControl", "MenuBarControl", "DataItemControl",
}

_main_thread = threading.main_thread()


class _UIAThread:
    """UI Automation needs COM set up in each thread that uses it."""

    def __enter__(self):
        import uiautomation as auto

        self._init = None
        if threading.current_thread() is not _main_thread:
            self._init = auto.UIAutomationInitializerInThread(debug=False)
            self._init.__enter__()
        return auto

    def __exit__(self, *exc):
        if self._init:
            self._init.__exit__(*exc)


def _walk(auto, hwnd: int, budget_s: float = 2.5, limit: int = 600):
    root = auto.ControlFromHandle(hwnd)
    if root is None:
        return []
    found, start = [], time.time()
    for control, _depth in auto.WalkControl(root, includeTop=False, maxDepth=25):
        if time.time() - start > budget_s or len(found) >= limit:
            break
        try:
            if control.ControlTypeName in CLICKABLE and control.Name and not control.IsOffscreen:
                found.append(control)
        except Exception:  # noqa: BLE001 - elements can vanish mid-walk
            continue
    return found


def _targets(any_window: bool) -> list[int]:
    fg = apps.foreground()
    if not fg:
        return []
    hwnds = [fg.hwnd]
    if any_window:
        hwnds += [w.hwnd for w in apps.windows_of([fg.process]) if w.hwnd != fg.hwnd]
    return hwnds


def list_clickable(max_items: int = 40) -> list[str]:
    with _UIAThread() as auto:
        names: list[str] = []
        for hwnd in _targets(False):
            for c in _walk(auto, hwnd):
                name = " ".join(c.Name.split())[:60]
                if name and name not in names:
                    names.append(name)
                if len(names) >= max_items:
                    return names
        return names


def _activate(auto, control) -> None:
    for getter in ("GetInvokePattern", "GetSelectionItemPattern", "GetTogglePattern", "GetExpandCollapsePattern"):
        try:
            pattern = getattr(control, getter)()
        except Exception:  # noqa: BLE001
            pattern = None
        if pattern is None:
            continue
        if getter == "GetInvokePattern":
            pattern.Invoke()
        elif getter == "GetSelectionItemPattern":
            pattern.Select()
        elif getter == "GetTogglePattern":
            pattern.Toggle()
        else:
            pattern.Expand()
        return
    control.Click(simulateMove=False)


def click(name: str, partial: bool = True, exact: bool = False, any_window: bool = False) -> str | None:
    """Click the element whose name best matches. Returns its name, or None if not found."""
    query = " ".join(name.lower().split())
    with _UIAThread() as auto:
        for hwnd in _targets(any_window):
            controls = _walk(auto, hwnd)
            names = [" ".join(c.Name.lower().split()) for c in controls]
            best = None
            for i, n in enumerate(names):  # exact first
                if n == query:
                    best = controls[i]
                    break
            if best is None and not exact:
                starts = [c for c, n in zip(controls, names) if n.startswith(query)]
                contains = [c for c, n in zip(controls, names) if partial and query in n]
                if starts or contains:
                    best = min(starts or contains, key=lambda c: len(c.Name))
                else:
                    close = difflib.get_close_matches(query, names, n=1, cutoff=0.75)
                    if close:
                        best = controls[names.index(close[0])]
            if best is not None:
                label = best.Name
                _activate(auto, best)
                return label
    return None
