#!/usr/bin/env bash
set -euo pipefail

python3 - << 'EOF'
filepath = "/app/src/click/core.py"
with open(filepath, "r") as f:
    content = f.read()

target = '''            for param in other_cmd.params:
                if param.name not in kwargs and param.expose_value:
                    default_value = param.get_default(ctx)
                    # We explicitly hide the :attr:`UNSET` value to the user, as we
                    # choose to make it an implementation detail. And because ``invoke``
                    # has been designed as part of Click public API, we return ``None``
                    # instead.
                    if default_value is UNSET:
                        default_value = None
                    kwargs[param.name] = param.type_cast_value(ctx, default_value)'''

replacement = '''            for param in other_cmd.params:
                if param.name not in kwargs and param.expose_value:
                    default_value = param.get_default(ctx)
                    # We explicitly hide the :attr:`UNSET` value to the user, as we
                    # choose to make it an implementation detail. And because ``invoke``
                    # has been designed as part of Click public API, we return ``None``
                    # instead.
                    if default_value is UNSET:
                        default_value = None
                    kwargs[param.name] = param.type_cast_value(ctx, default_value)
                elif param.name in kwargs and param.expose_value:
                    kwargs[param.name] = param.type_cast_value(ctx, kwargs[param.name])'''

if target not in content:
    raise AssertionError("Target anchor not found in src/click/core.py!")

new_content = content.replace(target, replacement, 1)

with open(filepath, "w") as f:
    f.write(new_content)
print("Successfully patched src/click/core.py")
EOF
