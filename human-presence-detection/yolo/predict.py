import argparse
import sys
from pathlib import Path

import helpers


def main():
    parser = argparse.ArgumentParser(description="Report whether images contain a human.")
    parser.add_argument("source", type=Path, help="an image, or a folder of images")
    helpers.add_inference_arguments(parser)
    args = parser.parse_args()

    if not args.source.exists():
        sys.exit(f"Not found: {args.source}")
    paths = helpers.find_files(args.source) if args.source.is_dir() else [args.source]

    device = helpers.select_device(args.device)
    model = helpers.load_model(args.weights)

    predicted = 0
    for path in paths:
        image = helpers.try_load(path)
        if image is None:
            continue
        probability = helpers.human_probability(model, image, device)
        verdict = "HUMAN" if probability >= args.threshold else "NO HUMAN"
        print(f"{path}: {verdict} (human probability {probability:.1%})")
        predicted += 1

    if predicted == 0:
        sys.exit("No readable images found.")


if __name__ == "__main__":
    main()
