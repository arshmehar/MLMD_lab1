"""Run a notebook's cells in-process and save the outputs back into it.

Usage: python run_notebook.py MLMD_Lab1.ipynb

The Jupyter kernel never answers under Docker's x86 emulation on Apple Silicon,
so this runs the cells in an in-process IPython shell instead of a kernel.
"""
import sys

import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output

path = sys.argv[1]
nb = nbformat.read(path, as_version=4)
shell = InteractiveShell.instance()
# Keep the last-expression value as a proper result instead of an "Out[n]:" line in stdout
shell.displayhook.write_output_prompt = lambda: None
shell.displayhook.write_format_data = lambda *args, **kwargs: None
count = 0

for cell in nb.cells:
    if cell.cell_type != 'code':
        continue
    count += 1
    with capture_output() as captured:
        result = shell.run_cell(cell.source, store_history=True)

    outputs = []
    if captured.stdout:
        outputs.append(nbformat.v4.new_output('stream', name='stdout', text=captured.stdout))
    for out in captured.outputs:
        outputs.append(nbformat.v4.new_output('display_data', data=out.data, metadata=out.metadata))
    if result.result is not None:
        data, metadata = shell.display_formatter.format(result.result)
        outputs.append(nbformat.v4.new_output('execute_result', data=data, metadata=metadata, execution_count=count))
    cell.outputs = outputs
    cell.execution_count = count

    if not result.success:
        nbformat.write(nb, path)
        sys.exit(f'Cell {count} failed:\n{cell.source}\n{result.error_in_exec or result.error_before_exec}')

nbformat.write(nb, path)
print(f'Ran {count} code cells, outputs saved to {path}')
