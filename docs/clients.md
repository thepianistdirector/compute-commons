# One analysis, four ways in

All interfaces call `compute_commons.pool.operate(name, data)`. The local server and MCP adapter expose simulation only. Neither reads paths supplied by clients, saves a proposal, joins a device nor authorizes a job. A local user chooses files at the CLI.

| Operation | JSON input |
|---|---|
| `capacity.inspect`, `job.simulate`, `allocation.propose` | The [school/v1 example](../examples/school.json) |
| `assistant.suggest` | `request`, selected names in `include`, `history` and `goal` from [the advisor](advisor.md) |
| `brief.export` | `request` and `include` |
| `advice.preview` | The same pair plus a returned [proposal](exchange.md) |
| `loan.replay` | The `trial` in the [withdrawal example](withdrawal.md) |
| `regional.drill` | The [monthly shortage trace](shortage.md) |
| `loan.verify` | The full output of `uv run python examples/revoke.py` |

## Local HTTP

From the repository root run `uv run python -m compute_commons.pool.transport http`. Use the printed loopback port in a second terminal.

```sh
curl --json @examples/school.json "http://127.0.0.1:$PORT/v1/allocation.propose"
uv run python -m compute_commons.pool allocation.propose examples/school.json
```

Use only a trusted local machine. Stop with Ctrl+C. The server accepts loopback requests without authentication. Do not expose it on a public interface or forward its port. Use synthetic data. Each incoming HTTP body or MCP line is limited to 256 KiB excluding the line ending. HTTP and MCP accept up to 256 tiles for `loan.replay` so that the original trial and both ledgers fit in a compact JSON `loan.verify` request. For larger trials use Python or the file CLI for both operations.

## MCP without a hosted service

Run `uv run python -m compute_commons.pool.transport mcp` as a local stdio process from the checkout. A compatible client initializes, sends the initialized notification, lists tools and calls the operation with a single `data` argument containing the same JSON object. Results are JSON in a text content block. For a repeatable client example run `uv run pytest tests/test_transports.py`.

Codex, Claude Code, Antigravity and T3 Code are prospective clients where local stdio is supported. The tests exercise protocol messages directly. No named client integration or provider sign-in is certified. Keep each client's permitted sign-in local. An embedded or hosted client needs its own supported provider route and explicit consent for any remote inference or charge. These adapters provide no such route, fallback or account relay. For disconnected work use the [selective export](exchange.md).
