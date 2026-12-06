#!/usr/bin/env bash

set -euo pipefail

python3 - << 'EOF'
target = '/app/src/click/types.py'
with open(target, 'r') as f:
    content = f.read()

# 1. Update Path.__init__ signature and body
old_init = '''    def __init__(
        self,
        exists: bool = False,
        file_okay: bool = True,
        dir_okay: bool = True,
        writable: bool = False,
        readable: bool = True,
        resolve_path: bool = False,
        allow_dash: bool = False,
        path_type: type[_PathT_co] | None = None,
        executable: bool = False,
    ) -> None:
        self.exists = exists
        self.file_okay = file_okay
        self.dir_okay = dir_okay
        self.readable = readable
        self.writable = writable
        self.executable = executable
        self.resolve_path = resolve_path
        self.allow_dash = allow_dash
        self.type: type[_PathT_co] | None = path_type'''

new_init = '''    path_validator: t.Callable[[Context | None, Parameter | None, t.Any], t.Any] | None

    def __init__(
        self,
        exists: bool = False,
        file_okay: bool = True,
        dir_okay: bool = True,
        writable: bool = False,
        readable: bool = True,
        resolve_path: bool = False,
        allow_dash: bool = False,
        path_type: type[_PathT_co] | None = None,
        executable: bool = False,
        path_validator: t.Callable[[Context | None, Parameter | None, t.Any], t.Any] | None = None,
    ) -> None:
        self.exists = exists
        self.file_okay = file_okay
        self.dir_okay = dir_okay
        self.readable = readable
        self.writable = writable
        self.executable = executable
        self.resolve_path = resolve_path
        self.allow_dash = allow_dash
        self.type: type[_PathT_co] | None = path_type
        self.path_validator = path_validator'''

assert old_init in content, "Could not find old Path.__init__ anchor"
content = content.replace(old_init, new_init, 1)

# 2. Update Path.convert to invoke path_validator before coercion/return
old_convert_end = '''            if self.executable and not os.access(value, os.X_OK):
                self.fail(
                    _("{name} {filename!r} is not executable.").format(
                        name=self.name.title(), filename=format_filename(value)
                    ),
                    param,
                    ctx,
                )

        return self.coerce_path_result(rv)'''

new_convert_end = '''            if self.executable and not os.access(value, os.X_OK):
                self.fail(
                    _("{name} {filename!r} is not executable.").format(
                        name=self.name.title(), filename=format_filename(value)
                    ),
                    param,
                    ctx,
                )

        if self.path_validator is not None:
            rv = self.path_validator(ctx, param, rv)

        return self.coerce_path_result(rv)'''

assert old_convert_end in content, "Could not find old Path.convert return anchor"
content = content.replace(old_convert_end, new_convert_end, 1)

with open(target, 'w') as f:
    f.write(content)
print("Successfully patched Path with path_validator.")
EOF
