# Copyright 2026 The IREE Authors
#
# Licensed under the Apache License v2.0 with LLVM Exceptions.
# See https://llvm.org/LICENSE.txt for license information.
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""RDNA2 (gfx10.3) instruction names spelled as their RDNA3 (gfx11) equivalents.

AMD renamed most memory and several ALU instructions between the RDNA2 and RDNA3
ISA documents without changing their meaning. The descriptor overlays are written
against the RDNA3 names, so the RDNA2 descriptor set reads the RDNA2 XML through
this table: opcodes and encodings stay RDNA2's own, only the instruction name
changes. Names that do not appear here are already shared by both documents or
have no RDNA3 counterpart.
"""

from __future__ import annotations

import re

# Whole-name renames that no suffix rule describes.
_EXACT = {
    "S_ANDN2_B32": "S_AND_NOT1_B32",
    "S_ANDN2_B64": "S_AND_NOT1_B64",
    "S_ORN2_B32": "S_OR_NOT1_B32",
    "S_ORN2_B64": "S_OR_NOT1_B64",
    "S_ANDN1_SAVEEXEC_B32": "S_AND_NOT0_SAVEEXEC_B32",
    "S_ANDN1_SAVEEXEC_B64": "S_AND_NOT0_SAVEEXEC_B64",
    "S_ANDN2_SAVEEXEC_B32": "S_AND_NOT1_SAVEEXEC_B32",
    "S_ANDN2_SAVEEXEC_B64": "S_AND_NOT1_SAVEEXEC_B64",
    "S_ORN1_SAVEEXEC_B32": "S_OR_NOT0_SAVEEXEC_B32",
    "S_ORN1_SAVEEXEC_B64": "S_OR_NOT0_SAVEEXEC_B64",
    "S_ORN2_SAVEEXEC_B32": "S_OR_NOT1_SAVEEXEC_B32",
    "S_ORN2_SAVEEXEC_B64": "S_OR_NOT1_SAVEEXEC_B64",
    "S_ANDN1_WREXEC_B32": "S_AND_NOT0_WREXEC_B32",
    "S_ANDN1_WREXEC_B64": "S_AND_NOT0_WREXEC_B64",
    "S_ANDN2_WREXEC_B32": "S_AND_NOT1_WREXEC_B32",
    "S_ANDN2_WREXEC_B64": "S_AND_NOT1_WREXEC_B64",
    "S_FF1_I32_B32": "S_CTZ_I32_B32",
    "S_FF1_I32_B64": "S_CTZ_I32_B64",
    "S_FLBIT_I32_B32": "S_CLZ_I32_U32",
    "S_FLBIT_I32_B64": "S_CLZ_I32_U64",
    "S_FLBIT_I32": "S_CLS_I32",
    "S_FLBIT_I32_I64": "S_CLS_I32_I64",
    "V_FFBH_U32": "V_CLZ_I32_U32",
    "V_FFBL_B32": "V_CTZ_I32_B32",
    "V_FFBH_I32": "V_CLS_I32",
    "V_CVT_FLR_I32_F32": "V_CVT_FLOOR_I32_F32",
    "V_CVT_RPI_I32_F32": "V_CVT_NEAREST_I32_F32",
    "V_CVT_PKRTZ_F16_F32": "V_CVT_PK_RTZ_F16_F32",
    "V_CVT_PKNORM_I16_F16": "V_CVT_PK_NORM_I16_F16",
    "V_CVT_PKNORM_U16_F16": "V_CVT_PK_NORM_U16_F16",
    "V_CVT_PKNORM_I16_F32": "V_CVT_PK_NORM_I16_F32",
    "V_CVT_PKNORM_U16_F32": "V_CVT_PK_NORM_U16_F32",
    "V_CVT_PK_U16_U32": "V_CVT_PK_U16_U32",
    "V_DOT2C_F32_F16": "V_DOT2ACC_F32_F16",
    "V_CMP_TRU_F16": "V_CMP_T_F16",
    "V_CMP_TRU_F32": "V_CMP_T_F32",
    "V_CMP_TRU_F64": "V_CMP_T_F64",
    "V_CMPX_TRU_F16": "V_CMPX_T_F16",
    "V_CMPX_TRU_F32": "V_CMPX_T_F32",
    "V_CMPX_TRU_F64": "V_CMPX_T_F64",
    # "legacy" multiplies are RDNA3's DX9 multiplies: 0 * anything = 0.
    "V_MUL_LEGACY_F32": "V_MUL_DX9_ZERO_F32",
    "V_FMA_LEGACY_F32": "V_FMA_DX9_ZERO_F32",
    "V_FMAC_LEGACY_F32": "V_FMAC_DX9_ZERO_F32",
    "GLOBAL_LOAD_DWORD_ADDTID": "GLOBAL_LOAD_ADDTID_B32",
    "GLOBAL_STORE_DWORD_ADDTID": "GLOBAL_STORE_ADDTID_B32",
    # Not mapped on purpose: V_DOT4_I32_I8 / V_DOT8_I32_I4 are signed-only, RDNA3's
    # *_IU8 / *_IU4 choose signedness per operand; they are different instructions.
}

# Memory access widths and element types, RDNA2 spelling -> RDNA3 spelling.
_WIDTHS = (
    ("DWORDX16", "B512"),
    ("DWORDX8", "B256"),
    ("DWORDX4", "B128"),
    ("DWORDX3", "B96"),
    ("DWORDX2", "B64"),
    ("DWORD", "B32"),
    ("UBYTE_D16_HI", "D16_HI_U8"),
    ("SBYTE_D16_HI", "D16_HI_I8"),
    ("SHORT_D16_HI", "D16_HI_B16"),
    ("BYTE_D16_HI", "D16_HI_B8"),
    ("UBYTE_D16", "D16_U8"),
    ("SBYTE_D16", "D16_I8"),
    ("SHORT_D16", "D16_B16"),
    ("UBYTE", "U8"),
    ("SBYTE", "I8"),
    ("USHORT", "U16"),
    ("SSHORT", "I16"),
    ("BYTE", "B8"),
    ("SHORT", "B16"),
)

# Atomic operations without a type suffix in RDNA2 (32-bit; _X2 is 64-bit).
_ATOMIC_TYPES = {
    "ADD": ("U32", "U64"), "SUB": ("U32", "U64"), "CSUB": ("U32", None),
    "SMIN": ("MIN_I32", "MIN_I64"), "UMIN": ("MIN_U32", "MIN_U64"),
    "SMAX": ("MAX_I32", "MAX_I64"), "UMAX": ("MAX_U32", "MAX_U64"),
    "AND": ("B32", "B64"), "OR": ("B32", "B64"), "XOR": ("B32", "B64"),
    "SWAP": ("B32", "B64"), "CMPSWAP": ("B32", "B64"),
    "INC": ("U32", "U64"), "DEC": ("U32", "U64"),
    "FCMPSWAP": ("CMPSWAP_F32", "CMPSWAP_F64"),
    "FMIN": ("MIN_F32", "MIN_F64"), "FMAX": ("MAX_F32", "MAX_F64"),
}

_MEMORY_PREFIXES = ("BUFFER_", "TBUFFER_", "GLOBAL_", "FLAT_", "SCRATCH_", "S_BUFFER_", "S_")


def _memory_name(name: str) -> str | None:
    prefix = next((p for p in _MEMORY_PREFIXES if name.startswith(p)), None)
    if prefix is None:
        return None
    rest = name[len(prefix):]
    m = re.fullmatch(r"ATOMIC_([A-Z0-9_]+?)(_X2)?", rest)
    if m and prefix != "S_":
        op, wide = m.group(1), bool(m.group(2))
        if op in _ATOMIC_TYPES:
            narrow_t, wide_t = _ATOMIC_TYPES[op]
            t = wide_t if wide else narrow_t
            if t is None:
                return None
            # MIN_/MAX_/CMPSWAP_ entries already carry the operation name.
            new_op = t if t.startswith(("MIN_", "MAX_", "CMPSWAP_")) else f"{op}_{t}"
            return f"{prefix}ATOMIC_{new_op}"
    # FORMAT_D16[_HI]_<comps> -> D16[_HI]_FORMAT_<comps>
    m = re.fullmatch(r"(LOAD|STORE)_FORMAT_(D16(?:_HI)?)_(X|XY|XYZ|XYZW)", rest)
    if m:
        return f"{prefix}{m.group(1)}_{m.group(2)}_FORMAT_{m.group(3)}"
    for verb in ("LOAD_", "STORE_"):
        if rest.startswith(verb):
            body = rest[len(verb):]
            for old, new in _WIDTHS:
                if body == old or body.startswith(old + "_") or body.endswith("_" + old):
                    return prefix + verb + body.replace(old, new, 1)
    return None


def _ds_name(name: str) -> str | None:
    if not name.startswith("DS_"):
        return None
    rest = name[3:]
    rest = re.sub(r"^READ2ST64_", "LOAD_2ADDR_STRIDE64_", rest)
    rest = re.sub(r"^WRITE2ST64_", "STORE_2ADDR_STRIDE64_", rest)
    rest = re.sub(r"^READ2_", "LOAD_2ADDR_", rest)
    rest = re.sub(r"^WRITE2_", "STORE_2ADDR_", rest)
    rest = re.sub(r"^WRXCHG2ST64_RTN_", "STOREXCHG_2ADDR_STRIDE64_RTN_", rest)
    rest = re.sub(r"^WRXCHG2_RTN_", "STOREXCHG_2ADDR_RTN_", rest)
    rest = re.sub(r"^WRXCHG_RTN_", "STOREXCHG_RTN_", rest)
    rest = re.sub(r"^READ_ADDTID_", "LOAD_ADDTID_", rest)
    rest = re.sub(r"^WRITE_ADDTID_", "STORE_ADDTID_", rest)
    rest = re.sub(r"^CMPST_", "CMPSTORE_", rest)
    rest = re.sub(r"^READ_", "LOAD_", rest)
    rest = re.sub(r"^WRITE_", "STORE_", rest)
    for old, new in _WIDTHS:
        rest = re.sub(rf"(^|_){old}($|_)", rf"\g<1>{new}\g<2>", rest)
    # DS atomics: typed in RDNA3 the way the memory atomics are.
    m = re.fullmatch(r"(MIN|MAX)_(I32|U32|I64|U64|F32|F64)", rest)
    if m:
        return "DS_" + rest
    return "DS_" + rest


def rdna3_name(rdna2_name: str) -> str:
    """The RDNA3 spelling of an RDNA2 instruction name (the name itself when unchanged)."""
    if rdna2_name in _EXACT:
        return _EXACT[rdna2_name]
    for rule in (_memory_name, _ds_name):
        renamed = rule(rdna2_name)
        if renamed is not None:
            return renamed
    return rdna2_name


_RESPELLED_MARK = " (RDNA3 spellings)"

# Encodings the RDNA3 document renamed; their fields keep RDNA2's bit positions.
_ENCODING_RENAMES = {"ENC_FLAT_GLBL": "ENC_FLAT_GLOBAL"}

# The RDNA3 document names the no-literal SOP1 form; the RDNA2 document calls it default.
_CONDITION_RENAMES = {("ENC_SOP1", "default"): "Nothas_lit_0_Nothas_lit_1"}


def _with_rdna3_conditions(instruction):
    from dataclasses import replace

    encodings = tuple(
        replace(
            encoding,
            encoding_name=_ENCODING_RENAMES.get(encoding.encoding_name, encoding.encoding_name),
            condition_name=_CONDITION_RENAMES.get(
                (encoding.encoding_name, encoding.condition_name), encoding.condition_name
            ),
        )
        for encoding in instruction.encodings
    )
    return replace(instruction, encodings=encodings) if encodings != instruction.encodings else instruction


def _with_joined_op_sel_hi(encoding):
    """RDNA2 lists VOP3P OP_SEL_HI as two fields (bits 60:59 and bit 14); RDNA3 lists
    the same bits as one split field. Join them the RDNA3 way: bits 60:59 first."""
    from dataclasses import replace

    fields = {field.name: field for field in encoding.fields}
    low, high = fields.get("OP_SEL_HI"), fields.get("OP_SEL_HI_2")
    if low is None or high is None:
        return encoding
    tail = tuple(
        replace(bit_range, order=len(low.ranges) + i) for i, bit_range in enumerate(high.ranges)
    )
    joined = replace(low, ranges=(*low.ranges, *tail))
    return replace(
        encoding,
        fields=tuple(
            joined if field.name == "OP_SEL_HI" else field
            for field in encoding.fields
            if field.name != "OP_SEL_HI_2"
        ),
    )


def with_rdna3_names(spec):
    """The RDNA2 ISA spec spelled the way the RDNA3 document spells the same facts.

    Renamed instructions take their RDNA3 name (the RDNA2 spelling stays an alias), the
    no-literal SOP1 condition takes its RDNA3 name, and VOP3P's split OP_SEL_HI is one
    field. Opcodes, bit positions and operands are untouched. Returns a spec of the same
    type, so every consumer of the XML facts reads it unchanged."""
    from dataclasses import replace

    # Respelling twice would apply rename rules to RDNA3 names; the marker on the
    # source name makes the call idempotent.
    if spec.source_name.endswith(_RESPELLED_MARK):
        return spec
    renamed = []
    for instruction in spec.instructions:
        instruction = _with_rdna3_conditions(instruction)
        new_name = rdna3_name(instruction.name)
        if new_name == instruction.name:
            renamed.append(instruction)
            continue
        renamed.append(
            replace(
                instruction,
                name=new_name,
                aliases=tuple(dict.fromkeys((*instruction.aliases, instruction.name))),
            )
        )
    return replace(
        spec,
        source_name=spec.source_name + _RESPELLED_MARK,
        instructions=tuple(renamed),
        partitioned_operand_uses=tuple(
            replace(
                use,
                instruction_name=rdna3_name(use.instruction_name),
                encoding_name=_ENCODING_RENAMES.get(use.encoding_name, use.encoding_name),
            )
            for use in spec.partitioned_operand_uses
        ),
        encodings=tuple(
            replace(
                _with_joined_op_sel_hi(encoding),
                name=_ENCODING_RENAMES.get(encoding.name, encoding.name),
            )
            for encoding in spec.encodings
        ),
    )


__all__ = ("rdna3_name", "with_rdna3_names")
