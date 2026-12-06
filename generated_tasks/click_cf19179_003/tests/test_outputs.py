import click
from click.exceptions import BadParameter, UsageError


def test_invoke_custom_type_coercion():
    class CustomIntParamType(click.ParamType):
        name = "custom_int"

        def convert(self, value, param, ctx):
            try:
                return int(value) * 10
            except (TypeError, ValueError):
                self.fail(f"{value} is not a valid integer", param, ctx)

    @click.command()
    @click.option("--count", type=CustomIntParamType(), default=1)
    def cli(count):
        return count

    ctx = click.Context(cli)
    # Passing a string representation that needs type coercion when invoked with explicit kwargs
    result = ctx.invoke(cli, count="5")
    assert result == 50


def test_invoke_type_coercion_failure():
    @click.command()
    @click.option("--age", type=click.INT)
    def cli(age):
        return age

    ctx = click.Context(cli)
    # Passing an invalid type value that fails coercion should raise BadParameter or ValueError
    try:
        ctx.invoke(cli, age="not-an-int")
    except (BadParameter, ValueError, UsageError):
        pass
    else:
        assert False, "Expected type coercion to fail for invalid parameter value"


def test_invoke_explicit_kwargs_processed_through_type_cast():
    class UpperType(click.ParamType):
        name = "upper"

        def convert(self, value, param, ctx):
            if value is None:
                return None
            return str(value).upper()

    @click.command()
    @click.option("--name", type=UpperType())
    def cli(name):
        return name

    ctx = click.Context(cli)
    result = ctx.invoke(cli, name="hello")
    assert result == "HELLO"


def test_invoke_mixed_explicit_and_default_parameters():
    @click.command()
    @click.option("--val", type=click.INT, default=10)
    @click.option("--flag", type=click.BOOL, default=False)
    def cli(val, flag):
        return val, flag

    ctx = click.Context(cli)
    # Explicitly pass --val as a string that should be coerced to int
    result = ctx.invoke(cli, val="42")
    assert result == (42, False)
