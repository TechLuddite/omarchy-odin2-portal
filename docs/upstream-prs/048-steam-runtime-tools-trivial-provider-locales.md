# C048: Skip trivial C/POSIX-only graphics provider lib/locale directories in pressure-vessel

Target: Valve / Collabora `steam-runtime-tools` (`ValveSoftware/steam-runtime` issue tracker + GitHub branch per `CONTRIBUTING.md`)
Status: Submitted 2026-12-30 (`2026-12-31T04:29:17Z`) as [ValveSoftware/steam-runtime#889](https://github.com/ValveSoftware/steam-runtime/issues/889) (`OPEN`) linking DCO signed-off branch `fix/skip-trivial-provider-locales` (`4a48010a` on `v0.20261208.0` `3d11181`) on `TechLuddite/steam-runtime-tools`. Not permanently installed over Steam's managed `SteamLinuxRuntime_4` on the Portal.

## Problem

Following `steam-runtime-tools!1059` (`ValveSoftware/steam-runtime#848`), `pv_runtime_finish_libc_family()` unconditionally borrows `/usr/lib/locale` from the graphics provider even when the provider's glibc is not newer than the container's.

On an `aarch64` host running x86_64 `SteamLinuxRuntime_4` under FEX, the graphics provider is a minimal FEX guestos rootfs whose `/usr/lib/locale` ships only `C.utf8` while still advertising `SRT_GRAPHICS_PROVIDER_FEATURE_FLAGS_LOCALES`. `pv_runtime_take_any_from_provider()` replaces the container's `/usr/lib/locale` with a symlink to that `C.utf8`-only directory, masking the container's own built-in `en_US.utf8` / `locale-archive` and forcing `pv-locale-gen` to compile `en_US.UTF-8` from scratch under FEX emulation on every launch (~1.5-1.9 s overhead per container startup).

## Scope and changes

- `pressure-vessel/utils.h`, `pressure-vessel/utils.c`: adds `pv_locale_dir_has_non_default_locales (int dir_fd)` using `glnx_dirfd_iterator_init_at (dir_fd, ".", ...)` (supports `O_PATH` dirfds returned by `_srt_sysroot_open()`). Returns `FALSE` if the directory is empty or contains only `C`/`POSIX`/`C.utf8`/`C.UTF-8`, and fails open (`TRUE`) on unexpected read errors.
- `pressure-vessel/runtime.c`: adds `TAKE_FROM_PROVIDER_FLAGS_NON_TRIVIAL_LOCALES` and enables it for `/usr/lib/locale` in `pv_runtime_finish_libc_family()`, allowing fallback to another provider or keeping the container's built-in `/usr/lib/locale` while preserving `#848` for full host providers.
- `tests/pressure-vessel/utils.c`: adds `/locale-dir-has-non-default-locales` unit test covering empty dirs, `C`/`POSIX`/`C.utf8`/`C.UTF-8`, `O_PATH` dirfds, `locale-archive`, and individual compiled locale directories.

## Verification, 2026-12-30

- Unit tests: `test-utils` (`9/9`), `test-bwrap`, and `test-graphics-provider` pass on both `x86_64` and `aarch64`.
- Live SM8550 hardware test (Portal, temporary copy of `SteamLinuxRuntime_4` running x86_64 `_v2-entry-point -- /bin/true` under FEX):
  - Before: `6,824 ms` / `6,798 ms` (`5` `pv-locale-gen` locale warnings per launch).
  - After: `5,384 ms` / `4,926 ms` (`0` `pv-locale-gen` warnings, `-1.44 to -1.89 s` per launch).
