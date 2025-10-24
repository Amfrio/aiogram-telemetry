from __future__ import annotations

import asyncio
import os
import sys
import types
from typing import Any, AsyncIterator, Dict, List, Tuple

import pytest

try:
    from fakeredis.aioredis import FakeRedis
except ImportError:  # pragma: no cover - lightweight fallback for offline tests
    class _Pipeline:
        def __init__(self, client: "FakeRedis") -> None:
            self._client = client
            self._ops: list[tuple[str, tuple[object, ...]]] = []

        def hincrby(self, key: str, field: str, amount: int) -> "_Pipeline":
            self._ops.append(("hincrby", (key, field, amount)))
            return self

        def expire(self, key: str, seconds: int) -> "_Pipeline":
            self._ops.append(("expire", (key, seconds)))
            return self

        async def execute(self) -> None:
            for name, args in self._ops:
                if name == "hincrby":
                    self._client._hincrby(*args)  # type: ignore[arg-type]
                elif name == "expire":
                    self._client._expire(*args)  # type: ignore[arg-type]
            self._ops.clear()

    class FakeRedis:  # type: ignore[override]
        def __init__(self, decode_responses: bool = True) -> None:
            self.decode_responses = decode_responses
            self._store: dict[str, dict[str, int]] = {}
            self._ttls: dict[str, int] = {}

        def pipeline(self) -> _Pipeline:
            return _Pipeline(self)

        def _hincrby(self, key: str, field: str, amount: int) -> None:
            bucket = self._store.setdefault(key, {})
            bucket[field] = bucket.get(field, 0) + amount

        def _expire(self, key: str, seconds: int) -> None:
            self._ttls[key] = seconds

        async def hgetall(self, key: str) -> dict[str, str]:
            return {k: str(v) for k, v in self._store.get(key, {}).items()}

        async def hget(self, key: str, field: str) -> str | None:
            if field in self._store.get(key, {}):
                return str(self._store[key][field])
            return None

        async def ttl(self, key: str) -> int:
            return self._ttls.get(key, -1)

        async def keys(self, pattern: str) -> list[str]:
            if pattern == "*":
                return list(self._store.keys())
            return []

        async def flushdb(self) -> None:
            self._store.clear()
            self._ttls.clear()

        async def close(self) -> None:  # pragma: no cover - compatibility shim
            return None

        async def wait_closed(self) -> None:  # pragma: no cover - compatibility shim
            return None

if "redis" not in sys.modules:  # pragma: no cover - testing stub
    redis_stub = types.ModuleType("redis")
    redis_asyncio = types.ModuleType("redis.asyncio")

    def _from_url(*_: object, **kwargs: object) -> FakeRedis:
        decode = bool(kwargs.get("decode_responses", True))
        return FakeRedis(decode_responses=decode)

    redis_asyncio.from_url = _from_url  # type: ignore[attr-defined]
    redis_asyncio.Redis = FakeRedis  # type: ignore[attr-defined]
    sys.modules["redis"] = redis_stub
    sys.modules["redis.asyncio"] = redis_asyncio

if "prometheus_client" not in sys.modules:  # pragma: no cover - testing stub
    prom_stub = types.ModuleType("prometheus_client")

    class _Registry:
        def __init__(self) -> None:
            self._metrics: Dict[str, Any] = {}

        def register(self, metric: Any) -> None:
            self._metrics[metric.name] = metric

        def get_sample_value(self, sample: str, labels: Dict[str, str]) -> float | None:
            if sample.endswith("_count"):
                base = sample[: -len("_count")]
                metric = self._metrics.get(base)
                if metric is not None:
                    return metric.get_count(labels)
                return None
            if sample.endswith("_total"):
                base = sample[: -len("_total")]
            else:
                base = sample
            metric = self._metrics.get(base)
            if metric is None:
                return None
            return metric.get_value(sample, labels)

        def samples(self) -> List[str]:
            lines: List[str] = []
            for metric in self._metrics.values():
                lines.extend(metric.render())
            return lines

    REGISTRY = _Registry()

    class _Metric:
        def __init__(self, name: str, documentation: str, labelnames: Tuple[str, ...]) -> None:
            self.name = name
            self.documentation = documentation
            self.labelnames = labelnames
            self._values: Dict[Tuple[str, ...], float] = {}
            REGISTRY.register(self)

        def labels(self, **labels: str) -> Tuple[str, ...]:
            label_values = tuple(labels[name] for name in self.labelnames)
            self._values.setdefault(label_values, 0.0)
            return label_values

        def get_value(self, sample: str, labels: Dict[str, str]) -> float:
            key = tuple(labels[name] for name in self.labelnames)
            return self._values.get(key, 0.0)

        def get_count(self, labels: Dict[str, str]) -> float:
            return self.get_value(self.name, labels)

        def render(self) -> List[str]:
            lines = [f"# HELP {self.name} {self.documentation}", f"# TYPE {self.name} {self._type}"]
            for label_values, value in self._values.items():
                label_pairs = [f"{name}=\"{val}\"" for name, val in zip(self.labelnames, label_values)]
                label_str = "{" + ",".join(label_pairs) + "}" if label_pairs else ""
                lines.append(f"{self.name}{label_str} {value}")
            return lines

    class CounterChild:
        def __init__(self, metric: "Counter", label_values: Tuple[str, ...]) -> None:
            self._metric = metric
            self._label_values = label_values

        def inc(self, amount: float = 1.0) -> None:
            metric = self._metric
            key = self._label_values
            metric._values[key] = metric._values.get(key, 0.0) + amount

    class Counter(_Metric):
        _type = "counter"

        def labels(self, **labels: str) -> CounterChild:
            values = super().labels(**labels)
            return CounterChild(self, values)

    class HistogramChild:
        def __init__(self, metric: "Histogram", label_values: Tuple[str, ...]) -> None:
            self._metric = metric
            self._label_values = label_values

        def observe(self, value: float) -> None:
            metric = self._metric
            key_local = self._label_values
            metric._counts[key_local] = metric._counts.get(key_local, 0.0) + 1.0
            metric._values[key_local] = metric._values.get(key_local, 0.0) + value

    class Histogram(_Metric):
        _type = "histogram"

        def __init__(self, name: str, documentation: str, labelnames: Tuple[str, ...], buckets: List[float]):
            super().__init__(name, documentation, labelnames)
            self._counts: Dict[Tuple[str, ...], float] = {}
            self._buckets = buckets

        def labels(self, **labels: str) -> HistogramChild:
            values = super().labels(**labels)
            key = values
            self._counts.setdefault(key, 0.0)
            return HistogramChild(self, values)

        def get_count(self, labels: Dict[str, str]) -> float:
            key = tuple(labels[name] for name in self.labelnames)
            return self._counts.get(key, 0.0)

        def render(self) -> List[str]:
            lines = super().render()
            for key, count in self._counts.items():
                label_pairs = [f"{name}=\"{val}\"" for name, val in zip(self.labelnames, key)]
                label_str = "{" + ",".join(label_pairs) + "}" if label_pairs else ""
                lines.append(f"{self.name}_count{label_str} {count}")
            return lines

    def generate_latest() -> bytes:
        return "\n".join(REGISTRY.samples()).encode()

    CONTENT_TYPE_LATEST = "text/plain; version=0.0.4"

    prom_stub.Counter = Counter  # type: ignore[attr-defined]
    prom_stub.Histogram = Histogram  # type: ignore[attr-defined]
    prom_stub.REGISTRY = REGISTRY  # type: ignore[attr-defined]
    prom_stub.generate_latest = generate_latest  # type: ignore[attr-defined]
    prom_stub.CONTENT_TYPE_LATEST = CONTENT_TYPE_LATEST  # type: ignore[attr-defined]
    sys.modules["prometheus_client"] = prom_stub

if "aiohttp" not in sys.modules:  # pragma: no cover - testing stub
    from urllib.parse import urlparse
    import socket

    aiohttp_stub = types.ModuleType("aiohttp")
    web_stub = types.ModuleType("aiohttp.web")

    class Response:
        def __init__(self, *, body: bytes, content_type: str) -> None:
            self.body = body
            self.content_type = content_type

    class _Router:
        def __init__(self) -> None:
            self._routes: Dict[Tuple[str, str], Any] = {}

        def add_get(self, path: str, handler: Any) -> None:
            self._routes[("GET", path)] = handler

        def resolve(self, method: str, path: str) -> Any:
            return self._routes[(method, path)]

    class Application:
        def __init__(self) -> None:
            self.router = _Router()

    class AppRunner:
        def __init__(self, app: Application) -> None:
            self.app = app
            self._server: asyncio.AbstractServer | None = None

        async def setup(self) -> None:
            return None

        async def cleanup(self) -> None:
            if self._server is not None:
                self._server.close()
                await self._server.wait_closed()

    class TCPSite:
        def __init__(self, runner: AppRunner, host: str, port: int) -> None:
            self.runner = runner
            self.host = host
            self.port = port

        async def start(self) -> None:
            async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
                request_line = await reader.readline()
                method, path, _ = request_line.decode().split()
                while True:
                    line = await reader.readline()
                    if line in (b"\r\n", b""):
                        break
                handler_fn = self.runner.app.router.resolve(method, path)
                response = await handler_fn(None)
                body = response.body
                headers = (
                    f"HTTP/1.1 200 OK\r\nContent-Type: {response.content_type}\r\n"
                    f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n"
                )
                writer.write(headers.encode() + body)
                await writer.drain()
                writer.close()
                try:
                    await writer.wait_closed()
                except ConnectionResetError:  # pragma: no cover - client closed early
                    pass

            server = await asyncio.start_server(handler, self.host, self.port)
            sockets = server.sockets or []
            if self.port == 0 and sockets:
                self.port = sockets[0].getsockname()[1]
            self.runner._server = server

    class _ResponseContext:
        def __init__(self, url: str) -> None:
            self._url = url
            self.status = 0
            self._body = b""

        async def __aenter__(self) -> "_ResponseContext":
            parsed = urlparse(self._url)
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            reader, writer = await asyncio.open_connection(parsed.hostname or "localhost", port)
            path = parsed.path or "/"
            request = (
                f"GET {path} HTTP/1.1\r\nHost: {parsed.hostname}\r\nConnection: close\r\n\r\n"
            )
            writer.write(request.encode())
            await writer.drain()
            raw = await reader.read()
            writer.close()
            try:
                await writer.wait_closed()
            except ConnectionResetError:  # pragma: no cover
                pass
            header, body = raw.split(b"\r\n\r\n", 1)
            status_line = header.splitlines()[0].decode()
            self.status = int(status_line.split()[1])
            self._body = body
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def text(self) -> str:
            return self._body.decode()

    class ClientSession:
        async def __aenter__(self) -> "ClientSession":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        def get(self, url: str) -> _ResponseContext:
            return _ResponseContext(url)

    web_stub.Application = Application  # type: ignore[attr-defined]
    web_stub.AppRunner = AppRunner  # type: ignore[attr-defined]
    web_stub.TCPSite = TCPSite  # type: ignore[attr-defined]
    web_stub.Response = Response  # type: ignore[attr-defined]

    aiohttp_stub.ClientSession = ClientSession  # type: ignore[attr-defined]
    aiohttp_stub.web = web_stub  # type: ignore[attr-defined]

    test_utils_stub = types.ModuleType("aiohttp.test_utils")

    def unused_port() -> int:
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        return port

    test_utils_stub.unused_port = unused_port  # type: ignore[attr-defined]

    sys.modules["aiohttp"] = aiohttp_stub
    sys.modules["aiohttp.web"] = web_stub
    sys.modules["aiohttp.test_utils"] = test_utils_stub

if "aiogram" not in sys.modules:  # pragma: no cover - testing stub
    aiogram_stub = types.ModuleType("aiogram")

    class BaseMiddleware:  # type: ignore[too-many-ancestors]
        async def __call__(self, handler, event, data):  # pragma: no cover - shim
            return await handler(event, data)

    class _MiddlewareManager:
        def __init__(self) -> None:
            self.applied: list[object] = []

        def middleware(self, middleware: object) -> None:
            self.applied.append(middleware)

    class Dispatcher:  # pragma: no cover - shim
        def __init__(self) -> None:
            self.update = _MiddlewareManager()
            self.message = _MiddlewareManager()
            self.callback_query = _MiddlewareManager()
            self.inline_query = _MiddlewareManager()

    aiogram_stub.BaseMiddleware = BaseMiddleware
    aiogram_stub.Dispatcher = Dispatcher
    sys.modules["aiogram"] = aiogram_stub

if "pydantic" not in sys.modules:  # pragma: no cover - testing stub
    pydantic_stub = types.ModuleType("pydantic")

    def field_validator(field: str):
        def decorator(func):
            target = getattr(func, "__func__", func)
            setattr(target, "_validator_target", field)
            return func

        return decorator

    pydantic_stub.field_validator = field_validator  # type: ignore[attr-defined]
    sys.modules["pydantic"] = pydantic_stub

if "pydantic_settings" not in sys.modules:  # pragma: no cover - testing stub
    pydantic_settings_stub = types.ModuleType("pydantic_settings")

    class BaseSettings:
        model_config: Dict[str, Any] = {"env_prefix": "", "extra": "ignore"}

        def __init__(self, **data: Any) -> None:
            prefix = str(getattr(self, "model_config", {}).get("env_prefix", ""))
            validators = self._collect_validators()
            annotations = getattr(self.__class__, "__annotations__", {})
            for field in annotations:
                if field.startswith("_"):
                    continue
                env_name = f"{prefix}{field}".upper()
                default = getattr(self.__class__, field)
                if field in data:
                    value = data[field]
                elif env_name in os.environ:
                    value = self._coerce(os.environ[env_name], default)
                else:
                    value = default
                for validator, is_classmethod in validators.get(field, []):
                    if is_classmethod:
                        value = validator(self.__class__, value)
                    else:
                        value = validator(self, value)
                setattr(self, field, value)

        @classmethod
        def _collect_validators(
            cls,
        ) -> Dict[str, List[Tuple[Any, bool]]]:
            validators: Dict[str, List[Tuple[Any, bool]]] = {}
            for attr_name, attr in cls.__dict__.items():
                func = None
                is_classmethod = False
                if isinstance(attr, classmethod):
                    func = attr.__func__
                    is_classmethod = True
                elif callable(attr):
                    func = attr
                if func is not None and hasattr(func, "_validator_target"):
                    target = getattr(func, "_validator_target")
                    validators.setdefault(target, []).append((func, is_classmethod))
            return validators

        @staticmethod
        def _coerce(value: str, default: Any) -> Any:
            if isinstance(default, bool):
                return value.lower() in {"1", "true", "yes", "on"}
            if isinstance(default, int):
                return int(value)
            if isinstance(default, float):
                return float(value)
            if default is None:
                return value
            return value

    pydantic_settings_stub.BaseSettings = BaseSettings  # type: ignore[attr-defined]
    sys.modules["pydantic_settings"] = pydantic_settings_stub


@pytest.fixture(scope="session")
def event_loop() -> AsyncIterator[asyncio.AbstractEventLoop]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture()
def redis_client(event_loop: asyncio.AbstractEventLoop) -> AsyncIterator["FakeRedis"]:
    client = FakeRedis(decode_responses=True)
    event_loop.run_until_complete(client.flushdb())
    try:
        yield client
    finally:
        event_loop.run_until_complete(client.flushdb())
        close = getattr(client, "close", None)
        if callable(close):
            result = close()
            if asyncio.iscoroutine(result):
                event_loop.run_until_complete(result)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "asyncio: mark test to run in asyncio event loop")


def pytest_pyfunc_call(pyfuncitem: pytest.Function) -> bool | None:
    test_function = pyfuncitem.obj
    if asyncio.iscoroutinefunction(test_function):
        loop = pyfuncitem.funcargs.get("event_loop")
        import inspect

        signature = inspect.signature(test_function)
        call_kwargs = {
            name: value
            for name, value in pyfuncitem.funcargs.items()
            if name in signature.parameters
        }
        if loop is None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(test_function(**call_kwargs))
            finally:
                loop.close()
                asyncio.set_event_loop(None)
        else:
            loop.run_until_complete(test_function(**call_kwargs))
        return True
    return None
