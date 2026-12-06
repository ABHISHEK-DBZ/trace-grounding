#!/usr/bin/env bash
set -euo pipefail
python3 - << 'EOF'
path = '/app/src/click/formatting.py'
with open(path, 'r') as f:
    content = f.read()

# Update HelpFormatter.__init__ and write_usage
old_init = '''    def __init__(
        self,
        indent_increment: int = 2,
        width: int | None = None,
        max_width: int | None = None,
    ) -> None:
        self.indent_increment = indent_increment
        if max_width is None:
            max_width = 80
        if width is None:
            import shutil

            width = FORCED_WIDTH
            if width is None:
                width = max(min(shutil.get_terminal_size().columns, max_width) - 2, 50)
        self.width = width
        self.current_indent = 0
        self.buffer = []'''

new_init = '''    max_usage_width: int | None

    def __init__(
        self,
        indent_increment: int = 2,
        width: int | None = None,
        max_width: int | None = None,
        max_usage_width: int | None = None,
    ) -> None:
        self.indent_increment = indent_increment
        if max_width is None:
            max_width = 80
        if width is None:
            import shutil

            width = FORCED_WIDTH
            if width is None:
                width = max(min(shutil.get_terminal_size().columns, max_width) - 2, 50)
        self.width = width
        self.max_usage_width = max_usage_width
        self.current_indent = 0
        self.buffer = []'''

assert old_init in content, "old_init anchor not found"
content = content.replace(old_init, new_init, 1)

old_usage = '''    def write_usage(self, prog: str, args: str = "", prefix: str | None = None) -> None:
        """Writes a usage line into the buffer.

        :param prog: the program name.
        :param args: whitespace separated list of arguments.
        :param prefix: The prefix for the first line. Defaults to
            ``"Usage: "``.
        """
        if prefix is None:
            prefix = "{usage} ".format(usage=_("Usage:"))

        usage_prefix = f"{prefix:>{self.current_indent}}{prog} "
        text_width = self.width - self.current_indent'''

new_usage = '''    def write_usage(
        self,
        prog: str,
        args: str = "",
        prefix: str | None = None,
        max_width: int | None = None,
    ) -> None:
        """Writes a usage line into the buffer.

        :param prog: the program name.
        :param args: whitespace separated list of arguments.
        :param prefix: The prefix for the first line. Defaults to
            ``"Usage: "``.
        :param max_width: the maximum width for the usage output.
        """
        if prefix is None:
            prefix = "{usage} ".format(usage=_("Usage:"))

        usage_prefix = f"{prefix:>{self.current_indent}}{prog} "
        if max_width is None:
            max_width = self.max_usage_width
        usage_width = max_width if max_width is not None else self.width
        text_width = usage_width - self.current_indent'''

assert old_usage in content, "old_usage anchor not found"
content = content.replace(old_usage, new_usage, 1)

with open(path, 'w') as f:
    f.write(content)
EOF
