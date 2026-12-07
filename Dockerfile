# TFDV only ships Linux x86_64 wheels, so the notebook runs in this container (emulated on Apple Silicon)
FROM --platform=linux/amd64 python:3.10-slim
# pyfarmhash (a TFDV dependency) has no wheel and builds from source
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY requirements.txt .
RUN pip install --no-cache-dir uv && uv pip install --system --no-cache -r requirements.txt
# Jupyter kernels hang under x86 emulation, so the cells run in-process and the outputs are saved into the notebook
CMD ["python", "run_notebook.py", "MLMD_Lab1.ipynb"]
