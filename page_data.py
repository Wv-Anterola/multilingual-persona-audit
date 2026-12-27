"""Copies the word lists and the 8,400 replies into docs/ for the web page."""
import json
import shutil
from pathlib import Path

import pandas as pd


def main():
    shutil.copy("terms.json", "docs/terms.json")
    for path in Path("results").glob("*-Instruct.csv"):
        replies = pd.read_csv(path, keep_default_na=False).sort_values("sample")
        nested = {language: {prompt: group.reply.tolist() for prompt, group in part.groupby("prompt")}
                  for language, part in replies.groupby("language")}
        name = path.stem.removesuffix("-Instruct")
        with open(f"docs/{name}.json", "w", encoding="utf-8") as f:
            json.dump(nested, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
