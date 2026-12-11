import argparse

from game.app import MazeApp

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Maze for the navigation study: 6 trials (3 routes x first-person "
                                                 "and bird's-eye view) in random order")
    parser.add_argument("--participant", default="pilot",
                        help="participant ID, used in the data file names and to set the random order of the trials "
                             "and the test (default: %(default)s)")
    args = parser.parse_args()
    MazeApp(args.participant).run()
