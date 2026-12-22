import json
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from correction import correct_table
from data_split import split_dataset
from evaluation import average_score
from parser import parse_markdown, to_markdown
from profiling import load_dataset
from prompts import SYSTEM_PROMPT, build_user_prompt

ROOT = Path(__file__).parent.parent.parent
RESULTS_DIR = ROOT / "task1" / "results"
MODELS = ("gemini-3.5-flash-lite", "openai/gpt-oss-120b")


# Read the API keys from the .env file
def load_keys():
    keys = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        if "=" in line:
            name, value = line.split("=", 1)
            keys[name.strip()] = value.strip().strip("\"'")
    return keys


# Send a request, and try again when the service is busy or the free limit is reached
def post_json(url, headers, body, attempts=5):
    headers = {"Content-Type": "application/json", "User-Agent": "table-correction/1.0", **headers}
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)

    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            problem = f"HTTP {error.code}: {error.read().decode(errors='replace')[:200]}"
            if error.code not in (429, 500, 503):
                raise RuntimeError(problem) from None
        except (TimeoutError, urllib.error.URLError) as error:
            problem = str(error)

        if attempt < attempts:
            time.sleep(15 * attempt)

    raise RuntimeError(problem)


def ask_gemini(model, prompt, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
    }
    answer = post_json(url, {"x-goog-api-key": key}, body)
    parts = answer["candidates"][0]["content"]["parts"]
    return "".join(part.get("text", "") for part in parts)


def ask_groq(model, prompt, key):
    url = "https://api.groq.com/openai/v1/chat/completions"
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "reasoning_effort": "low",
    }
    answer = post_json(url, {"Authorization": f"Bearer {key}"}, body)
    return answer["choices"][0]["message"]["content"]


# Correct one table with the given model
def correct_with_llm(raw_response, model, keys):
    # Remove the padding spaces first, so the request uses fewer tokens
    prompt = build_user_prompt(to_markdown(parse_markdown(raw_response)))

    if model.startswith("gemini"):
        text = ask_gemini(model, prompt, keys["GEMINI_API_KEY"])
    else:
        text = ask_groq(model, prompt, keys["GROQ_API_KEY"])

    # Keep only the table lines, in case the model adds other text
    return to_markdown(parse_markdown(text))


# Correct all rows with one model. Finished tables are saved, so a new run continues
def run_model(model, rows, keys):
    path = RESULTS_DIR / f"llm_{model.split('/')[-1]}.json"
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    for number, row in enumerate(rows, start=1):
        raw = row["raw_response"]
        if raw in done:
            continue
        try:
            done[raw] = correct_with_llm(raw, model, keys)
        except (RuntimeError, KeyError, IndexError) as error:
            print(f"{model}: table {number} failed: {error}")
            break
        path.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{model}: {number}/{len(rows)}")

    return done


if __name__ == "__main__":
    train, test = split_dataset(load_dataset())

    # Try the prompt on a few train rows. Use "test" only for the final result
    rows = test if "test" in sys.argv[1:] else random.Random(42).sample(train, 10)
    keys = load_keys()

    with ThreadPoolExecutor() as pool:
        answers = list(pool.map(lambda model: run_model(model, rows, keys), MODELS))

    raw = [row["raw_response"] for row in rows]
    expected = [row["response"] for row in rows]
    print(f"\nScores on {len(rows)} rows")
    print(f"raw input: {average_score(raw, expected):.4f}")
    print(f"rule-based: {average_score([correct_table(table) for table in raw], expected):.4f}")

    for model, done in zip(MODELS, answers):
        if all(table in done for table in raw):
            print(f"{model}: {average_score([done[table] for table in raw], expected):.4f}")
        else:
            print(f"{model}: not finished, run the script again")
