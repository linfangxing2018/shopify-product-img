"""Batch-generate new main images: original photo + fixed model reference -> new photo.

Usage:
  python -m src.generate --limit 5            # pilot run
  python -m src.generate                      # all pending
  python -m src.generate --redo 123456        # regenerate one product id
Resumable: products with status 'generated' are skipped.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor

from . import config
from .providers import seedream

PROMPT = (
    "Image 1 is a jewelry product photo, image 2 is the reference model. "
    "Replace the person wearing the jewelry in image 1 with the woman from image 2 "
    "(same face, hairstyle and skin tone). "
    "Keep the jewelry EXACTLY unchanged: same design, shape, gemstones, metal color, "
    "chain structure, engraving, size and proportions. "
    "Keep the original composition, crop, pose, wearing position, camera angle, lighting and background exactly as in image 1. "
    "{extra}Photorealistic, high resolution, no text, no watermark."
)

CATEGORY_HINT = {
    "necklace": "The necklace must sit on the neck exactly as in image 1. ",
    "earring": "The earrings must hang on the ears exactly as in image 1. ",
    "ring": "The ring must be on the same finger in the same position as in image 1. ",
    "bracelet": "The bracelet must be on the wrist exactly as in image 1. ",
}


def hint_for(entry: dict) -> str:
    text = (entry.get("category", "") + " " + entry.get("title", "")).lower()
    for key, hint in CATEGORY_HINT.items():
        if key in text:
            return hint
    return ""


def process(pid: str, entry: dict) -> tuple[str, str | None]:
    try:
        orig = config.ROOT / entry["original_path"]
        img = seedream.generate(PROMPT.format(extra=hint_for(entry)),
                                images=[orig, config.MODEL_DIR / "model_ref.png"])
        out = config.GENERATED / f"{pid}.png"
        out.write_bytes(img)
        entry.update(status="generated", generated_path=str(out.relative_to(config.ROOT)))
        return pid, None
    except Exception as e:
        entry.update(status="failed", error=str(e))
        return pid, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--redo", default="")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()

    if not (config.MODEL_DIR / "model_ref.png").exists():
        raise SystemExit("Pick a model first: python -m src.make_model")
    manifest = config.load_manifest()
    if a.redo:
        todo = [a.redo]
    else:
        todo = [p for p, e in manifest.items() if e.get("status") in ("fetched", "failed", "rejected")]
    if a.limit:
        todo = todo[: a.limit]
    print(f"Generating {len(todo)} products...")
    with ThreadPoolExecutor(a.workers) as ex:
        for pid, err in ex.map(lambda p: process(p, manifest[p]), todo):
            print(("FAIL " if err else "ok   ") + pid, err or "")
            config.save_manifest(manifest)


if __name__ == "__main__":
    main()
