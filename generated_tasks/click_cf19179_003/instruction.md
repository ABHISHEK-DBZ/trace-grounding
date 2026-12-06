Implement an enhancement in `src/click/core.py` within `Context.invoke` so that when a `Command` object is invoked with explicit keyword arguments (`kwargs`), those keyword arguments are subjected to parameter type coercion via each parameter's `type_cast_value` method, aligning with how default values and parsed values are handled across Click.

Ensure that:
- Explicitly passed keyword arguments corresponding to command parameters undergo proper type conversion.
- Missing parameters continue to correctly utilize parameter defaults.
- All existing unit tests pass without regression and type checking remains satisfied.
