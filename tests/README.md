# How the tests work

The tests fake **only the edges** and run everything in between for real.

See [`FLOW.md`](./FLOW.md) for a step-by-step end-to-end trace of one test.

## The two seams

| Fixture | File | What it fakes |
|---|---|---|
| `fake_env` | `conftest.py` | `os.getenv`, so the real `Config`/pydantic path runs with seeded values |
| `mock_http` | `conftest.py` | the HTTP transport, via `responses.RequestsMock` |

`mock_http` is a started `responses.RequestsMock`. `responses` patches
`requests.adapters.HTTPAdapter.send`, so the real `Session`, `Repo._request`,
`_unwrap`, and tenacity retries all still run — only the socket is replaced.

## Helpers (`tests/fakes/helpers.py`)

- Builders (setup): `url_matcher()` → matcher for a route; `ok()` → `AWX-0000`
  envelope; `json_response()` → tuple for a `responses` callback.
- Readers (assertions): `calls_of()` → recorded calls by method; `json_body()` →
  parsed request body; `query()` → parsed query string.

`url_matcher()` is **not** a lookup. `Endpoint.X` is already the path;
`url_matcher(Endpoint.X)` turns it into a regex that matches the full URL on the
wire (base URL, `{sn}`, and query included).

## Why not mock repo methods?

Mocking `_get_parameter_metadata` or `get_battery_reserve_soc` moves the seam
*inside* the code under test: it skips `_unwrap`, retry, timezone parsing, and
payload construction. Faking the transport keeps all of that real.

## Running

```powershell
uv run pytest -q
```
