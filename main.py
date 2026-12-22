from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import requests
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi_cache import FastAPICache
from fastapi_cache.backends.inmemory import InMemoryBackend
from fastapi_cache.decorator import cache

from api.auxos import AuxsolClient
from api.auxos.repo.errors import AuxsolError, AuxsolTransientError

cache_ttl = 30


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    FastAPICache.init(InMemoryBackend(), prefix="fastapi-cache")
    yield


app = FastAPI(lifespan=lifespan)


# FastAPI has global error handlers, derived from starlette.
# We use these so that we don't have try/except blocks on every single main.py
# endpoint. A handler also catches subclasses of its error, so the AuxsolError
# one covers AuxsolClientError and AuxsolAuthError for free.
@app.exception_handler(AuxsolTransientError)
async def _transient_error(_: Request, exc: AuxsolTransientError) -> JSONResponse:
    """Retry budget burned out upstream - the caller may try again."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(requests.RequestException)
async def _network_error(_: Request, exc: requests.RequestException) -> JSONResponse:
    """Never got a usable answer at all (timeout/connection)."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(AuxsolError)
async def _upstream_error(_: Request, exc: AuxsolError) -> JSONResponse:
    """Upstream answered but rejected us - 502, this is not a bug of ours."""
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.get("/")
def status():
    """Healthcheck endpoint"""
    return {"status": "healthy"}


@app.get("/api/analytics/")
@cache(expire=cache_ttl)
def get_analytics():
    """
    Endpoint to get latest analytics data for inverter
    """
    with AuxsolClient() as client:
        return {"data": client.analytics.get_analytics()}


@app.get("/api/analytics/inverter")
@cache(expire=cache_ttl)
def get_inverter_report():
    """
    Endpoint to get latest analytics report on inverter
    """
    with AuxsolClient() as client:
        return {"data": client.analytics.get_inverter_report()}


@app.get("/api/archive/inverter")
@cache(expire=cache_ttl)
def get_archive_inverter():
    """
    Endpoint to get inverter health based on its last communication time
    """
    with AuxsolClient() as client:
        return {"data": client.archive.get_inverter_health()}


@app.get("/api/inverter")
@cache(expire=cache_ttl)
def get_inverter():
    """
    Endpoint to get latest info on inverter
    """
    with AuxsolClient() as client:
        return {"data": client.inverters.get_inverter()}


@app.get("/api/inverter/detail")
@cache(expire=cache_ttl)
def get_inverter_details():
    """
    Endpoint to get latest details on inverter
    """
    with AuxsolClient() as client:
        return {"data": client.inverters.get_inverter_details()}


@app.get("/api/battery")
@cache(expire=cache_ttl)
def get_battery():
    """
    Endpoint to get latest info on batteries connected to inverter
    """
    with AuxsolClient() as client:
        return {"data": client.batteries.get_battery_details()}


@app.get("/api/inverter/battery-reserve-soc")
def get_battery_reserve_soc():
    """
    Endpoint to read the current battery reserve SOC

    Uncached: read issued right after a write must not serve
    the pre-write value for the cache TTL.
    """
    with AuxsolClient() as client:
        return {"data": client.inverters.get_battery_reserve_soc()}


@app.post("/api/inverter/set-battery-reserve-soc")
def set_battery_reserve_soc(body: dict | None = Body(default=None)):
    value = (body or {}).get("value")
    if value is None:
        raise HTTPException(400, detail="Missing 'value' field")
    if not isinstance(value, int) or not (10 <= value <= 100):
        raise HTTPException(400, detail="Value must be an integer between 10 and 100")

    with AuxsolClient() as client:
        result = client.inverters.set_battery_reserve_soc(value)
        return {"status": "success", "data": result}
