"""The locked stack is importable at the pinned versions."""


def test_stack_imports():
    import dbt.version
    import implicit
    import numpy
    import pandas
    import sklearn

    assert sklearn.__version__ == "1.9.1"
    assert dbt.version.__version__ == "1.11.17"
    assert numpy.__version__.startswith("2.5.")
    assert pandas.__version__.startswith("3.1.")
    assert implicit.__version__ == "0.7.3"
