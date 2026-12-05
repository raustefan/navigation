"""On-screen interface: help text, crosshair, bird's-eye view circle and pause menu."""
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import PNMImage, TextNode, Texture, TransparencyAttrib

VIEW_MASK_RADIUS = 0.9  # view circle in screen units (1 = half the shorter screen side)


def create_hud(base, crosshair=True):
    """Returns (hud, help_text). The study flow sets the help text for each phase."""
    hud = base.aspect2d.attachNewNode("hud")
    help_text = OnscreenText(
        text="",
        mayChange=True,
        parent=base.a2dTopLeft,
        pos=(0.05, -0.1),
        scale=0.045,
        align=TextNode.ALeft,
        fg=(1, 1, 1, 1),
        shadow=(0, 0, 0, 0.8),
    )
    # Crosshair: dark outline + light centre, visible on any background.
    crosses = (((0, 0, 0, 0.5), 0.006, 0.034), ((1, 1, 1, 0.9), 0.003, 0.03)) if crosshair else ()
    for color, thick, length in crosses:
        DirectFrame(parent=hud, frameColor=color, frameSize=(-length, length, -thick, thick))
        DirectFrame(parent=hud, frameColor=color, frameSize=(-thick, thick, -length, length))
    return hud, help_text


def create_view_mask(base):
    """Black outside a circle around the screen centre, soft edge. You only see the area around the figure."""
    size = 256
    img = PNMImage(size, size, 4)
    for py in range(size):
        for px in range(size):
            d = ((px + 0.5) / size * 2 - 1) ** 2 + ((py + 0.5) / size * 2 - 1) ** 2
            t = (d ** 0.5 - VIEW_MASK_RADIUS * 0.85) / (VIEW_MASK_RADIUS * 0.15)  # 0 inside .. 1 at the circle edge
            img.setXelA(px, py, 0, 0, 0, min(1.0, max(0.0, t)))
    tex = Texture("view-mask")
    tex.load(img)
    mask = base.aspect2d.attachNewNode("view-mask")
    OnscreenImage(image=tex, parent=mask).setTransparency(TransparencyAttrib.M_alpha)  # covers -1..1
    for frame in ((-9, -1, -9, 9), (1, 9, -9, 9), (-1, 1, 1, 9), (-1, 1, -9, -1)):  # rest of the screen
        DirectFrame(parent=mask, frameColor=(0, 0, 0, 1), frameSize=frame)
    mask.setBin("background", 0)  # below the help text and the pause menu
    return mask


def create_pause_menu(buttons):
    """buttons: [(label, function), ...]"""
    menu = DirectFrame(frameColor=(0, 0, 0, 0.55), frameSize=(-3, 3, -2, 2))
    OnscreenText(text="Paused", parent=menu, pos=(0, 0.35), scale=0.12, fg=(1, 1, 1, 1), shadow=(0, 0, 0, 0.8))
    for i, (label, command) in enumerate(buttons):
        DirectButton(
            parent=menu, text=label, command=command, pos=(0, 0, 0.1 - i * 0.17),
            text_scale=0.065, text_fg=(1, 1, 1, 1), text_pos=(0, -0.022),
            relief=DGG.FLAT, frameSize=(-0.45, 0.45, -0.065, 0.065),
            # States: normal, pressed, mouse over, disabled
            frameColor=((0.2, 0.2, 0.22, 0.9), (0.1, 0.1, 0.12, 0.9), (0.35, 0.4, 0.5, 0.95), (0.2, 0.2, 0.2, 0.5)),
        )
    return menu
