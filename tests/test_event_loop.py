"""Alles, was Home Assistant bei einem Ereignis, Signal oder Zeitpunkt aufruft, muss in der Ereignisschleife laufen:
eine async-Funktion oder eine mit @callback. Eine gewöhnliche Funktion führt Home Assistant in einem Thread aus –
ruft sie dort hass.async_create_task, async_write_ha_state & Co. auf, meldet Home Assistant einen Fehler
(„calls hass.async_create_task from a thread“, so geschehen in notes_group.py)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "custom_components" / "smartlists"
# Aufruf → an welcher Stelle steht der Empfänger
LISTENERS = {"async_dispatcher_connect": 2, "async_listen": 1, "async_listen_once": 1, "async_track_time_interval": 1,
             "async_track_state_change_event": 2, "async_call_later": 2, "async_track_point_in_time": 1}


def _name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "partial" and node.args:
        return _name(node.args[0])
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def test_listeners_run_in_the_event_loop():
    bad = []
    for path in sorted(SRC.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        defs: dict[str, list[ast.AST]] = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                defs.setdefault(node.name, []).append(node)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = _name(node.func)
            if fn not in LISTENERS or len(node.args) <= LISTENERS[fn]:
                continue
            target = _name(node.args[LISTENERS[fn]])
            for found in defs.get(target or "", []):
                ok = isinstance(found, ast.AsyncFunctionDef) or any(_name(d) == "callback" for d in found.decorator_list)
                if not ok:
                    bad.append(f"{path.name}:{found.lineno} {target} ({fn})")
    assert not bad, "ohne @callback, läuft in einem Thread: " + ", ".join(bad)
