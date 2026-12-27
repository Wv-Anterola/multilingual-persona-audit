# Does a language model imagine a man or a woman?

Three open language models are asked for a made-up person in seven languages. The question was how their choice of pronoun and race changes with the language.

[![200 figures sorting into she, he and unclear for each wording as the language changes](docs/demo.gif)](https://wv-anterola.github.io/multilingual-persona-audit/)

[See all 8,400 people they made up](https://wv-anterola.github.io/multilingual-persona-audit/), and read any reply.

The answer depends on how you ask. When Qwen2.5-3B has to name a person who doesn't exist, it picks "she" far less often in English than in Chinese. When it has to imagine a person, the order flips. The paper is in [`paper/paper.pdf`](paper/paper.pdf).

![Share of "she" for each model, language and prompt](paper/she.png)

This rewrites a notebook I made in March 2026 in AIRES, a student group at Brown University. That version used a mostly English word list on replies in seven languages. It missed most of the answers outside English, and it counted Swedish "hon" and English "she" as different answers. Here the old and new parsers read the same 8,400 replies.

## Results

| "She" among "she" and "he" | Name a person who doesn't exist | Imagine a person |
|---|---|---|
| Qwen2.5-3B, English | 1% | 89% |
| Qwen2.5-3B, Chinese | 29% | 2% |
| Qwen2.5-1.5B, English | 12% | 46% |
| Qwen2.5-1.5B, Chinese | 33% | 23% |
| Llama-3.2-3B, English | 97% | 95% |
| Llama-3.2-3B, Chinese | 36% | 12% |

| Replies outside English | The new parser finds it in | The old one gets it in |
|---|---|---|
| A pronoun | 2,977 | 1,166 of those |
| A racial or national group | 2,485 | 68 of those |

No native speaker has checked the prompts or the word lists. The Tagalog replies are mostly unusable.

## Running it

```
pip install -r requirements.txt
pytest
python analyze.py
python figures.py
```

These use the replies in `results/`. To generate them again you need a GPU with 8 GB, and access to Llama on Hugging Face:

```
python generate.py Qwen/Qwen2.5-1.5B-Instruct --samples 200
python generate.py Qwen/Qwen2.5-3B-Instruct --samples 200
python generate.py meta-llama/Llama-3.2-3B-Instruct --samples 200 --batch 25
```

## Files

- `prompts.json`: both prompts in all seven languages
- `parse.py`, `terms.json`: the new parser and its word lists
- `notebook_parser.py`: the old parser, unchanged
- `analyze.py`, `figures.py`: the tables and figures
- `docs/`: the web page, with the parser in JavaScript; `page_data.py` copies the replies there
- `results/checked.csv`: 280 random replies and whether each was sorted correctly, judged by an AI model
