"""Lighting, textures and geometry helpers for simplepbr."""
import math

import simplepbr
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    Filename,
    Fog,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexArrayFormat,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexReader,
    GeomVertexWriter,
    InternalName,
    NodePath,
    PNMImage,
    SamplerState,
    Texture,
    Vec3,
)

from .config import (AMBIENT, HAZE, HEAD_LIGHT, LIGHT_COLOR, SKY_HORIZON, SKY_ZENITH, TEXTURES, TOP_LIGHT,
                     VIEW_DISTANCE)


def linear(color):
    """sRGB colour (as in a colour picker) -> linear, which is what simplepbr computes with."""
    return (*(c ** 2.2 for c in color[:3]), *color[3:])


def setup_lighting(base):
    # Modern shaders (Panda3D's built-in auto shader doesn't run on macOS):
    # per-pixel lighting, haze, tone mapping and 4x anti-aliasing. No shadows.
    base.pipeline = simplepbr.init(enable_shadows=False, enable_fog=True, msaa_samples=4)

    # Haze in the horizon colour: the ground blends seamlessly into the sky.
    base.setBackgroundColor(*linear(SKY_HORIZON))
    fog = Fog("haze")
    fog.setColor(*linear(SKY_HORIZON))
    fog.setExpDensity(HAZE)
    base.render.setFog(fog)
    base.fog = fog  # the bird's-eye view switches it off and on again
    create_sky(base)

    # No sun: its direction would be a cue for north/south/east/west. Every light here is the same in all
    # compass directions: a cool skylight, a light from straight above, and a light that moves with the camera
    # (slightly from above), so walls you look at are brighter than walls running alongside you.
    ambient = AmbientLight("sky")
    ambient.setColor((*linear(AMBIENT), 1))
    base.render.setLight(base.render.attachNewNode(ambient))
    top = DirectionalLight("top light")
    top.setColor((*(c * TOP_LIGHT for c in LIGHT_COLOR), 1))
    top_np = base.render.attachNewNode(top)
    top_np.setHpr(0, -90, 0)
    base.render.setLight(top_np)
    head = DirectionalLight("head light")
    head.setColor((*(c * HEAD_LIGHT for c in LIGHT_COLOR), 1))
    head_np = base.camera.attachNewNode(head)
    head_np.setHpr(0, -30, 0)
    base.render.setLight(head_np)


def create_sky(base):
    """Sky dome with a gradient: deep blue overhead, light haze at the horizon."""
    img = PNMImage(1, 256)
    for row in range(256):
        elevation = math.asin(1 - 2 * row / 255)  # row 0 = zenith, middle = horizon, bottom = nadir
        t = max(0.0, math.sin(elevation)) ** 0.45
        img.setXel(0, row, *linear(tuple(h + (z - h) * t for h, z in zip(SKY_HORIZON, SKY_ZENITH))))
    gradient = Texture("sky")
    gradient.load(img)
    gradient.setWrapV(SamplerState.WM_clamp)

    sky = base.loader.loadModel("models/smiley")  # sphere with UVs from pole to pole
    sky.setTexture(gradient, 1)
    sky.setScale(VIEW_DISTANCE * 0.8)
    sky.setTwoSided(True)  # we stand inside
    sky.setShaderOff(100)  # no light, no fog: the colour comes straight from the texture
    sky.setLightOff(100)
    sky.setFogOff(100)
    sky.setBin("background", 0)
    sky.setDepthWrite(False)
    sky.reparentTo(base.camera)
    sky.setCompass()  # moves with the camera but doesn't turn with the view
    return sky


def load_texture(loader, name):
    tex = loader.loadTexture(Filename.fromOsSpecific(str(TEXTURES / name)))
    tex.setFormat(Texture.F_srgb)  # photos are sRGB; simplepbr computes in linear space
    tex.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    tex.setAnisotropicDegree(16)
    return tex


def add_tangents(model):
    """The bundled models have no tangents -> simplepbr gets NaN normals and no sunlight.
    Without normal maps any tangent perpendicular to the normal will do."""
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
    """UVs at world scale: the texture repeats every `meters` metres, undistorted on every side."""
    for gnp in node.findAllMatches("**/+GeomNode"):
        geom_node = gnp.node()
        for i in range(geom_node.getNumGeoms()):
            vdata = geom_node.modifyGeom(i).modifyVertexData()
            verts, normals = GeomVertexReader(vdata, "vertex"), GeomVertexReader(vdata, "normal")
            uvs = GeomVertexWriter(vdata, "texcoord")
            while not verts.isAtEnd():
                p, n = verts.getData3(), normals.getData3()
                x, y, z = (p[k] * 2 * size[k] / meters for k in range(3))  # box corner lies in 0..1
                uvs.setData2(*((x, y) if abs(n.z) > 0.5 else (y, z) if abs(n.x) > 0.5 else (x, z)))


def unlit(node):
    """Shows its colour as it is, without light and shade: for things that glow (lamp glass, its light on the ground)."""
    node.setShaderOff(100)
    node.setLightOff(100)
    node.setFogOff(100)
    return node


def cylinder(radius, height, meters, segments=32, start_angle=0.0, top_radius=None):
    """Cylinder with a lid, bottom at z = 0. UVs in metres (the texture repeats every `meters` metres).
    segments=3 gives a triangular prism; start_angle=90 makes its tip point to +y (north).
    top_radius: narrower at the top (frustum, 0 = cone), e.g. for the obelisk and the lamp roof."""
    top = radius if top_radius is None else top_radius
    slope = (radius - top) / height  # the normal tilts upwards on slanted sides
    array = GeomVertexArrayFormat()
    array.addColumn(InternalName.getVertex(), 3, Geom.NT_float32, Geom.C_point)
    array.addColumn(InternalName.getNormal(), 3, Geom.NT_float32, Geom.C_normal)
    array.addColumn(InternalName.getTexcoord(), 2, Geom.NT_float32, Geom.C_texcoord)
    array.addColumn(InternalName.getTangent(), 4, Geom.NT_float32, Geom.C_vector)
    vdata = GeomVertexData("cylinder", GeomVertexFormat.registerFormat(array), Geom.UH_static)
    vertex, normal = GeomVertexWriter(vdata, "vertex"), GeomVertexWriter(vdata, "normal")
    uv, tangent = GeomVertexWriter(vdata, "texcoord"), GeomVertexWriter(vdata, InternalName.getTangent())
    tris = GeomTriangles(Geom.UH_static)

    angles = [math.radians(start_angle) + 2 * math.pi * i / segments for i in range(segments + 1)]
    for a in angles:  # side: one point at the bottom and one at the top per angle
        c, s = math.cos(a), math.sin(a)
        n = Vec3(c, s, slope).normalized()
        for z, r in ((0.0, radius), (height, top)):
            vertex.addData3(r * c, r * s, z)
            normal.addData3(n)
            uv.addData2((a - angles[0]) * radius / meters, z / meters)
            tangent.addData4(-s, c, 0, 1)
    for i in range(segments):
        b = 2 * i
        tris.addVertices(b, b + 2, b + 1)
        tris.addVertices(b + 1, b + 2, b + 3)

    center = vdata.getNumRows()  # lid: centre plus rim
    for x, y in [(0.0, 0.0)] + [(top * math.cos(a), top * math.sin(a)) for a in angles]:
        vertex.addData3(x, y, height)
        normal.addData3(0, 0, 1)
        uv.addData2(x / meters, y / meters)
        tangent.addData4(1, 0, 0, 1)
    for i in range(segments):
        tris.addVertices(center, center + 1 + i, center + 2 + i)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode("cylinder")
    node.addGeom(geom)
    return NodePath(node)
