# sample-mcp

Minimal [FastMCP](https://gofastmcp.com/) server managed with `uv`.

## Requirements

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)
- Docker (optional)

## Run locally (uv)

```bash
uv sync
uv run python app.py
```

The app uses MCP Streamable HTTP and listens on `0.0.0.0:8080` by default. Its
MCP endpoint is `/mcp`.

## Tools

- `hello`: returns a greeting.
- `add`: adds two numbers.
- `think`: waits for the requested non-negative number of seconds.
- `thinkWithProgress`: waits while streaming percentage updates as MCP
  `notifications/progress` events when the client requests progress.

Health check:

```bash
curl -sS http://127.0.0.1:8080/health
```

## Docker

Build image:

```bash
docker build -t sample-mcp .
```

Run container:

```bash
docker run --rm -p 8080:8080 sample-mcp
```

Pushes to `main` publish multi-architecture images to
`ghcr.io/<owner>/<repository>` with `latest`, `main`, and commit SHA tags. The
workflow can also be run manually from the Actions tab.

Health check:

```bash
curl -sS http://127.0.0.1:8080/health
```
