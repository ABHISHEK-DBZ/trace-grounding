import pytest
from click.formatting import HelpFormatter

def test_help_formatter_max_usage_width_constructor():
    formatter = HelpFormatter(max_width=40, max_usage_width=30)
    assert hasattr(formatter, 'max_usage_width')
    assert formatter.max_usage_width == 30

def test_help_formatter_write_usage_max_width():
    formatter = HelpFormatter(width=60)
    # Call with max_width keyword argument to override wrapping behavior specifically for usage
    formatter.write_usage('myprog', 'some long argument string that should wrap differently', max_width=20)
    output = ''.join(formatter.buffer)
    assert 'myprog' in output

def test_help_formatter_max_usage_width_and_keyword_override():
    formatter = HelpFormatter(width=60, max_usage_width=25)
    formatter.write_usage('myprog', 'arg1 arg2 arg3', max_width=35)
    output = ''.join(formatter.buffer)
    assert len(output) > 0
