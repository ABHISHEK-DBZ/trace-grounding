import os
import pytest
from click.types import Path
from click.exceptions import BadParameter
from click.core import Context, Command

def test_path_validator_receives_context_and_param(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text("hello")

    received = []

    def validator(ctx, param, value):
        received.append((ctx, param, value))
        return value

    path_type = Path(exists=True, path_validator=validator)
    cmd = Command("test", params=[])
    ctx = Context(cmd)
    param = None

    res = path_type.convert(str(p), param, ctx)
    assert len(received) == 1
    assert received[0][0] is ctx
    assert received[0][1] is param
    assert str(p) in str(res)


def test_path_validator_can_modify_value(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text(
        "hello"
    )

    def validator(ctx, param, value):
        return str(value) + "-modified"

    path_type = Path(exists=True, path_validator=validator)
    res = path_type.convert(str(p), None, None)
    assert res.endswith("-modified")


def test_path_validator_can_raise_bad_parameter(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text("hello")

    def validator(ctx, param, value):
        raise BadParameter("custom validation failed")

    path_type = Path(exists=True, path_validator=validator)
    with pytest.raises(BadParameter, match="custom validation failed"):
        path_type.convert(str(p), None, None)
