#!/usr/bin/env python3
"""Stage the actual host's platform event loop for a fullscreen Xbox title."""
from pathlib import Path
import argparse

OLD = """#if defined(NEBULA_HOST_SDL)
        galaxy::sdl::pump_events(4);"""
NEW = """#if defined(NEBULA_XBOX360)
        // Il titolo usa la superficie console, non una finestra Win32 o SDL.
        // Il thread host continua ad osservare gHostExit e a chiamare
        // galaxy::render::pump_messages/quit_requested qui sotto. Non
        // inventare focus, minimizzazione o uno stato sospeso di sistema.
        // Attesa cooperativa limitata, pari al periodo del pump SDL stock.
        std::this_thread::sleep_for(std::chrono::milliseconds(4));
#elif defined(NEBULA_HOST_SDL)
        galaxy::sdl::pump_events(4);"""

def stage(text: str) -> str:
    if text.count(NEW) == 1 and text.count(OLD) == 0:
        return text
    if text.count(OLD) != 1 or text.count(NEW):
        raise ValueError("Host platform event loop anchor changed")
    return text.replace(OLD, NEW, 1)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree", required=True, type=Path)
    a = p.parse_args()
    file = a.tree / "native/host/host_main.cpp"
    text = file.read_text(encoding="utf-8")
    out = stage(text)
    if stage(out) != out:
        raise ValueError("Non-idempotent native platform event loop")
    file.write_text(out, encoding="utf-8")
    print("GALAXY_XSDK_HOST_LOOP_STAGE PASS")
