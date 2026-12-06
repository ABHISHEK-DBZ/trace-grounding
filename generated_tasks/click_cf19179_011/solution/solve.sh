#!/usr/bin/env bash
set -euo pipefail

python3 - << 'EOF'
file_path = "/app/src/click/types.py"
with open(file_path, "r") as f:
    content = f.read()

target = '''class UUIDParameterType(ParamType[uuid.UUID]):
    name = "uuid"

    def convert(
        self, value: uuid.UUID | str, param: Parameter | None, ctx: Context | None
    ) -> uuid.UUID:
        if isinstance(value, uuid.UUID):
            return value

        value = value.strip()

        try:
            return uuid.UUID(value)
        except ValueError:
            self.fail(
                _("{value!r} is not a valid UUID.").format(value=value), param, ctx
            )

    def __repr__(self) -> str:
        return "UUID"'''

if target not in content:
    raise AssertionError("Target snippet not found in src/click/types.py")

replacement = '''class UUIDParameterType(ParamType[uuid.UUID]):
    name = "uuid"

    def __init__(self, version: int | None = None) -> None:
        self.version = version

    def convert(
        self, value: uuid.UUID | str, param: Parameter | None, ctx: Context | None
    ) -> uuid.UUID:
        if isinstance(value, uuid.UUID):
            rv = value
        else:
            value = value.strip()
            try:
                rv = uuid.UUID(value)
            except ValueError:
                self.fail(
                    _("{value!r} is not a valid UUID.").format(value=value), param, ctx
                )

        if self.version is not None and rv.version != self.version:
            self.fail(
                _("{value!r} is not a valid UUID of version {version}.").format(
                    value=value, version=self.version
                ),
                param,
                ctx,
            )

        return rv

    def __repr__(self) -> str:
        return "UUID"'''

new_content = content.replace(target, replacement)
with open(file_path, "w") as f:
    f.write(new_content)
print("Successfully patched UUIDParameterType in src/click/types.py")
EOF
