# C050: winebus.sys heap corruption and uninitialized pointer write in sdl_bus_load_mappings()

Target: Wine ([WineHQ Bugzilla](https://bugs.winehq.org/), component `hid`; bug report only — WineHQ Clean Room Guidelines prohibit LLM-generated code)
Status: Submitted 2026-12-30 (`2026-12-31T04:51Z`) as [WineHQ Bug 61164](https://bugs.winehq.org/show_bug.cgi?id=61164) (`UNCONFIRMED`, bug report only, no fork or patch).

## Problem

Inspected upstream `wine-mirror/wine` `master` `4b6832c74120` (`12.0-rc3`, 2026-12-20), `dlls/winebus.sys/main.c` lines `1091-1156` (`sdl_bus_load_mappings()`), which loads custom SDL controller mappings from `HKLM\System\CurrentControlSet\Services\winebus\map`:

1. Off-by-one uninitialized pointer write (lines `1137` and `1145`): allocates into `mappings[count++]`, then passes `mappings[count]` (uninitialized heap slot) to `RtlUnicodeToMultiByteN()` instead of `mappings[count - 1]`.
2. Wrong indirection level on NUL termination (line `1147`): `if (mappings[len - 1]) mappings[len] = 0;` indexes the `char **` pointer array `mappings` by byte length `len` instead of indexing `mappings[count - 1]`, corrupting unrelated pointer slots or writing out-of-bounds past `mappings`.
3. Out-of-bounds write before capacity growth and leak on realloc failure (lines `1137-1143`): writes `mappings[count++]` before checking `if (count > capacity)` on line `1138`, and overwrites `mappings` with `NULL` if `RtlReAllocateHeap()` fails on line `1141`, skipping the cleanup loop on line `1150`.

## Notes

- Triggered whenever any non-empty `REG_SZ` entry exists under `HKLM\System\CurrentControlSet\Services\winebus\map`.
- Filed strictly as a human bug report with exact file/line citations and zero patch code to respect WineHQ's Clean Room Guidelines.
