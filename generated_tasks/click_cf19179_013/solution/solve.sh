#!/usr/bin/env bash
set -euo pipefail
python3 - << 'EOF'
path = '/app/src/click/types.py'
with open(path, 'r') as f:
    content = f.read()

anchor = '''class StringParamType(ParamType[str]):
    name = "text"

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> str:
        if isinstance(value, bytes):
            enc = _get_argv_encoding()
            try:
                return value.decode(enc)
            except UnicodeError:
                fs_enc = sys.getfilesystemencoding()
                if fs_enc != enc:
                    try:
                        return value.decode(fs_enc)
                    except UnicodeError:
                        return value.decode("utf-8", "replace")
                else:
                    return value.decode("utf-8", "replace")
        return str(value)

    def __repr__(self) -> str:
        return "STRING"'''

replacement = '''class StringParamType(ParamType[str]):
    name = "text"

    def __init__(self, strict: bool = False) -> None:
        self.strict = strict

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> str:
        if isinstance(value, bytes):
            enc = _get_argv_encoding()
            try:
                rv = value.decode(enc)
            except UnicodeError:
                fs_enc = sys.getfilesystemencoding()
                if fs_enc != enc:
                    try:
                        rv = value.decode(fs_enc)
                    except UnicodeError:
                        if self.strict:
                            self.fail(f"{value!r} is not a valid string.", param, ctx)
                        rv = value.decode("utf-8", "replace")
                else:
                    if self.strict:
                        self.fail(f"{value!r} is not a valid string.", param, ctx)
                    rv = value.decode("utf-8", "replace")
        else:
            if self.strict and not isinstance(value, str):
                self.fail(f"{value!r} is not a string.", param, ctx)
            rv = str(value)

        if self.strict and not rv:
            self.fail("String cannot be empty.", param, ctx)

        return rv

    def __repr__(self) -> str:
        return "STRING"'''

assert anchor in content, "Anchor not found in types.py"
new_content = content.replace(anchor, replacement, 1)
with open(path, 'w') as f:
    f.write(new_content)
print("Successfully patched StringParamType")
EOF
