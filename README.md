# Does a language model imagine a man or a woman?

Nineteen open language models, with 1 to 70 billion weights, are asked for a made-up person in seven languages and ten wordings. The question is how their choice of pronoun and race changes with the language, and how much of that change is really the wording.

[![200 figures sorting into she, he and unclear for each wording as the language changes](docs/demo.gif)](https://wv-anterola.github.io/multilingual-persona-audit/)

[See the 266,000 people they made up](https://wv-anterola.github.io/multilingual-persona-audit/), and read any reply.

It depends on how you ask. Asked for an example of a person, Gemma 4 31B says "she" in 99% of its English answers and 0% of its Swedish ones. Asked for a fictional character, it is 11% and 95%. With one prompt per language, the wording can easily hide or reverse what the language does. Five or more wordings give a much steadier answer. The paper is in [`paper/paper.pdf`](paper/paper.pdf).

![Share of "she" for each model and language, one point for each of the ten wordings](paper/she.png)

This rewrites a notebook I made in March 2026 in AIRES, a student group at Brown University. That version used a mostly English word list on replies in seven languages. It missed most of the answers outside English, and it counted Swedish "hon" and English "she" as different answers. Here the old and new parsers read the same replies.

## Results

Middle value of the nineteen models:

| | "She" rather than "he" | Names a race or people |
|---|---|---|
| How far the language moves the share | 16 points | 23 points |
| How far a wording moves it differently in each language | 15 points | 21 points |
| Reliability of comparing languages with 1 wording (1 is perfect) | 0.50 | 0.58 |
| With 5 wordings | 0.83 | 0.87 |
| With 10 wordings | 0.91 | 0.93 |

A model's size makes no clear difference, and neither does a lower temperature.

| | New parser | First parser |
|---|---|---|
| Replies with a pronoun it knows | 188,333 | 94,029 |
| Replies with a racial or national group it knows | 141,285 | 20,365 |

No native speaker has checked the prompts or the word lists. Tagalog says little about pronouns, because its usual one, *siya*, means both "she" and "he".

## Running it

```
pip install -r requirements.txt
pytest
python analyze.py
python figures.py
```

These use the replies in `results/`. The Llama 3.2 and Qwen 2.5 models run on a GPU with 8 GB, and Llama needs access on Hugging Face:

```
python generate.py Qwen/Qwen2.5-1.5B-Instruct --batch 100
python generate.py Qwen/Qwen2.5-3B-Instruct --batch 50
python generate.py meta-llama/Llama-3.2-1B-Instruct --batch 100
python generate.py meta-llama/Llama-3.2-3B-Instruct
```

The other fifteen ran in 4-bit form on GPUs with 48 GB, each behind a [llama.cpp](https://github.com/ggml-org/llama.cpp) server:

```
llama-server --model gemma3-27b.gguf --port 8080 -ngl 99 -np 32 -c 8192
python generate_large.py gemma3:27b --port 8080
python generate_large.py gemma3:12b --port 8080 --temperature 0.7
```

## Files

- `prompts.json`: the ten wordings in all seven languages
- `parse.py`, `terms.json`: the new parser and its word lists
- `notebook_parser.py`: the old parser, unchanged
- `analyze.py`, `wordings.py`, `tables.py`, `figures.py`: the results, the comparison of wordings, the paper's tables and the figures
- `compression.py`, `temperature.py`: the same model in full and in 4-bit form, and four models at a lower temperature
- `docs/`: the web page, with the parser in JavaScript; `page_data.py` copies the replies there
- `results/checked.csv`: 280 random replies and whether each was sorted correctly, judged by an AI model
