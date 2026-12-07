# ML Metadata Lab: Tracking a Data Validation Pipeline

When a model starts behaving strangely, one of the first questions is "what data was this built from?" [ML Metadata](https://www.tensorflow.org/tfx/guide/mlmd) (MLMD) is the library TFX uses to answer that: every time a pipeline step runs, it writes down what went in and what came out. In this lab I used it on its own, without TFX, to see what it actually records under the hood.

The notebook runs TensorFlow Data Validation (TFDV) on the Chicago Taxi dataset and logs every step by hand: the datasets, the runs, the files they produced, and how they all connect. Then it asks the store questions, like which dataset a schema came from.

I started from the [ML Metadata lab](https://github.com/raminmohammadi/MLOps/tree/main/Labs/MLMD_Labs/Lab1) in Ramin Mohammadi's MLOps course. The original records a single run, which infers a schema from the training data, in a temporary store that disappears when the notebook closes. With only one step there isn't much history to trace, so I turned it into a small two-step pipeline where the schema actually gets used.

## What I changed

**The records stick around.** The original used an in-memory database, so everything vanished when the notebook closed, which defeats the point of keeping records. I switched it to a SQLite file (`mlmd.sqlite`) that can be opened and queried later. Each run starts with a fresh file so the IDs in the saved outputs don't drift.

**Statistics get recorded too.** The original creates a statistics type as a bonus exercise but never records any statistics with it. Now the stats TFDV computes are saved to `train_stats.pbtxt` and recorded next to the schema, as outputs of the same run.

**The schema actually gets used.** A schema's real job is checking new data, so I added a second run that validates the eval split against it and records whatever it finds. It turned up something real: the eval data has `company` and `payment_type` values that never appear in the training data, so a schema built from training data alone rejects them. The details are in `eval_anomalies.pbtxt`.

**Tracing the whole chain in one go.** The original follows the links one step at a time by hand. I wrote a short recursive function that starts from any file, finds the run that produced it, and keeps working back through that run's inputs. Starting from the anomalies report, it prints:

```
Chicago Taxi eval anomalies [eval]  (./eval_anomalies.pbtxt)
  produced by run "validate_eval" (COMPLETED) from:
    Chicago Taxi dataset [eval]  (./data/eval/data.csv)
    Chicago Taxi Schema  (./schema.pbtxt)
      produced by run "infer_schema_train" (COMPLETED) from:
        Chicago Taxi dataset [train]  (./data/train/data.csv)
```

**One experiment holds everything.** The original only linked the schema and the first run to the `Demo` experiment. I linked all five files and both runs, so the experiment on its own is enough to list everything in it.

**A few small fixes.** The original imported `urllib` but called `urllib.request`, which only worked because TensorFlow happened to import it first. The dataset download now skips itself when `data/` is already there. And since the schema now has two events (made by one run, used by the other), the lookup picks the right one by its type instead of assuming it's first in the list.

## Running it

Getting this to run on a Mac took more work than the lab itself. Recent TFDV versions are only published for Linux on Intel/AMD machines, so they won't install on Apple Silicon. Everything runs in Docker instead:

```bash
docker build -t mlmd-lab .
docker run --rm -v "$PWD":/lab mlmd-lab
```

That runs every cell and saves the outputs back into `MLMD_Lab1.ipynb`, along with the schema, statistics, anomalies report and SQLite store. Once the image is built it takes about 15 seconds. Open the notebook in Jupyter or VS Code to read through it.

One more Mac catch: under Docker's x86 emulation, a Jupyter kernel starts up but never responds. So `run_notebook.py` runs the cells directly in IPython and writes the outputs into the notebook itself. On a regular Linux x86_64 machine with Python 3.10, `pip install -r requirements.txt notebook` should let you use Jupyter as usual, though I've only tested the Docker route.

## Files

| Path | What it is |
|---|---|
| `MLMD_Lab1.ipynb` | The lab notebook, with outputs |
| `data/` | Chicago Taxi train, eval and serving splits (CSV) |
| `schema.pbtxt` | Schema TFDV inferred from the training split |
| `train_stats.pbtxt` | Statistics TFDV computed for the training split |
| `eval_anomalies.pbtxt` | What TFDV found when checking the eval split against the schema |
| `run_notebook.py` | Runs the notebook's cells without a Jupyter kernel and saves the outputs |
| `Dockerfile`, `requirements.txt` | The environment: TFDV 1.15.1, ML Metadata 1.15.0, Python 3.10 |
| `img/mlmd_overview.png` | The MLMD data model diagram from the original lab |
