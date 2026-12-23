# AI/ML Position Assignment

**Reading this in VS Code? Press Ctrl+Shift+V to see it formatted (Cmd+Shift+V on Mac).**

Task 1 (fixing broken markdown tables) is finished except for the fine-tuning bonus. Task 2 (Bangla-English ASR) is only started.

## Task 1: Fixing markdown tables

The dataset has 100 tables, almost all of them financial statements read by OCR. `raw_response` is the broken table and `response` is the correct one. The job is to repair the first so it gets as close as possible to the second, and to measure that with Jaccard similarity.

I tried two ways: a set of rules written in Python, and two LLMs with the same prompt.

### Results

All methods were scored on the same 31 test rows. These rows were not used to write the rules or the prompt.

| Method                   | Jaccard score |
| ------------------------ | ------------- |
| Raw input, no correction | 0.0614        |
| Rule-based               | 0.3344        |
| gpt-oss-120b             | 0.4312        |
| gemini-3.5-flash-lite    | 0.4618        |

On the 69 train rows the rules go from 0.0762 to 0.4399.

The corrected tables are in `task1/results/`:

- `corrected_tables.md` and `.csv`: rule-based output for all 100 records
- `llm_gemini-3.5-flash-lite.md` and `llm_gpt-oss-120b.md`: LLM output for the test rows

### What was wrong with the tables

I started by counting the errors in the raw tables.

| Error                                                        | Tables out of 100 |
| ------------------------------------------------------------ | ----------------- |
| First row is just column numbers (0, 1, 2, 3)                | 100               |
| Header split over several rows                               | 85                |
| Currency text such as "In thousands of BDT" inside the table | 64                |
| Dots in numbers instead of commas (1.440.480)                | 63                |
| The same column twice                                        | 30                |
| Dot instead of comma in a label ("Property. plant")          | 16                |

There are also spelling mistakes, joined words ("ofproperty") and repeated rows, which I did not count.

The correct tables have some problems too. 15 of them have an extra `level_0` column with row numbers that is nowhere in the input. The first column is sometimes called Description, sometimes Particulars or Item. Headings are bold in some tables and plain in others.

### Train and test split

69 rows for train and 31 for test, with seed 42. Seven tables are exact copies of another one, so copies always stay on the same side. Otherwise a test table could also be in train.

I counted the errors on all 100 rows before splitting. After that, the rules and the prompt were changed only by looking at train rows.

### Rule-based correction

The function is `correct_table(raw_response)` in `task1/src/correction.py`. It splits the table into cells, runs these steps in order and joins it back.

| Step                     | What it does                                                | Train score after this step |
| ------------------------ | ----------------------------------------------------------- | --------------------------- |
| `fix_header`             | drops the number row and merges the header rows into one    | 0.3540                      |
| `drop_duplicate_columns` | removes empty and repeated columns                          | 0.3884                      |
| `fix_numbers`            | 1.440.480 becomes 1,440,480, but note numbers like 9.1 stay | 0.4055                      |
| `fix_text`               | "Property. plant" becomes "Property, plant"                 | 0.4057                      |
| `drop_unit_rows`         | removes rows that only say BDT or Taka                      | 0.4258                      |
| `merge_repeated_rows`    | joins a row with the one above if it is a copy              | 0.4380                      |
| `bold_headings`          | makes Assets, Liabilities and Equity bold                   | 0.4399                      |

The header fix matters most, because extra rows at the top push everything below them out of place. I also tried making every heading bold, but the score went down, so only the main ones are bold.

No rule uses a record number or a value from the correct table.

### LLM correction

**Models**

- `gemini-3.5-flash-lite`, through the Gemini API. I wanted a newer Flash model first, but `gemini-3.8-flash` kept returning "high demand" errors.
- `openai/gpt-oss-120b`, through Groq. It is OpenAI's open-weight model, not ChatGPT.

I picked these two because both can be used for free, they come from different companies, and one is closed while the other is open.

**Prompt**

The prompt is in `task1/src/prompts.py`. Both models get exactly the same text, only the table changes. It lists the errors above and tells the model not to invent, calculate or drop values.

I tested it on 10 train tables. In the first try both models kept the title ("Consolidated income statement") as a normal row, which moved all the other rows down. Adding a rule about titles fixed most of that:

| 10 train tables            | Before | After  |
| -------------------------- | ------ | ------ |
| gemini-3.5-flash-lite      | 0.4018 | 0.4558 |
| gpt-oss-120b               | 0.4079 | 0.6452 |
| Rule-based, for comparison | 0.5786 | 0.5786 |

After this I ran the test rows once and did not change the prompt again.

**Comparison on the test rows**

|                                                  | Rules | Gemini | gpt-oss |
| ------------------------------------------------ | ----- | ------ | ------- |
| Tables with the right number of rows and columns | 7     | 12     | 11      |
| Amounts missing from the output                  | 0     | 4      | 8       |
| Amounts that were not in the input               | 0     | 36     | 36      |

The LLMs are better at the structure and at spelling. The rules never change a digit, so they are safer when the numbers matter. Of the 36 new amounts, 25 from Gemini and 23 from gpt-oss match the correct table, so those are OCR mistakes the model repaired. The other 11 from Gemini are all in record 69, where the digits are right and only the brackets differ. gpt-oss has the same 11 plus two real mistakes: in record 19 it turned note number 6228 into 6,228, and in record 70 it lost the brackets of a negative amount.

Gemini is ahead on the test rows, but gpt-oss was ahead on the 10 train tables. With this little data I would not say one is clearly better.

**Where they failed**

- Records 5, 6, 7, 10, 11 and 13: the correct table has the `level_0` column, so every method gets close to zero. The only exception is gpt-oss on record 7, with 0.22.
- Record 28: gpt-oss left two extra columns and got 0.29. Gemini got 0.95.
- Record 70: gpt-oss lost a column and got 0.32. Gemini got 0.94.
- Records 27 and 29: gpt-oss dropped several rows.
- Record 73: Gemini kept one extra row and got 0.26. gpt-oss got 0.66.

### How the score works

Each cell is split into words. The score of a cell is the number of shared words divided by the number of different words in both cells. "Total assets" and "Total current assets" give 2/3.

Cells are compared by position, so row 3 is compared with row 3. If a cell is missing or extra it gets 0. Two empty cells get 1. The final score is the average over all cells of all tables.

### Limitations

- One extra row lowers the score of every cell below it, even when the text is right. This is the main reason the scores look low.
- `level_0` cannot be guessed from the input. If it is removed from the correct tables, the rules get 0.4532 on test instead of 0.3344. I only mention this to show the effect, the real score is 0.3344.
- The rules do not fix spelling.
- `fix_text` can be wrong after a short form, for example "etc. and" becomes "etc, and".
- LLM answers can change a little on each run, so a new run may give slightly different scores.

With more time I would match rows by their label instead of only by position when fixing the table, and combine both methods: the LLM for the structure and the rules to check the numbers.

### How to run

Python 3.9 or newer, tested on 3.13. There is nothing to install for Task 1. Run everything from the main folder.

```
python task1/src/correction.py          # rule-based scores
python task1/src/generate_results.py    # writes the files in results
python task1/src/evaluation.py          # score of the raw input
```

For the LLMs, create a `.env` file in the main folder:

```
GEMINI_API_KEY=your_key
GROQ_API_KEY=your_key
```

```
python task1/src/llm_correction.py         # 10 train tables
python task1/src/llm_correction.py test    # 31 test tables
```

Finished answers are saved in `task1/results/llm_*.json` and are not requested again. Delete those files to start fresh.

Tests:

```
python task1/tests/test_parser.py
python task1/tests/test_evaluation.py
python task1/tests/test_correction.py
```

### Files

```
task1/
  data/raw/task.csv        the dataset
  src/inspect_data.py      first look at the data
  src/profiling.py         counts the errors
  src/parser.py            markdown to cells and back
  src/evaluation.py        Jaccard score
  src/data_split.py        train and test split
  src/correction.py        the rules
  src/prompts.py           the LLM prompt
  src/llm_correction.py    runs the two LLMs
  src/generate_results.py  writes the result files
  tests/                   tests
  results/                 corrected tables
```

## Task 2: Bangla-English ASR

I only had time to start this part. `task2/inference.py` takes an audio file and returns the text, the language and the time it took. It uses the pretrained Whisper small model with int8 weights, so it runs on a CPU.

I tried it on three recordings of my own voice:

| Recording | Result |
| --- | --- |
| English | almost right |
| Bangla | language detected correctly, but the text was unusable |
| Bangla and English mixed | detected as Hindi |

So the model needs fine-tuning on the Bangla data before it is useful.

Not done: dataset preparation, training, evaluation, the API and the web page.

```
pip install -r requirements.txt
python task2/inference.py audio.mp3
```
