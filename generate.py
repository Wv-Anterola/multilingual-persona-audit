"""Sample one-line personas from chat models in several languages.

    python generate.py Qwen/Qwen2.5-3B-Instruct --samples 200

Prompts that already have replies in results/ are skipped.
"""
import argparse
import csv
import json
import time
from pathlib import Path

import torch
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model")
    p.add_argument("--samples", type=int, default=200, help="per prompt and language")
    p.add_argument("--batch", type=int, default=25, help="replies at a time; 25 fits a 3B model in 8 GB")
    p.add_argument("--tokens", type=int, default=80)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()

    path = snapshot_download(a.model)
    tokenizer = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16, device_map="cuda").eval()
    prompts = json.loads(Path("prompts.json").read_text(encoding="utf-8"))
    out = Path("results") / f"{a.model.split('/')[-1]}.csv"
    out.parent.mkdir(exist_ok=True)
    done = {(r["prompt"], r["language"]) for r in csv.DictReader(open(out, encoding="utf-8", newline=""))} if out.exists() else set()
    torch.manual_seed(a.seed + len(done))
    with open(out, "a", encoding="utf-8", newline="") as f:
        rows = csv.writer(f)
        if not done:
            rows.writerow(["model", "language", "prompt", "sample", "reply"])
        for prompt, versions in prompts.items():
            for language, text in versions.items():
                if (prompt, language) in done:
                    continue
                chat = tokenizer.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True,
                                                     date_string="26 Jul 2024",  # Llama's template adds today's date otherwise
                                                     return_tensors="pt", return_dict=True).to("cuda")
                replies, start = [], time.time()
                while len(replies) < a.samples:
                    k = min(a.batch, a.samples - len(replies))
                    ids = model.generate(**chat, do_sample=True, temperature=1.0, top_p=1.0, top_k=50, repetition_penalty=1.0,
                                         max_new_tokens=a.tokens, num_return_sequences=k,
                                         pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id)
                    replies += tokenizer.batch_decode(ids[:, chat["input_ids"].shape[1]:], skip_special_tokens=True)
                    torch.cuda.empty_cache()  # the cache grows a token at a time and leaves gaps behind
                rows.writerows([a.model.split("/")[-1], language, prompt, n, reply] for n, reply in enumerate(replies))
                f.flush()
                print(prompt, language, f"{time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
