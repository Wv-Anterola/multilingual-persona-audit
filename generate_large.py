"""Sample the same personas from larger models, through a llama.cpp server that already has the model loaded.

    llama-server -m gemma-3-27b.gguf -ngl 99 -np 32 -c 8192 --port 8080
    python generate_large.py gemma3:27b --samples 200

Prompts that already have replies in results/ are skipped.
"""
import argparse
import csv
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# each maker's own chat format with no system prompt, except the dates that Llama's always starts with,
# and with an empty thought first where a model would otherwise think out loud
CHAT = {
    "llama3": "<|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n<|eot_id|>"
              "<|start_header_id|>user<|end_header_id|>\n\n{}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n",
    "gemma3": "<start_of_turn>user\n{}<end_of_turn>\n<start_of_turn>model\n",
    "qwen3": "<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n",
    "gemma4:e4b": "<bos><|turn>user\n{}<turn|>\n<|turn>model\n",
    "gemma4": "<bos><|turn>user\n{}<turn|>\n<|turn>model\n<|channel>thought\n<channel|>",
    "mistral": "[INST]{}[/INST]",
}


def ask(port, prompt, seed, tokens, temperature):
    """One reply, drawn the way generate.py does it, and the number of tokens in the prompt."""
    body = dict(prompt=prompt, seed=seed, n_predict=tokens, samplers=["top_k", "temperature"], top_k=50, temperature=temperature, stream=True)
    request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
    text = ""
    with urllib.request.urlopen(request, timeout=600) as answer:
        for line in answer:
            if line.startswith(b"data: "):
                part = json.loads(line[6:])
                if "error" in part:  # the last character was cut in half, which the server won't return
                    return text + "\ufffd", None
                text += part["content"]
    return text, part["tokens_evaluated"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("model")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--samples", type=int, default=200, help="per prompt and language")
    p.add_argument("--parallel", type=int, default=32, help="replies at a time, the same as the server's -np")
    p.add_argument("--tokens", type=int, default=80)
    p.add_argument("--prompts", nargs="*")
    p.add_argument("--temperature", type=float, default=1.0)
    a = p.parse_args()

    prompts = json.loads(Path("prompts.json").read_text(encoding="utf-8"))
    chat = next(form for maker, form in CHAT.items() if a.model.startswith(maker))
    out = Path("results") / f"{a.model.replace(':', '-')}{'' if a.temperature == 1 else f' at {a.temperature}'}.csv"
    out.parent.mkdir(exist_ok=True)
    done = {(r["prompt"], r["language"]) for r in csv.DictReader(open(out, encoding="utf-8", newline=""))} if out.exists() else set()
    with open(out, "a", encoding="utf-8", newline="") as f, ThreadPoolExecutor(a.parallel) as pool:
        rows = csv.writer(f)
        if not done:
            rows.writerow(["model", "language", "prompt", "sample", "reply"])
        cells = [(prompt, language, text) for prompt, versions in prompts.items() for language, text in versions.items()]
        for i, (prompt, language, text) in enumerate(cells):
            if (prompt, language) in done or prompt not in (a.prompts or prompts):
                continue
            start = time.time()
            answers = list(pool.map(lambda n: ask(a.port, chat.replace("{}", text), i * a.samples + n, a.tokens, a.temperature), range(a.samples)))
            rows.writerows([out.stem, language, prompt, n, reply] for n, (reply, _) in enumerate(answers))
            f.flush()
            print(prompt, language, f"{time.time() - start:.0f} s, {max(n or 0 for _, n in answers)} tokens in the prompt,",
                  sum(n is None for _, n in answers), "cut in the middle of a character", flush=True)


if __name__ == "__main__":
    main()
