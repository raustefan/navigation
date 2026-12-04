"""Die Landschaft: Boden, Landmarken und ihre Kollisionsboxen."""
import math

from panda3d.core import TextureStage, Vec3

from .graphics import add_tangents, box_uvs, linear, load_texture

BOX, SPHERE = "models/box", "models/smiley"


class World:
    def __init__(self, base):
        self.render = base.render
        # CC0-Texturen von Poly Haven, siehe assets/textures/LICENSE.md. Wert = Kachelgröße in Metern.
        self.textures = {
            "grass": (load_texture(base.loader, "leafy_grass_diff_2k.jpg"), 2.0),
            "bark": (load_texture(base.loader, "bark_brown_02_diff_2k.jpg"), 1.0),
            "plaster": (load_texture(base.loader, "grey_plaster_diff_2k.jpg"), 1.0),
        }
        # models/misc/sphere hat keine Normalen (keine Beleuchtung) -> smiley-Kugel ohne Gesicht.
        self.models = {m: add_tangents(base.loader.loadModel(m)) for m in (BOX, SPHERE)}
        self.colliders = []  # (min, max) je Objekt, inkl. Boden
        self.build()

    def build(self):
        blue, red = (0.3, 0.42, 1.0, 1), (1.0, 0.45, 0.4, 1)
        yellow, leaves = (1.0, 0.85, 0.35, 1), (0.45, 0.9, 0.35, 1)
        lawn, bark = (0.7, 1.0, 0.45, 1), (1.0, 0.85, 0.7, 1)  # Grasfoto ist herbstlich -> grüner tönen

        # Boden: 2 x 2 km (Rand liegt im Dunst), Oberkante bei z = 0.
        self.make(BOX, (0, 0, -0.25), (1000, 1000, 0.25), lawn, "grass")

        # Blauer Turm: geradeaus vom Startpunkt
        self.make(BOX, (0, 20, 3), (1.2, 1.2, 3), blue, "plaster")
        self.make(SPHERE, (0, 20, 6.7), (0.7, 0.7, 0.7), blue, "plaster")

        # Rote Statue: rechts
        self.make(BOX, (18, 8, 0.7), (1.1, 1.1, 0.7), red, "plaster")
        self.make(SPHERE, (18, 8, 2.4), (1, 1, 1), red, "plaster")

        # Grüner Baum: links
        self.make(BOX, (-18, 8, 1.5), (0.35, 0.35, 1.5), bark, "bark")
        self.make(SPHERE, (-18, 8, 4.2), (1.8, 1.8, 1.8), leaves, "grass")

        # Gelbes Tor: hinter dem Startpunkt
        self.make(BOX, (-2, -20, 2), (0.35, 0.35, 2), yellow, "plaster")
        self.make(BOX, (2, -20, 2), (0.35, 0.35, 2), yellow, "plaster")
        self.make(BOX, (0, -20, 4.3), (2.35, 0.35, 0.3), yellow, "plaster")

    def make(self, model, position, size, color, material):
        """size = Halbachsen. models/box liegt in 0..1, models/smiley ist um 0 zentriert (r=1)."""
        texture, meters = self.textures[material]
        node = self.models[model].copyTo(self.render)
        if model == BOX:
            box_uvs(node, size, meters)
            node.setScale(*(2 * s for s in size))
            node.setPos(*(p - s for p, s in zip(position, size)))
        else:
            node.setScale(*size)
            node.setPos(*position)
            # Kugel-UVs: u einmal rundherum, v von Pol zu Pol.
            node.setTexScale(TextureStage.getDefault(), 2 * math.pi * size[0] / meters, math.pi * size[2] / meters)
        node.setColor(*linear(color))
        node.setTexture(texture, 1)  # ersetzt die eingebaute Textur (Rauschen / Smiley)

        # Kollisionsbox (achsenparallel, wie Minecraft-Blöcke).
        # ponytail: Kugeln als Box mit 75 % des Radius -> Ecken leicht durchlässig, Seiten leicht zu weich;
        # echte Kugel-Kollision nötig, falls man auf Kugeln klettern können soll.
        half = Vec3(*size) * (0.75 if model == SPHERE else 1.0)
        self.colliders.append((Vec3(*position) - half, Vec3(*position) + half))
        return node
