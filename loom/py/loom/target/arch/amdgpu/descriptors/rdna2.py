# Copyright 2026 The IREE Authors
#
# Licensed under the Apache License v2.0 with LLVM Exceptions.
# See https://llvm.org/LICENSE.txt for license information.
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception


# ruff: noqa: F403, F405

"""AMDGPU RDNA2 (gfx10.3) descriptor-set base data.

RDNA2 shares RDNA3's register file and wave32 SIMD issue model, so the base keeps
RDNA3's register classes and scalar/vector/memory schedule classes. It has no
matrix cores: there is no WMMA resource or schedule class, and no matrix
descriptor can be selected for it.
"""

from __future__ import annotations

from .common import *
from .rdna3 import _AMDGPU_RDNA3_CORE_DESCRIPTOR_SET_BASE

_AMDGPU_RDNA2_CORE_DESCRIPTOR_SET_BASE = _amdgpu_core_descriptor_set(
    key="amdgpu.rdna2.core",
    reg_classes=_AMDGPU_RDNA3_CORE_DESCRIPTOR_SET_BASE.reg_classes,
    register_parts=_AMDGPU_RDNA3_CORE_DESCRIPTOR_SET_BASE.register_parts,
    resources=tuple(
        resource
        for resource in _AMDGPU_RDNA3_CORE_DESCRIPTOR_SET_BASE.resources
        if resource.kind != ResourceKind.MATRIX
    ),
    schedule_classes=tuple(
        schedule_class
        for schedule_class in _AMDGPU_RDNA3_CORE_DESCRIPTOR_SET_BASE.schedule_classes
        if schedule_class.name != _SCHEDULE_WMMA
    ),
)


__all__ = ("_AMDGPU_RDNA2_CORE_DESCRIPTOR_SET_BASE",)
