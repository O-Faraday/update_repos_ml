"""Fixtures of the tests written by dbx_modernizer (step 7a, decision 032). Do not edit by hand.

``load_code(path, widgets=None)`` reads a file or notebook of the project and returns its functions,
classes, imports and plain constants, without running its top-level statements: no Spark job, no
model call, no write. ``dbutils.widgets.get`` returns ``widgets``; a library missing here is a stub
whose decorators keep the function. ``spark`` is a Spark session, or the test is skipped. The tests
have no network.
"""

import ast
import socket
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


class Stub(types.ModuleType):
    """Stands for a library or object the tests do not have."""

    def __init__(self, name="stub"):
        super().__init__(name)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub(f"{self.__name__}.{name}")

    def __call__(self, *args, **kwargs):
        if len(args) == 1 and not kwargs and callable(args[0]) and not isinstance(args[0], Stub):
            return args[0]  # a decorator keeps the function
        return Stub(f"{self.__name__}()")

    def __iter__(self):
        return iter(())

    def __mro_entries__(self, bases):
        return (object,)


class _Widgets:
    def __init__(self, values):
        self.values = dict(values or {})

    def get(self, name):
        return self.values.get(name, "")

    def getArgument(self, name, default=""):
        return self.values.get(name, default)

    def text(self, name, default="", label=None):
        self.values.setdefault(name, default)

    def dropdown(self, name, default="", choices=None, label=None):
        self.values.setdefault(name, default)

    combobox = multiselect = dropdown

    def removeAll(self):
        pass


class _DBUtils:
    def __init__(self, widgets):
        self.widgets = _Widgets(widgets)
        self.secrets = Stub("dbutils.secrets")
        self.fs = Stub("dbutils.fs")
        self.notebook = Stub("dbutils.notebook")


def _python(text):
    return "\n".join("" if line.lstrip().startswith(("%", "!")) else line for line in text.splitlines())


def _plain(node):
    """An expression without a call, but dbutils.widgets.get (lambdas are not run)."""
    todo = [node]
    while todo:
        n = todo.pop()
        if isinstance(n, ast.Lambda):
            continue
        if isinstance(n, ast.Call):
            f = n.func
            if not (isinstance(f, ast.Attribute) and f.attr in ("get", "getArgument")
                    and isinstance(f.value, ast.Attribute) and f.value.attr == "widgets"):
                return False
        todo.extend(ast.iter_child_nodes(n))
    return True


def _import(node, ns):
    try:
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<import>", "exec"), ns)
    except Exception:
        if isinstance(node, ast.Import):
            for a in node.names:
                ns[a.asname or a.name.split(".")[0]] = Stub(a.name)
        else:
            for a in node.names:
                ns[a.asname or a.name] = Stub(f"{node.module}.{a.name}")


def load(path, widgets=None, **names):
    """The definitions of a file of the project (path relative to the project's root)."""
    source = (ROOT / path).read_text(encoding="utf-8")
    ns = {"__name__": "dbxm_loaded", "__file__": str(ROOT / path), "dbutils": _DBUtils(widgets),
          "spark": Stub("spark"), "display": lambda *a, **k: None, **names}
    for node in ast.parse(_python(source)).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            _import(node, ns)
            continue
        plain = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or (
            isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None and _plain(node.value))
        if plain:
            try:
                exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), ns)
            except Exception:
                pass
    return types.SimpleNamespace(**{k: v for k, v in ns.items() if not k.startswith("__")})


@pytest.fixture
def load_code():
    return load


@pytest.fixture(scope="session")
def spark():
    try:
        from pyspark.sql import SparkSession

        return SparkSession.builder.getOrCreate()
    except Exception as exc:
        pytest.skip(f"no Spark session here: {type(exc).__name__}")


_LOCAL = ("127.0.0.1", "localhost", "::1")


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """Only this machine (a local Spark session talks to itself); any other host raises."""
    connect, create = socket.socket.connect, socket.create_connection

    def guarded(address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in _LOCAL:
            raise OSError("tests written by dbx_modernizer have no network")

    def connect_local(self, address):
        guarded(address)
        return connect(self, address)

    def create_local(address, *args, **kwargs):
        guarded(address)
        return create(address, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect_local)
    monkeypatch.setattr(socket, "create_connection", create_local)
