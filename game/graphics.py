"""Licht, Texturen und Geometrie-Helfer für simplepbr."""
import math

import simplepbr
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    Filename,
    Fog,
    Geom,
    GeomVertexArrayFormat,
    GeomVertexFormat,
    GeomVertexReader,
    GeomVertexWriter,
    InternalName,
    PNMImage,
    SamplerState,
    Texture,
    Vec3,
)

from .config import AMBIENT, HAZE, SKY_HORIZON, SKY_ZENITH, SUN_COLOR, SUN_STRENGTH, TEXTURES, VIEW_DISTANCE


def linear(color):
    """sRGB-Farbe (wie im Farbwähler) -> linear, so rechnet simplepbr."""
    return (*(c ** 2.2 for c in color[:3]), *color[3:])


def setup_lighting(base):
    # Moderne Shader (Panda3Ds eingebauter Auto-Shader läuft auf macOS nicht):
    # Per-Pixel-Licht, Dunst, Tonemapping und 4x Kantenglättung. Keine Schatten.
    simplepbr.init(enable_shadows=False, enable_fog=True, msaa_samples=4)

    # Dunst in Horizontfarbe: Boden geht nahtlos in den Himmel über.
    base.setBackgroundColor(*linear(SKY_HORIZON))
    fog = Fog("haze")
    fog.setColor(*linear(SKY_HORIZON))
    fog.setExpDensity(HAZE)
    base.render.setFog(fog)
    create_sky(base)

    # Kühles Himmelslicht als Grundhelligkeit plus warme Sonne (nur Schattierung, keine Schatten).
    ambient = AmbientLight("sky")
    ambient.setColor((*linear(AMBIENT), 1))
    base.render.setLight(base.render.attachNewNode(ambient))
    sun = DirectionalLight("sun")
    sun.setColor((*(c * SUN_STRENGTH for c in SUN_COLOR), 1))
    sun_np = base.render.attachNewNode(sun)
    sun_np.setHpr(40, -60, 0)
    base.render.setLight(sun_np)


def create_sky(base):
    """Himmelskuppel mit Verlauf: tiefblau oben, heller Dunst am Horizont."""
    img = PNMImage(1, 256)
    for row in range(256):
        elevation = math.asin(1 - 2 * row / 255)  # Zeile 0 = Zenit, Mitte = Horizont, unten = Nadir
        t = max(0.0, math.sin(elevation)) ** 0.45
        img.setXel(0, row, *linear(tuple(h + (z - h) * t for h, z in zip(SKY_HORIZON, SKY_ZENITH))))
    gradient = Texture("sky")
    gradient.load(img)
    gradient.setWrapV(SamplerState.WM_clamp)

    sky = base.loader.loadModel("models/smiley")  # Kugel mit UVs von Pol zu Pol
    sky.setTexture(gradient, 1)
    sky.setScale(VIEW_DISTANCE * 0.8)
    sky.setTwoSided(True)  # wir stehen innen
    sky.setShaderOff(100)  # kein Licht, kein Nebel: Farbe kommt direkt aus der Textur
    sky.setLightOff(100)
    sky.setFogOff(100)
    sky.setBin("background", 0)
    sky.setDepthWrite(False)
    sky.reparentTo(base.camera)
    sky.setCompass()  # wandert mit, dreht sich aber nicht mit dem Blick
    return sky


def load_texture(loader, name):
    tex = loader.loadTexture(Filename.fromOsSpecific(str(TEXTURES / name)))
    tex.setFormat(Texture.F_srgb)  # Fotos sind sRGB; simplepbr rechnet linear
    tex.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    tex.setAnisotropicDegree(16)
    return tex


def add_tangents(model):
    """Mitgelieferte Modelle haben keine Tangenten -> simplepbr bekommt NaN-Normalen und kein Sonnenlicht.
    Ohne Normal-Maps reicht irgendeine Tangente senkrecht zur Normale."""
    for gnp in model.findAllMatches("**/+GeomNode"):
        node = gnp.node()
        for i in range(node.getNumGeoms()):
            vdata = node.modifyGeom(i).modifyVertexData()
            array = GeomVertexArrayFormat()
            array.addColumn(InternalName.getTangent(), 4, Geom.NT_float32, Geom.C_vector)
            fmt = GeomVertexFormat(vdata.getFormat())
            fmt.addArray(array)
            vdata.setFormat(GeomVertexFormat.registerFormat(fmt))
            normals = GeomVertexReader(vdata, "normal")
            tangents = GeomVertexWriter(vdata, InternalName.getTangent())
            while not normals.isAtEnd():
                n = normals.getData3()
                t = n.cross(Vec3(0, 0, 1) if abs(n.z) < 0.9 else Vec3(1, 0, 0)).normalized()
                tangents.setData4(t.x, t.y, t.z, 1)
    return model


def box_uvs(node, size, meters):
    """UVs in Weltgröße: Textur wiederholt sich alle `meters` Meter, auf jeder Seite unverzerrt."""
    for gnp in node.findAllMatches("**/+GeomNode"):
        geom_node = gnp.node()
        for i in range(geom_node.getNumGeoms()):
            vdata = geom_node.modifyGeom(i).modifyVertexData()
            verts, normals = GeomVertexReader(vdata, "vertex"), GeomVertexReader(vdata, "normal")
            uvs = GeomVertexWriter(vdata, "texcoord")
            while not verts.isAtEnd():
                p, n = verts.getData3(), normals.getData3()
                x, y, z = (p[k] * 2 * size[k] / meters for k in range(3))  # Box-Ecke liegt in 0..1
                uvs.setData2(*((x, y) if abs(n.z) > 0.5 else (y, z) if abs(n.x) > 0.5 else (x, z)))
