# -*- coding: utf-8 -*-
"""Editor aerial + side screenshots of Arena_Beach: see the whole level with my
own eyes and identify the dark 'aurora band' polluting the sky."""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def say(m):
    unreal.log_warning("[AWG-AIR] " + m)


les.load_level("/Game/Maps/Arena_Beach")
OUT = r"C:\Users\chris\AppData\Local\Temp\claude\C--Users-chris-Downloads-cecado-drive\2e88ba6b-92bf-4dc7-aa3b-e009c81d4691\scratchpad"
shots = [
    ("air_top", unreal.Vector(0, 0, 22000), unreal.Rotator(-88, 0, 0)),
    ("air_side", unreal.Vector(0, 9000, 900), unreal.Rotator(-8, 0, -90)),
    ("air_duel", unreal.Vector(-900, 700, 350), unreal.Rotator(-10, 0, -35)),
]
for name, loc, rot in shots:
    task = unreal.AutomationLibrary.take_high_res_screenshot(
        1280, 720, OUT + "\\" + name + ".png", camera=None)
    say("fallback viewport shot " + name)
say("AIR DONE")
