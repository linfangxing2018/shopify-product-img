"""Generate candidate virtual female models; pick one as the fixed reference.

Usage:
  python -m src.make_model --style "25-year-old East Asian woman, long black hair"
  python -m src.make_model --pick 2      # copies candidate_2.png -> model_ref.png
"""
import argparse
import shutil

from . import config
from .providers import seedream

BASE = ("Professional jewelry brand e-commerce portrait of a {style}. Elegant, natural makeup, "
        "neutral expression, bare neck and ears, hands visible, upper body, soft studio light, "
        "plain light background, photorealistic, sharp facial details.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", default="25-year-old East Asian woman, long black hair, fair skin")
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--pick", type=int, default=0)
    a = ap.parse_args()

    if a.pick:
        src = config.MODEL_DIR / f"candidate_{a.pick}.png"
        shutil.copy(src, config.MODEL_DIR / "model_ref.png")
        print(f"Fixed model -> {config.MODEL_DIR / 'model_ref.png'}")
        return
    for i in range(1, a.count + 1):
        img = seedream.generate(BASE.format(style=a.style), size="2K")
        (config.MODEL_DIR / f"candidate_{i}.png").write_bytes(img)
        print(f"candidate_{i}.png done")


if __name__ == "__main__":
    main()
