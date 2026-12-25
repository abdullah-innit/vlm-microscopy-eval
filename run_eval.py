import csv
import time
from pathlib import Path

import ollama

MODEL = "qwen3.5:4b"
HOST = "http://127.0.0.1:11434"
BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"
OUTPUT_CSV = BASE_DIR / "results.csv"

PROMPTS = {
    "description": "Describe the cell color, texture, staining, and any unusual spots or inclusions in this microscope image in 2-3 sentences.",
    "annotation": "Locate any distinct purple-stained spots, dots, or rings inside the cell (e.g., top edge, bottom, center, left, right, or none) and count how many you see.",
    "diagnosis": "This is a single human red blood cell from a blood smear. Classify it as Parasitized or Uninfected based only on the image. Give one visual reason and your confidence (low, medium, or high).",
}

FIELDNAMES = [
    "model",
    "image",
    "ground_truth",
    "prompt_type",
    "latency_sec",
    "response",
    "verdict",
    "notes",
]


def infer_ground_truth(filename: str) -> str:
    if filename.startswith("label0_"):
        return "Parasitized"
    if filename.startswith("label1_"):
        return "Uninfected"
    return "Unknown"


def main() -> None:
    images = sorted(IMAGES_DIR.glob("*.jpg"))
    if not images:
        print(f"No .jpg files found in {IMAGES_DIR}")
        return

    client = ollama.Client(host=HOST)
    print(f"Model: {MODEL} | Host: {HOST} | Images: {len(images)} | Output: {OUTPUT_CSV.name}")

    total_rows = 0
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()

        for idx, image_path in enumerate(images, start=1):
            ground_truth = infer_ground_truth(image_path.name)
            for prompt_type, prompt in PROMPTS.items():
                print(
                    f"[{idx}/{len(images)}] {image_path.name} | {prompt_type} ...",
                    end=" ",
                    flush=True,
                )
                start = time.perf_counter()
                try:
                    reply = client.chat(
                        model=MODEL,
                        messages=[
                            {
                                "role": "user",
                                "content": prompt,
                                "images": [str(image_path)],
                            }
                        ],
                        think=False,
                    )
                    response = (reply.message.content or "").strip()
                except Exception as exc:
                    response = f"ERROR: {exc}"

                latency_sec = round(time.perf_counter() - start, 2)

                if response.startswith("ERROR:"):
                    print(f"FAILED ({latency_sec:.2f}s) {response}")
                else:
                    print(f"done ({latency_sec:.2f}s)")

                writer.writerow(
                    {
                        "model": MODEL,
                        "image": image_path.name,
                        "ground_truth": ground_truth,
                        "prompt_type": prompt_type,
                        "latency_sec": latency_sec,
                        "response": response,
                        "verdict": "",
                        "notes": "",
                    }
                )
                f.flush()
                total_rows += 1

    print(f"Wrote {total_rows} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
