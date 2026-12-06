import click
from click.types import StringParamType

def test_string_param_type_strict_init():
    t = StringParamType(strict=True)
    assert t.strict is True
    t2 = StringParamType(strict=False)
    assert t2.strict is False

def test_string_param_type_strict_invalid_bytes():
    t = StringParamType(strict=True)
    try:
        t.convert(b"\xff\xfe\xfa", None, None)
    except click.BadParameter:
        pass
    else:
        raise AssertionError("Expected BadParameter for un-decodable bytes with strict=True")

def test_string_param_type_strict_empty_string():
    t = StringParamType(strict=True)
    try:
        t.convert("", None, None)
    except click.BadParameter:
        pass
    else:
        raise AssertionError("Expected BadParameter for empty string with strict=True")
