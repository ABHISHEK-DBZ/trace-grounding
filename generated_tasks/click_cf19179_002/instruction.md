Implement an opt-in `path_validator` hook for the `Path` parameter type in `/app/src/click/types.py`.

Requirements:
- Extend `Path.__init__` to accept an optional callable parameter `path_validator` (defaulting to `None`).
- Store the callable on the `Path` instance.
- During `Path.convert`, if `path_validator` is provided, invoke it with the context (`ctx`), parameter (`param`), and the validated path value once basic checks pass.
- Allow the validator to perform custom post-validation, transform the path, or raise validation errors (such as `BadParameter`).
- Ensure all existing tests pass without regressions.
