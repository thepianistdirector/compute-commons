# Review the school run in a browser

From this checkout, run `uv run python -m compute_commons.pool.workbench` and open the printed loopback URL on the same computer. Stop with Ctrl+C. This demo requires the checkout with its sample file. The wheel alone does not include the example. No device joins, jobs or credentials leave the computer. The local HTTP service trusts local users.

1. Compare the single-host baselines against the shared pool. Toggle the GPU withdrawal. Inspect the interrupted tile and the retry. Single-host times assume the original offers.
2. Keep data in the south. Check which slots disappear and change the deadline. Reset the example to restore the five original profiles.
3. Choose the energy objective and try the suggested slots. The advisor uses the declared estimates before the fault. The timeline shows the actual selection under the simulated fault.
4. Save the receipt. Verify it with `uv run python -m compute_commons.pool loan.verify school-run.json` from the directory containing the downloaded file and installed package. With withdrawal disabled you get a plan instead.
5. Save the selected brief. It bundles Markdown, scenario and proposal as three entries in one JSON file. Return only the value of the proposal entry as a JSON file. Try the phone first, then remove it. Preview the diff before applying. A changed set of slots or deadline requires a fresh brief. To compare with the file workflow, reset, uncheck only the data center and load the corrected proposal from the CLI example. Keep the original source and selection identical. Reset discards local changes.

[Local decision rules](advisor.md) · [Selective export without the browser](exchange.md) · [Accounting example](withdrawal.md)

## Check a delayed export

With Python Playwright and Chromium already available, run `PYTHONPATH=src python tests/workbench_browser.py` from the checkout root. The browser holds one export until a new deadline has produced a fresh plan. A late failure must leave the new plan alone. A failure for the current plan must show an error. Retry without resetting and check that the download clears the error. If two exports overlap, only the latest may download a file or show an error. The test uses only the loopback demo and synthetic inputs.
