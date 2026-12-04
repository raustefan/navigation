"""Bildschirm-Oberfläche: Hilfetext, Fadenkreuz und Pausemenü."""
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode


def create_hud(base):
    hud = base.aspect2d.attachNewNode("hud")
    OnscreenText(
        text="WASD: bewegen | Shift: rennen | Leertaste: springen\n"
             "Maus: umsehen | R: zum Startpunkt | ESC: Pause",
        parent=base.a2dTopLeft,
        pos=(0.05, -0.1),
        scale=0.045,
        align=TextNode.ALeft,
        fg=(1, 1, 1, 1),
        shadow=(0, 0, 0, 0.8),
    )
    # Fadenkreuz: dunkler Rand + helle Mitte, auf jedem Hintergrund sichtbar.
    for color, thick, length in (((0, 0, 0, 0.5), 0.006, 0.034), ((1, 1, 1, 0.9), 0.003, 0.03)):
        DirectFrame(parent=hud, frameColor=color, frameSize=(-length, length, -thick, thick))
        DirectFrame(parent=hud, frameColor=color, frameSize=(-thick, thick, -length, length))
    return hud


def create_pause_menu(buttons):
    """buttons: [(Beschriftung, Funktion), ...]"""
    menu = DirectFrame(frameColor=(0, 0, 0, 0.55), frameSize=(-3, 3, -2, 2))
    OnscreenText(text="Pause", parent=menu, pos=(0, 0.35), scale=0.12, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 0.8))
    for i, (label, command) in enumerate(buttons):
        DirectButton(
            parent=menu, text=label, command=command, pos=(0, 0, 0.1 - i * 0.17),
            text_scale=0.065, text_fg=(1, 1, 1, 1), text_pos=(0, -0.022),
            relief=DGG.FLAT, frameSize=(-0.45, 0.45, -0.065, 0.065),
            # Zustände: normal, gedrückt, Maus darüber, deaktiviert
            frameColor=((0.2, 0.2, 0.22, 0.9), (0.1, 0.1, 0.12, 0.9), (0.35, 0.4, 0.5, 0.95), (0.2, 0.2, 0.2, 0.5)),
        )
    return menu
