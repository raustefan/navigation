import argparse

from game.app import MazeApp
from game.config import BIRD, DEFAULT_MODE, FIRST_PERSON

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Maze for the navigation study")
    parser.add_argument("--mode", choices=(FIRST_PERSON, BIRD), default=DEFAULT_MODE,
                        help="study condition: first-person or bird's-eye view (default: %(default)s)")
    parser.add_argument("--participant", default="pilot",
                        help="participant ID, used in the data file names and to set the order of the test "
                             "(default: %(default)s)")
    args = parser.parse_args()
    MazeApp(args.mode, args.participant).run()
