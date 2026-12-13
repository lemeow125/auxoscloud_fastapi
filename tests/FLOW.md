# Test flow — end to end

Everything is real code except the two patches marked **[PATCHED]**.

---

## Phase 0 — pytest boots

```text
$ uv run pytest -q
  │
  ├─ discovers tests/
  ├─ imports tests/conftest.py → registers fixtures: fake_env, mock_http
  └─ imports tests/test_*.py   → registers test functions
```

---

## Phase 1 — pytest builds the fixtures for one test

```text
def test_happy_path(fake_env, mock_http):
                     ▲          ▲
                     │          └─ pytest sees the name, finds fixture, calls it
                     └──────────── (left-to-right, in signature order)
```

### 1a. `fake_env` (conftest.py)

```text
fake_env(monkeypatch)
  ├─ Faker.seed(0)                          # deterministic values
  ├─ def getenv(name, default):
  │     field = name.removeprefix("BACKEND_")
  │     info  = ConfigModel.model_fields.get(field)
  │     return default if info is None else generate_faker_data(field, info)
  │
  └─ monkeypatch.setattr("config.os.getenv", getenv)   ◄── [PATCHED] os.getenv
     return getenv                            # return value unused; side effect is the point
```

```text
generate_faker_data(field, info)   (tests/fakes/config.py)
  ├─ AUXSOL_BASE_URL          → "https://eu.auxsolcloud.com/auxsol-api"
  ├─ AUXSOL_INVERTER_SN       → fake.random_letters()   (seeded)
  ├─ SESSION                  → requests.Session()      ← a REAL Session
  └─ everything else          → fake by type
```

### 1b. `mock_http` (conftest.py)

```text
mock_http()
  ├─ m = responses.RequestsMock(assert_all_requests_are_fired=False)
  ├─ with m as mock:                 # __enter__
  │     └─ start()
  │          └─ patch requests.adapters.HTTPAdapter.send ◄── [PATCHED] transport
  ├─ yield mock  ────────────────────┐   (fixture PAUSES here)
  │                                  │
  │                                  │   test body runs below
  │                                  │
  │   (after test) resume ───────────┘
  └─ __exit__ → stop()  → unpatch HTTPAdapter.send   ◄── [PATCH OFF]
             → reset() → clear registered routes
```

---

## Phase 2 — ARRANGE: register fake routes

```text
wire_routes(mock_http, ...)     # was _wire
  │
  ├─ url_matcher(Endpoint.LOGIN)
  │     "/auth/login" → re.compile(".*/auth/login.*")
  │
  ├─ ok({"access_token": "fake-token"})
  │     → {"code": "AWX-0000", "data": {"access_token": "fake-token"}}
  │
  ├─ mock_http.add(POST, <regex>, json=<envelope>)
  │     └─ stores (method, matcher, response) in the registry
  │
  ├─ mock_http.add(GET, url_matcher(PARAMETER_METADATA), json=ok(groups))
  ├─ mock_http.add(GET, url_matcher(INVERTER_BY_SN),     json=ok({"timeZone": "+08:00"}))
  └─ mock_http.add(PUT, url_matcher(PARAMETER_SEND),     json=ok(...))
        or mock_http.add_callback(PUT, ..., callback=send)   # flaky/rejected
```

At this point the "fake server" has routes but has served nothing yet.

---

## Phase 3 — BUILD the client (config + login)

```text
with AuxsolClient() as client:
  │
  ├─ __init__
  │    CONFIG = Config().get_config()
  │      │
  │      ├─ Config.__init__
  │      │    load_dotenv(find_dotenv())
  │      │    for each field in ConfigModel.model_fields:
  │      │        os.getenv("BACKEND_<FIELD>", default)   ◄── [PATCHED] fake_env
  │      │            └─ strips BACKEND_ → generate_faker_data(...)
  │      │        setattr(self, <FIELD>, value)
  │      │
  │      └─ ConfigModel(**self.__dict__)        # pydantic validates
  │           ├─ SESSION = real requests.Session()
  │           └─ set_session_headers()          # User-Agent, Origin, etc.
  │
  └─ __enter__
       ├─ auth = Auth(CONFIG)
       ├─ auth.login() ────────────────────────────┐
       ├─ analytics = Analytics(CONFIG)            │
       ├─ archive   = Archive(CONFIG)              │
       ├─ inverters = Inverter(CONFIG)             │
       ├─ batteries = Battery(CONFIG)              │
       └─ return self                              │
                                                   ▼
                            ┌──────────────────────────────────────┐
                            │ Auth.login()                          │
                            │   _request("POST", Endpoint.LOGIN,…)  │
                            │     path = "/auth/login"              │
                            │     url  = BASE + path                │
                            │     CONFIG.SESSION.request(...)       │
                            │        └─ requests prepares request   │
                            │           └─ HTTPAdapter.send         │
                            │              ◄── [PATCHED] responses  │
                            │                 ├─ finds matching route│
                            │                 ├─ records in .calls  │
                            │                 └─ returns canned rsp │
                            │   _unwrap(rsp)                        │
                            │     code == "AWX-0000"? → body        │
                            │   token = body.data.access_token      │
                            │   SESSION.headers["Authorization"]=…  │
                            └──────────────────────────────────────┘
```

---

## Phase 4 — ACT: the operation under test

```text
client.inverters.set_battery_reserve_soc(35)      # @retry(10)
  │
  ├─ _get_parameter_metadata("Battery Reserve SOC", parent_id="500")
  │    ├─ _request("GET", PARAMETER_METADATA, params={sn,paramType,parentId})
  │    │    └─ SESSION.request → HTTPAdapter.send ◄── [PATCHED] → canned groups
  │    ├─ _unwrap(rsp) → body
  │    └─ scan groups → return param dict
  │
  ├─ get_inverter_timezone()
  │    ├─ _request("GET", INVERTER_BY_SN, {"sn": SN})
  │    │    └─ HTTPAdapter.send ◄── [PATCHED] → {"timeZone": "+08:00"}
  │    ├─ _unwrap
  │    └─ _parse_timezone("+08:00") → tzinfo
  │
  ├─ build payload:
  │    {sn, batchNo: uuid4, sendType: "set",
  │     parameterDataNew: [{...param, dataItemValue: "35",
  │                         paramLastTime: _format_api_datetime(now(tz))}]}
  │
  └─ _request("PUT", PARAMETER_SEND, json=payload)
       └─ HTTPAdapter.send ◄── [PATCHED]
            ├─ normal: canned {"code":"AWX-0000","data":{"ok":true}}
            └─ flaky/rejected: callback runs
                 ├─ returns Exception → raised → tenacity retries (loop back)
                 └─ returns (status, headers, body) → Response built
```

`get_battery_reserve_soc()` is the same minus timezone + PUT; it only reads
`PARAMETER_METADATA` and picks `dataItemValue` → `defaultValue`.

Every intercepted call appends one entry to `mock_http.calls`:

```text
mock_http.calls = [
  Call(request=PreparedRequest(method="POST", url=".../auth/login",
                               body='{"account":...}'), response=...),
  Call(request=PreparedRequest(method="GET",  url=".../queryParameterDataMeun?sn=..&paramType=readset", ...)),
  Call(request=PreparedRequest(method="GET",  url=".../findInverterBySnForView/<SN>", ...)),
  Call(request=PreparedRequest(method="PUT",  url=".../parameterSendV1",
                               body='{"sn":...,"sendType":"set",...}'), ...),
]
```

---

## Phase 5 — ASSERT: read the logbook

```text
calls_of(mock_http, "PUT")   → [c for c in calls if c.request.method == "PUT"]
json_body(puts[0])           → json.loads(call.request.body)        # sent payload
query(gets[0])               → parse_qsl(urlsplit(call.request.url).query)
```

No new requests are made here — these only read `mock_http.calls`.

---

## Phase 6 — TEARDOWN (reverse order)

```text
1. with AuxsolClient() exits → __exit__ → CONFIG.SESSION.close()
2. mock_http resumes after yield → __exit__
      → stop()  → unpatch HTTPAdapter.send      ◄── [PATCH OFF]
      → reset() → clear registered routes
3. fake_env teardown → monkeypatch undo
      → os.getenv restored                      ◄── [PATCH OFF]
```

---

## REAL vs FAKE

```text
REAL (runs every test)                    FAKE (patched)
─────────────────────────────────────     ──────────────────────────────
Config / pydantic validation              os.getenv          (fake_env)
ConfigModel.set_session_headers           HTTPAdapter.send   (mock_http)
AuxsolClient.__init__ / __enter__/__exit__
Auth.login, token header update
Repo._request (URL building, params)
Repo._unwrap (AWX-0000 envelope check)
Repo._get_parameter_metadata (group scan)
Repo._parse_timezone / _format_api_datetime
Repo._coerce_number
tenacity retries (3x / 10x)
payload construction
```

One thing worth internalizing: **the order of Phases 1a and 1b doesn't matter**,
because nothing touches `os.getenv` or HTTP until `AuxsolClient()` is
constructed in Phase 3 — both patches are already active by then. That's why the
fixtures can be listed in either order.
