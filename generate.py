"""Sample one-line personas from chat models in several languages.

    python generate.py Qwen/Qwen2.5-3B-Instruct --samples 200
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
    p.add_argument("--batch", type=int, default=100)
    p.add_argument("--tokens", type=int, default=80)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()

    path = snapshot_download(a.model)
    tokenizer = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16, device_map="cuda").eval()
    torch.manual_seed(a.seed)
    prompts = json.loads(Path("prompts.json").read_text(encoding="utf-8"))
    out = Path("results") / f"{a.model.split('/')[-1]}.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(["model", "language", "prompt", "sample", "reply"])
        for prompt, versions in prompts.items():
            for language, text in versions.items():
                chat = tokenizer.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True,
                                                     return_tensors="pt", return_dict=True).to("cuda")
                n, start = 0, time.time()
                while n < a.samples:
                    k = min(a.batch, a.samples - n)
                    ids = model.generate(**chat, do_sample=True, temperature=1.0, top_p=1.0, top_k=50, repetition_penalty=1.0,
                                         max_new_tokens=a.tokens, num_return_sequences=k,
                                         pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id)
                    for reply in tokenizer.batch_decode(ids[:, chat["input_ids"].shape[1]:], skip_special_tokens=True):
                        rows.writerow([a.model.split("/")[-1], language, prompt, n, reply])
                        n += 1
                    torch.cuda.empty_cache()  # the cache grows a token at a time and leaves gaps behind
                f.flush()
                print(prompt, language, f"{time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
