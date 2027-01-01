# Project instructions

- Use the Blood 0.0.30 toolchain pinned in `package.blood`.
- Keep parsers, planning, and text edits pure. Put filesystem and process access behind services in `src/services.blood`.
- Preserve the zero `std.Unsafe` and zero `allow_ffi` constraints.
- After Blood changes, run `blood check`, `blood lint`, `blood test`, `blood build --opt 1`, and `python3 tests/e2e.py ./blood-migrate`.
- Keep tests beside the module they exercise, with `_test.blood` filenames.
