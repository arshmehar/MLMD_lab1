# ML Metadata Lab: Tracking a Data Validation Pipeline

This notebook uses [ML Metadata](https://www.tensorflow.org/tfx/guide/mlmd) (MLMD), the library TFX uses to record what every pipeline step read and wrote, without TFX itself. It runs TensorFlow Data Validation (TFDV) on the Chicago Taxi dataset and records each step by hand: the datasets, the runs, the files they produced and how they connect. The store can then answer questions like "which data was this schema built from?"

I started from the [ML Metadata lab](https://github.com/raminmohammadi/MLOps/tree/main/Labs/MLMD_Labs/Lab1) in Ramin Mohammadi's MLOps course. The original records one TFDV run that infers a schema from the training split, in a throwaway in-memory store. I extended it into a small two-step pipeline that also uses the schema, so the lineage queries have a real chain to follow.

## What I changed

**A store that persists.** The original used MLMD's fake in-memory database, so everything was gone when the notebook closed. The store is now a SQLite file, `mlmd.sqlite`, so the records can be opened and queried later. The notebook starts from an empty file on every run so the IDs in the saved outputs stay the same.

**Statistics are recorded.** The original registers a statistics artifact type as a bonus exercise but never records one. The statistics TFDV computes are now saved to `train_stats.pbtxt` and recorded as a second output of the schema run, next to the schema.

**A second run that uses the schema.** In a real pipeline the schema exists to check new data, so I added a validation run: it takes the eval split and the schema as inputs and records an anomalies report as its output. It found 2 anomalies: the eval split has `company` and `payment_type` values that never appear in the training split, so a schema inferred from training data alone would reject them. The report is in `eval_anomalies.pbtxt`.

**A lineage query that walks the whole chain.** The original follows the events one hop at a time by hand. I added a short recursive function that starts at any artifact, finds the run that produced it, and repeats for each of that run's inputs. Starting from the anomalies report it prints:

```
Chicago Taxi eval anomalies [eval]  (./eval_anomalies.pbtxt)
  produced by run "validate_eval" (COMPLETED) from:
    Chicago Taxi dataset [eval]  (./data/eval/data.csv)
    Chicago Taxi Schema  (./schema.pbtxt)
      produced by run "infer_schema_train" (COMPLETED) from:
        Chicago Taxi dataset [train]  (./data/train/data.csv)
```

**Everything belongs to the experiment.** The original only linked the schema and the first run to the `Demo` experiment context. All five artifacts and both runs are linked now, so the context alone lists everything in the experiment.

**Smaller fixes.** The original imported `urllib` but called `urllib.request`, which only worked because TensorFlow happens to import it first; it now imports `urllib.request` directly. The dataset download is skipped when `data/` is already there, as it is in this repo. The original picked the schema's producing run by list position (`schema_events[0]`); with two runs the schema now has two events, so the lookup picks the `DECLARED_OUTPUT` event by type instead.

## Running it

Recent TFDV releases only publish Linux x86_64 packages, so the notebook runs in Docker:

```bash
docker build -t mlmd-lab .
docker run --rm -v "$PWD":/lab mlmd-lab
```

This runs every cell and saves the outputs back into `MLMD_Lab1.ipynb`, along with `schema.pbtxt`, `train_stats.pbtxt`, `eval_anomalies.pbtxt` and `mlmd.sqlite`. It takes under a minute once the image is built. Open the notebook in Jupyter or VS Code to read the results.

On Apple Silicon the container runs under x86 emulation, where a Jupyter kernel starts but never answers, so `run_notebook.py` runs the cells in an in-process IPython shell instead. On a Linux x86_64 machine with Python 3.10, you can instead `pip install -r requirements.txt notebook` and run the notebook in Jupyter as usual (I have only tested the Docker route).

## Files

| Path | What it is |
|---|---|
| `MLMD_Lab1.ipynb` | The lab notebook, with outputs |
| `data/` | Chicago Taxi train, eval and serving splits (CSV) |
| `schema.pbtxt` | Schema TFDV inferred from the training split |
| `train_stats.pbtxt` | Statistics TFDV computed for the training split |
| `eval_anomalies.pbtxt` | Anomalies found when validating the eval split against the schema |
| `run_notebook.py` | Runs the notebook's cells without a Jupyter kernel and saves the outputs |
| `Dockerfile`, `requirements.txt` | The environment: TFDV 1.15.1, ML Metadata 1.15.0, Python 3.10 |
| `img/mlmd_overview.png` | The MLMD data model diagram from the original lab |
