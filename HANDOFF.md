# Loom on RDNA2 (RX 6700M, gfx1031): Linux handoff

> **REMOVE BEFORE OPENING A PR.** This file and `HANDOFF-pr3570-body.md` are a handoff between
> work sessions, added on top of the real work as a separate `[handoff]` commit. Drop that commit
> (for example `git reset --hard HEAD~1` while it is the branch's last commit, then force-push the
> fork branch) before any PR is opened from this branch.

Written 2026-12-09 from the Windows session. Read this first in the Linux session.

## Why Linux
Loom's native AMD runtime on Windows (and WSL, same `/dev/dxg` path) only creates a compute
queue on a hardware-scheduled GPU node (`libamdf/src/gpu/umd/dxg/private_records.c`,
`require_hardware_scheduling=true`). AMD's Windows driver gives that only to RDNA3+ (MES), so
`amdf-info` shows `"queue_families": []` for the 6700M. On Linux libamdf uses KFD
(`libamdf/src/gpu/umd/kfd/`), which runs compute queues on RDNA2.

## Where the work is
Fork **github.com/Mil0dV/hrx-system** (pushed 2026-12-09; no PR opened):

| Branch | Contents |
|---|---|
| `fix-vulkan-proactor-init` | upstream `main` @ `79bd5184` + the #3570 fix + this handoff commit |
| `rdna2-target` | upstream `e2c41a72` (SDK 0.3.0) + runtime fixes + RDNA2 compiler target + this handoff commit |

`HANDOFF-pr3570-body.md` is the drafted PR description for the #3570 fix. **Not posted**: Milo
wants it tested on Linux first, and wants to be asked before anything is posted.

GitHub account: Mil0dV (`gh` is logged in on Windows only; log in again on Linux). Commit
author: `Milo de Vries <8792597+Mil0dV@users.noreply.github.com>`.

## Restore the branches
```bash
git clone https://github.com/Mil0dV/hrx-system.git && cd hrx-system
git remote add upstream https://github.com/ROCm/hrx-system.git
git checkout rdna2-target            # or fix-vulkan-proactor-init
```
Offline fallback: the `.bundle` files in `C:\Users\Milo\linux-handoff` on the Windows partition.
If that partition mounts read-only or not at all, Windows Fast Startup is holding it: boot
Windows and do a full shutdown (Shift+Shut down).

## Linux setup checklist
- amdgpu kernel driver (in-tree). Check: `ls -l /dev/kfd /dev/dri/renderD*`; user in `render`
  and `video` groups (`sudo usermod -aG render,video $USER`, then log out/in).
- Kernel version matters: `uname -r`. **#3570 reproduces on Linux 6.12** (Debian 13 ships it).
  On 6.13+ the EBUSY path does not trigger (DST_REPLACE exists), so the io_uring half of the fix
  cannot be reproduced there; the Vulkan ordering half still can be reasoned about, not crashed.
- Build tools: C/C++ compiler (clang or gcc; C++23 only for the optional C++ importer),
  CMake >= 4.2 (or Bazel), Ninja, Python 3.12 with venv. Mesa RADV for the Vulkan test.
- Build (CMake lane): `python dev.py cmake setup`, then
  `python dev.py cmake configure -DLIBHRX_BUILD=OFF -DIREE_HAL_DRIVER_VULKAN=ON`, then
  `python dev.py cmake build loom-compile loom-serve`.
  Note: the default config has **no Vulkan HAL driver**; the flag above is required for #3570.
- `amdf-info --device=rdna://0` should now list queue families for the 6700M.

## Test plan
1. **#3570 fix** (branch `fix-vulkan-proactor-init`, needs a 6.12 kernel for the real repro):
   - Build upstream main first; `loom-serve --device=vulkan` should segfault (reproduces #3570).
   - Build the fix branch: the device should come up and the server report `ready`.
   - Only then, and after asking Milo: drop the handoff commit, open the PR with
     `HANDOFF-pr3570-body.md` (update its Verification section with the Linux result), and comment
     on #3570 linking it.
2. **RDNA2 target** (branch `rdna2-target`):
   - `loom-compile <file>.loom --target=amdgpu:gfx1031 --format=amdgpu-hsaco --output=k.hsaco`
   - Run something small natively: `loom-fetch --model Qwen/Qwen3-Embedding-0.6B --output qwen3-embed`,
     `loom-serve --device=rdna://0 --model=qwen3-embed`. Its packaged programs target RDNA3+, so expect
     a compile/target error first; the real test is whether a kernel compiled for gfx1031 runs and
     gives correct results (compare against the CPU `task` device).
   - Then the Qwen4 package (`huggingface.co/loom-fun/Qwen-Qwen4-35B-A3B-loom`): 225/274 kernels
     compile for gfx1031; the 49 failures are all WMMA (`vector.mma` / `vector.fragment.load`:
     28 `g_gemm*`, MoE prefill GEMMs, `g_gdn_chunk`, `qsa_*_tiles`). Those need matrix-free variants
     from loom-skills' generator (`skills/loom-port-llm/starter/gen_llm.py`).

## RDNA2 target: key facts (details in the commit message)
- RDNA3 XML renamed ~295 RDNA2 instructions; `loom/py/loom/target/arch/amdgpu/rdna2_names.py`
  respells the RDNA2 spec (idempotent marker) so the gfx11 overlay rows apply. Hooked in
  `descriptors/api.py` and `isa_xml.py` (`_rdna2_spec_for_demands` for the partial-parse paths).
- SOPP opcodes are the gfx9 numbering (`AMDGPU_SOPP_OPCODE_INFO_CDNA`). No VOPD/WMMA/s_delay_alu.
- Waitcnt sub-field layout comes from the XML (`OPR_WAITCNT` fields), correct automatically.
- Kernel descriptor: GFX11 profile, flags GFX10_SGPR_ENCODING | DX10_CLAMP_AND_IEEE_MODE.
- **Open: scratch.** The user-flat-scratch entry prologue writes flat_scratch as SGPRs (gfx9);
  gfx10 needs `s_setreg_b32` on HW_REG_FLAT_SCR_LO/HI. Kernels that spill will not work yet.
- After editing `target_info.py`, regenerate `python loom/build_tools/amdgpu/target_config.py --in-place`.
- Descriptor tests: `PYTHONPATH=loom/py python -m pytest -q -k rdna2 loom/py/loom/target/arch/amdgpu/descriptors`
  (35 pass).

## Meanwhile on Windows (unchanged by any of this)
Qwen4-35B-A3B runs on PolyStrata at ~75 tok/s: `C:\Users\Milo\code\PolyStrata\terminal\run-qwen4-gsq-iq3_xxs.bat`,
port 8102.
