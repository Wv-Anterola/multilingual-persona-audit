"""Copies the word lists and the replies into docs/ for the web page."""
import json
import shutil

import pandas as pd

from analyze import MODELS


def main():
    shutil.copy("terms.json", "docs/terms.json")
    for name in MODELS:
        replies = pd.read_csv(f"results/{name}.csv", keep_default_na=False).sort_values("sample")
        nested = {language: {prompt: group.reply.tolist() for prompt, group in part.groupby("prompt")}
                  for language, part in replies.groupby("language")}
        with open(f"docs/{name}.json", "w", encoding="utf-8") as f:
            json.dump(nested, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
