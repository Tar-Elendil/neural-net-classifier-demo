import argparse
import sys

import helpers


def ratio(part: int, total: int) -> str:
    return f"{part / total:.1%}" if total else "n/a"


def main():
    parser = argparse.ArgumentParser(description="Score the model on the test images held back by train.py.")
    helpers.add_inference_arguments(parser)
    args = parser.parse_args()

    test_dir = helpers.PREPARED_DIR / "test"
    if not test_dir.is_dir():
        sys.exit(f"Test images not found: {test_dir}. Run train.py first.")

    device = helpers.select_device(args.device)
    model = helpers.load_model(args.weights)

    # Keyed by (is human, predicted human)
    counts = {(a, p): 0 for a in (True, False) for p in (True, False)}
    for label in (helpers.HUMAN, helpers.NO_HUMAN):
        for path in helpers.find_files(test_dir / label):
            probability = helpers.human_probability(model, helpers.load_square_image(path), device)
            counts[label == helpers.HUMAN, probability >= args.threshold] += 1

    found, missed = counts[True, True], counts[True, False]
    false_alarms, correct_empty = counts[False, True], counts[False, False]
    total = sum(counts.values())

    print(f"Test images:              {total}")
    print(f"Accuracy:                 {ratio(found + correct_empty, total)}")
    print(f"Precision (human):        {ratio(found, found + false_alarms)}")
    print(f"Recall (human):           {ratio(found, found + missed)}")
    print(f"Humans found:             {found}")
    print(f"Humans missed:            {missed}")
    print(f"False alarms:             {false_alarms}")
    print(f"Correctly without humans: {correct_empty}")


if __name__ == "__main__":
    main()
