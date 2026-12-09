Fixes #3570.

## Problem

On Debian 13 (Linux 6.12 LTS), `loom-serve --device=vulkan` crashes with a bare `Segmentation fault` before any model loads (reported on an RX 6700 XT / gfx1031). Two bugs stack:

1. **The real failure is hidden.** In `iree_hal_vulkan_logical_device_initialize_from_plan`, the async proactor is initialized *before* the device function table is loaded (`iree_hal_vulkan_libvulkan_load_device_syms`). `vkCreateDevice` has already succeeded at that point (`logical_device` set, `owns_logical_device = true`), so when proactor initialization fails, `logical_device_destroy` calls `iree_vkDestroyDevice` through a `syms` table that was never loaded: a call to address 0. That is exactly the reporter's gdb trace: frame #0 `0x0000000000000000`, frame #1 `iree_hal_vulkan_logical_device_destroy`, frame #2 `iree_hal_vulkan_logical_device_create_with_selector`.

2. **Why the proactor fails on 6.12.** Proactor creation registers a sparse buffer table on its ring (`IORING_REGISTER_BUFFERS2`, `IORING_RSRC_REGISTER_SPARSE`) and then runs `iree_async_proactor_io_uring_probe_buffer_clone`, which clones into that ring with `IORING_REGISTER_DST_REPLACE`. Linux 6.12's `io_register_clone_buffers` (io_uring/rsrc.c) starts with

   ```c
   if (ctx->user_bufs || ctx->nr_user_bufs)
       return -EBUSY;
   ```

   before it looks at the flags. 6.12 has no `IORING_REGISTER_DST_REPLACE` (added in 6.13, where EBUSY is returned only when the flag is *absent*). So on every 6.12 kernel the probe gets `-EBUSY`, deterministically, because the destination table it just registered is non-empty. The probe treats `EINVAL`/`ENOSYS`/`EOPNOTSUPP`/`EPERM`/`EACCES` as "feature unavailable" but not `EBUSY`, so proactor creation fails, and (1) turns that into the segfault.

## Fix

- `vulkan/logical_device.c`: load the device symbols immediately after `vkCreateDevice`, before the proactor, so every later failure can be cleaned up through a loaded table and is reported as a status instead of crashing.
- `io_uring/proactor_probe.c`: treat `-EBUSY` from the clone probe like the other "unsupported" results: on 6.12 it means replace-capable clone is absent, which is the optional capability (`CONCURRENT_BUFFER_REGISTRATION`) not being available, not a reason to fail proactor creation.

Either change alone changes the symptom; together the Vulkan device comes up on 6.12 without the optional capability.

## Verification

- Root cause traced from the reporter's backtrace and checked against Linux v6.12, v6.13 and v6.14 `io_uring/rsrc.c`.
- Built on Windows (CMake lane, MSVC, `-DIREE_HAL_DRIVER_VULKAN=ON`) with this change: `loom-serve --device=vulkan://GPU-... --pool_backing=fixed` creates the Vulkan device on an RX 6700M (gfx1031) and reports `ready`. Windows uses the IOCP proactor, so this exercises the reordered success path, not the failing io_uring path.
- **Not run on Linux 6.12 myself**: I do not have a 6.12 machine. @pkrasicki, could you try this branch on your Debian 13 setup?
