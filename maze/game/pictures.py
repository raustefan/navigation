"""Pictures of the landmarks for the test questions: each one photographed on its own (no walls, so the
picture gives no hint where it stands), rendered by the game itself at startup.
First person: seen from the front at eye level. Bird's-eye view: seen straight from above, north up,
exactly as it looks in that condition."""
import math

from panda3d.core import OrthographicLens, PerspectiveLens, PNMImage, Texture

from .world import BOX, LAWN

PICTURE_SIZE = 256  # pixels
FOV = 30            # degrees across the picture
ANGLE = 25          # degrees, seen a little from the side: looks more 3D than straight from the front


def capture_landmarks(base, world, top_down=False):
    """{kind: Texture}. Call before the study starts; moves the camera, the caller puts it back afterwards."""
    # A lawn reaching to the horizon instead of the maze floor (whose edge would show in the picture).
    lawn = world.make(BOX, (0, 0, -0.25), (300, 300, 0.25), LAWN, "grass", collide=False)
    keep = {base.camera, lawn} | {node for node, _ in world.landmark_nodes.values()}
    hidden = [np for np in base.render.getChildren() if np not in keep and not np.isHidden()]
    for np in hidden:
        np.hide()
    base.render2d.hide()  # no interface in the pictures
    fog = base.render.getFog()
    if top_down:
        base.render.clearFog()  # as in the bird's-eye view
    cam = base.cam.node()
    old_lens = cam.getLens()
    if top_down:
        lens = OrthographicLens()
        lens.setNearFar(1, 50)
    else:
        lens = PerspectiveLens()
        lens.setAspectRatio(base.getAspectRatio())
        lens.setMinFov(FOV)  # the square cut from the middle of the window spans exactly FOV
        lens.setNearFar(0.05, 200)
    cam.setLens(lens)

    pictures = {}
    try:
        for kind, (node, height) in world.landmark_nodes.items():
            for other, _ in world.landmark_nodes.values():
                other.show() if other == node else other.hide()
            pictures[kind] = (from_above(base, node, lens) if top_down else photograph(base, node, height))
    finally:
        for other, _ in world.landmark_nodes.values():
            other.show()
        for np in hidden:
            np.show()
        base.render2d.show()
        if fog is not None:
            base.render.setFog(fog)
        cam.setLens(old_lens)
        lawn.removeNode()
    return pictures


def photograph(base, node, height):
    size = max(height, 1.8) * 1.35  # what must fit into the picture, in metres
    distance = size / 2 / math.tan(math.radians(FOV / 2))
    a = math.radians(node.getH() + ANGLE)  # in front of the landmark (its front = +y), a little to the side
    x, y = node.getX(), node.getY()
    base.camera.setPos(x - math.sin(a) * distance, y + math.cos(a) * distance, height * 0.5 + 0.6)
    base.camera.lookAt(x, y, height * 0.45)
    return snapshot(base, node)


def from_above(base, node, lens):
    """Straight down onto the landmark and its paved square, north up as in the bird's-eye view."""
    across = 3.6  # metres shown across the picture: the paved square (2.8 m) with a little lawn around it
    aspect = base.getAspectRatio()
    lens.setFilmSize(across * max(aspect, 1), across / min(aspect, 1))  # the square in the middle spans `across`
    base.camera.setPos(node.getX(), node.getY(), 20)
    base.camera.setHpr(0, -90, 0)
    return snapshot(base, node)


def snapshot(base, node):
    for _ in range(2):
        base.taskMgr.step()  # render; simplepbr updates its shader inputs in a task
    shot = PNMImage()
    base.win.getScreenshot(shot)
    side = min(shot.getXSize(), shot.getYSize())
    square = PNMImage(side, side)
    square.copySubImage(shot, 0, 0, (shot.getXSize() - side) // 2, (shot.getYSize() - side) // 2, side, side)
    small = PNMImage(PICTURE_SIZE, PICTURE_SIZE)
    small.gaussianFilterFrom(1.0, square)
    tex = Texture(f"picture-{node.getName()}")
    tex.load(small)
    return tex
