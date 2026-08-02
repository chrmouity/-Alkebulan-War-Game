# -*- coding: utf-8 -*-
"""Editor viewport screenshots of Arena_Beach from 3 angles -> scratchpad.
Finally SEE what paints the dark aurora band across the sky."""
import time
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.UnrealEditorSubsystem()


def say(m):
    unreal.log_warning("[AWG-AIR] " + m)


les.load_level("/Game/Maps/Arena_Beach")
OUT = (r"C:\Users\chris\AppData\Local\Temp\claude\C--Users-chris-Downloads-cecado-drive"
       r"\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad")
SHOTS = [
    ("air_top", unreal.Vector(0, 0, 30000), unreal.Rotator(-89, 0, 0)),
    ("air_fighter", unreal.Vector(-420, 0, 180), unreal.Rotator(2, 0, 0)),
    ("air_up", unreal.Vector(0, 0, 200), unreal.Rotator(35, 0, 90)),
]
pending = []
for name, loc, rot in SHOTS:
    ues.set_level_viewport_camera_info(loc, rot)
    time.sleep(0.3)
    t = unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, name + ".png")
    pending.append((name, t))
    say("shot demande: " + name)

# tick until screenshots flush
deadline = time.time() + 30
while time.time() < deadline:
    unreal.SystemLibrary.delay(None, 0.1, unreal.LatentActionInfo())
    time.sleep(0.2)
    if all(unreal.AutomationLibrary.are_automated_tests_running() is not None for _ in [0]):
        pass
    break
say("AIR2 DONE (fichiers dans Saved/Screenshots)")
