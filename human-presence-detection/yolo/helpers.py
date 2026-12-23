import sys
from pathlib import Path

import torch
from PIL import Image, ImageOps
from ultralytics import YOLO

HUMAN = "human"
NO_HUMAN = "no_human"

BASE_DIR = Path(__file__).resolve().parent
PREPARED_DIR = BASE_DIR / "prepared"
RUNS_DIR = BASE_DIR / "runs"
RUN_NAME = "human-presence"
DEFAULT_WEIGHTS = RUNS_DIR / RUN_NAME / "weights" / "best.pt"

MAX_SIDE = 1024
PADDING_COLOUR = (114, 114, 114)


def select_device(requested: str) -> str:
    """Turn auto|cpu|cuda into a device, failing if cuda is requested but unavailable."""
    if requested == "cuda" and not torch.cuda.is_available():
        sys.exit("--device cuda was requested, but PyTorch cannot find a usable NVIDIA GPU. "
                 "Check the driver and that a CUDA build of PyTorch is installed.")
    if requested == "cpu" or not torch.cuda.is_available():
        print("Using device: cpu")
        return "cpu"
    print(f"Using device: cuda:0 ({torch.cuda.get_device_name(0)})")
    return "cuda:0"


def find_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("."))


def load_square_image(path: Path) -> Image.Image:
    """Load an image and pad it to a square.

    YOLO classification centre-crops non-square images, which could cut out a
    person standing near the edge. Padding first keeps the whole scene.
    """
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    side = max(image.size)
    return ImageOps.pad(image, (side, side), color=PADDING_COLOUR)


def try_load(path: Path) -> Image.Image | None:
    try:
        return load_square_image(path)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        print(f"Warning: skipping {path}: {error}", file=sys.stderr)
        return None


def load_model(weights: Path) -> YOLO:
    if not weights.is_file():
        sys.exit(f"Weights not found: {weights}. Run train.py first, or pass --weights.")
    model = YOLO(str(weights))
    if model.task != "classify" or HUMAN not in model.names.values():
        sys.exit(f"{weights} is not a human presence model. Use weights produced by train.py.")
    return model


def human_probability(model: YOLO, image: Image.Image, device: str) -> float:
    human_index = next(i for i, name in model.names.items() if name == HUMAN)
    result = model.predict(image, device=device, verbose=False)[0]
    return float(result.probs.data[human_index])


def threshold(value: str) -> float:
    number = float(value)
    if not 0 <= number <= 1:
        raise ValueError
    return number


def add_inference_arguments(parser) -> None:
    """Options shared by evaluate.py and predict.py."""
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--threshold", type=threshold, default=0.5,
                        help="minimum human probability, 0 to 1, to report a human")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
