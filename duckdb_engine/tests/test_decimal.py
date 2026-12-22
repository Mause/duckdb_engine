from decimal import Decimal

from sqlalchemy import Column, Integer, MetaData, Numeric, Table, select, text
from sqlalchemy.engine import Engine


def test_numeric_round_trips_without_float(engine: Engine) -> None:
    """Test for https://github.com/Mause/duckdb_engine/issues/1411"""
    assert engine.dialect.supports_native_decimal

    # more significant digits than a float can hold
    value = Decimal("12345678901234567.89")
    table = Table(
        "decimal_test",
        MetaData(),
        Column("id", Integer, primary_key=True, autoincrement=False),
        Column("n", Numeric(20, 2)),
    )

    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE decimal_test (id INTEGER PRIMARY KEY, n DECIMAL(20, 2))")
        )
        conn.execute(table.insert(), [{"id": 1, "n": value}])

        # written exactly
        stored = conn.execute(text("SELECT CAST(n AS VARCHAR) FROM decimal_test"))
        assert stored.scalar() == "12345678901234567.89"

        # read back exactly
        assert conn.execute(select(table.c.n)).scalar() == value

        # compared exactly: a value one hundredth higher must not match
        close_but_different = Decimal("12345678901234567.90")
        found = conn.execute(select(table.c.id).where(table.c.n == close_but_different))
        assert found.first() is None
