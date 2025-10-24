from .db.mysql import MySQL
from .db.sqlite import SQLite

__all__ = ['SQLite', 'MySQL']

from importlib.util import find_spec as _find_module

if _find_module('psycopg'):
    from .db.postgresql import PostgreSQL
    __all__.append('PostgreSQL')

def _keep_only__all__():
    _globals = globals()
    keep = set(__all__).union(k for k in _globals if k.startswith('__'))
    for k in set(_globals).difference(keep): del _globals[k]
_keep_only__all__()
