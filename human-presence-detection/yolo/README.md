# Overview
This proof of concept answers one question about an image: does it contain a human?

It fine-tunes a pretrained [Ultralytics YOLO](https://docs.ultralytics.com/tasks/classify/) classification model on images you have already tagged. The model gives a yes/no answer for the whole image. It does not show where a person is or how many there are.

Training and prediction use an NVIDIA GPU when one is available, and the CPU otherwise.

## Dataset
No images are included. Sort your tagged images into two folders:

```
dataset/
├── human/       images containing at least one person
└── no_human/    images without people
```

Each folder needs at least 10 readable images, which is only enough to check that everything runs. Expect to need hundreds or more per folder for useful results.

- Use images like the ones the model will see in practice, with the same cameras, lighting and distances.
- Include difficult cases: people who are partly hidden, far away or at the edge of the frame, and empty scenes with statues, posters or mannequins.
- Keep the two folders roughly the same size.
- Avoid near-duplicates, such as consecutive video frames. They can land in both the training and test images and make the scores look better than they are.

The `dataset` folder, generated images and model weights are ignored by Git.

## Setup
Tested with Python 3.14, Ultralytics 8.4.254 and PyTorch 2.16.0. Run all commands from this folder.

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### NVIDIA GPU
Install a current NVIDIA driver, then check whether PyTorch can use the GPU:

```bash
python -c "import torch; print(torch.cuda.is_available())"
```

If this prints `False`, uninstall `torch` and `torchvision`, then reinstall them with the CUDA command from the [PyTorch install page](https://pytorch.org/get-started/locally/).

## Usage

### Train
```bash
python train.py --data dataset --epochs 20
```

The base model is downloaded on first use. The best weights are saved to `runs/human-presence/weights/best.pt`, replacing those from the previous run.

| Option | Default | Description |
|---|---|---|
| `--data` | `dataset` | Folder containing `human/` and `no_human/` |
| `--model` | `yolo11n-cls.pt` | Model to start from. `yolo11s-cls.pt` is larger and slower, but may be more accurate |
| `--epochs` | `20` | Passes over the training images |
| `--imgsz` | `224` | Image size used by the model. Larger can help with distant people, but is slower |
| `--batch` | `16` | Images per step. Lower it if you run out of memory |
| `--seed` | `42` | Controls how images are split |
| `--device` | `auto` | `auto`, `cpu` or `cuda` |

`auto` uses the first NVIDIA GPU if there is one. `cuda` stops with an error if no GPU is usable, rather than falling back to the CPU.

### Evaluate
```bash
python evaluate.py
```

This scores the model on test images that were not used in training:
- **Precision**: of the images reported as human, how many really were
- **Recall**: of the images with a human, how many were found

### Predict
```bash
python predict.py photo.jpg
python predict.py folder-of-images
```

Example output:
```
photo.jpg: HUMAN (human probability 94.0%)
```

`evaluate.py` and `predict.py` both accept `--device`, `--weights` and `--threshold`. An image is reported as human when its probability reaches the threshold (default `0.5`). Lower it to miss fewer people, at the cost of more false alarms.

## How it works
1. `train.py` copies each image into `prepared/`, padded to a square. YOLO classification otherwise crops the sides of non-square images, which could remove a person at the edge. Your original images are not changed.
2. The copies are split per class: 70% for training, 20% for choosing the best epoch and 10% for the final test.
3. YOLO starts from weights pretrained on ImageNet and is fine-tuned on the two classes.
4. `evaluate.py` and `predict.py` pad images in the same way before asking the model.

## Limitations
- Small or distant people are easily missed, because images are shrunk to 224 pixels by default.
- The model is only as good as the images it was trained on. Evaluate it on your own data, and do not rely on it for safety or security decisions.
- With few test images, scores vary a lot between runs.

## Licence
This folder is licensed under [AGPL-3.0](LICENSE), unlike the rest of the repo, which is MIT. This is because it depends on Ultralytics YOLO, which is AGPL-3.0 unless you have a [commercial licence](https://www.ultralytics.com/license).

Ultralytics applies the same terms to its pretrained models and to models fine-tuned from them. Check the terms before using this example, or a model trained with it, in a closed-source product or a network service.
