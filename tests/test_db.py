from cashea_reco.db import connection_kwargs


def test_connection_kwargs_reads_postgres_env():
    env = {
        "POSTGRES_HOST": "db",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "cashea",
        "POSTGRES_USER": "u",
        "POSTGRES_PASSWORD": "p",
    }
    assert connection_kwargs(env) == {
        "host": "db",
        "port": 5432,
        "dbname": "cashea",
        "user": "u",
        "password": "p",
    }
