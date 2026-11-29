"""An Apache Pinot dialect for sqlglot.

Installing the package registers the dialect under the name ``pinot``::

    import sqlglot
    sqlglot.transpile("SELECT STDDEV(x) FROM t", read="postgres", write="pinot")
"""

from sqlglot_pinot.dialect import Pinot

__all__ = ["Pinot"]
__version__ = "0.1.0"
