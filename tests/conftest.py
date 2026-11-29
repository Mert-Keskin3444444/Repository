import pathlib

REPO_ROOT = pathlib.Path(__file__).parent.parent
VIDEO_ROOT = REPO_ROOT / "video"
RUNPOD_DIR = VIDEO_ROOT / "runpod"
FIXTURES   = pathlib.Path(__file__).parent / "fixtures"
