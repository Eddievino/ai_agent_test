"""Pure-Python reader for SPSS .sav / .zsav files.

Used when pyreadstat is not available (for example in Claude's code sandbox).
Supports uncompressed, bytecode-compressed (.sav) and zlib-compressed (.zsav)
files, variable and value labels, user-missing values, measurement levels,
long variable names, very long strings, and SPSS date formats.
"""

from __future__ import annotations

import codecs
import struct
import zlib

import numpy as np
import pandas as pd

SYSMIS = -1.7976931348623157e308
HIGHEST = 1.7976931348623157e308
LOWEST = struct.unpack("<d", bytes.fromhex("feffffffffffefff"))[0]

# Seconds between the SPSS epoch (1582-10-14) and the Unix epoch.
SPSS_EPOCH_OFFSET = 12219379200

FORMAT_NAMES = {
    1: "A", 2: "AHEX", 3: "COMMA", 4: "DOLLAR", 5: "F", 6: "IB", 7: "PIBHEX",
    8: "P", 9: "PIB", 10: "PK", 11: "RB", 12: "RBHEX", 15: "Z", 16: "N",
    17: "E", 20: "DATE", 21: "TIME", 22: "DATETIME", 23: "ADATE", 24: "JDATE",
    25: "DTIME", 26: "WKDAY", 27: "MONTH", 28: "MOYR", 29: "QYR", 30: "WKYR",
    31: "PCT", 32: "DOT", 33: "CCA", 34: "CCB", 35: "CCC", 36: "CCD", 37: "CCE",
    38: "EDATE", 39: "SDATE", 40: "MTIME", 41: "YMDHMS",
}
DATE_FORMATS = {20, 22, 23, 24, 28, 29, 30, 38, 39, 41}
MEASURES = {1: "nominal", 2: "ordinal", 3: "scale"}
CODEPAGES = {65001: "utf-8", 28591: "latin-1", 20127: "ascii", 2: "latin-1", 3: "latin-1"}


class SavError(Exception):
    pass


def _codec(name: str | None, fallback: str = "utf-8") -> str:
    if not name:
        return fallback
    try:
        return codecs.lookup(name.strip().lower()).name
    except LookupError:
        return fallback


class _Buf:
    def __init__(self, data: bytes, endian: str):
        self.data = data
        self.pos = 0
        self.e = endian

    def read(self, n: int) -> bytes:
        if self.pos + n > len(self.data):
            raise SavError("Unexpected end of file (the .sav file may be damaged).")
        b = self.data[self.pos:self.pos + n]
        self.pos += n
        return b

    def i32(self) -> int:
        return struct.unpack(self.e + "i", self.read(4))[0]

    def i64(self) -> int:
        return struct.unpack(self.e + "q", self.read(8))[0]

    def f64(self) -> float:
        return struct.unpack(self.e + "d", self.read(8))[0]


def _fmt_string(fmt: int) -> tuple[str, int]:
    ftype = (fmt >> 16) & 0xFF
    width = (fmt >> 8) & 0xFF
    dec = fmt & 0xFF
    name = FORMAT_NAMES.get(ftype, "F")
    text = f"{name}{width}" + (f".{dec}" if dec and name not in ("A", "AHEX") else "")
    return text, ftype


def _num(v: float) -> float:
    if v == SYSMIS:
        return float("nan")
    if v == LOWEST:
        return float("-inf")
    if v == HIGHEST:
        return float("inf")
    return v


def _clean_code(v):
    """Return ints for whole-number codes so labels read 1=Male, not 1.0=Male."""
    if isinstance(v, float) and np.isfinite(v) and v.is_integer():
        return int(v)
    return v


def read_sav(path: str):
    """Read a .sav/.zsav file.

    Returns (df, variables, info) where df holds raw values (user-missing codes
    are kept as values) and variables is a list of dicts with keys:
    name, label, value_labels, missing, measure, format, is_date.
    """
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 176 or data[:4] not in (b"$FL2", b"$FL3"):
        raise SavError("This is not an SPSS .sav file.")

    layout = struct.unpack("<i", data[64:68])[0]
    endian = "<" if layout in (2, 3) else ">"
    b = _Buf(data, endian)
    b.read(64)
    b.i32()  # layout code
    b.i32()  # nominal case size (recomputed from records)
    compression = b.i32()
    b.i32()  # weight index
    ncases = b.i32()
    bias = b.f64()
    b.read(9 + 8)
    file_label_raw = b.read(64).rstrip(b" \x00")
    b.read(3)

    slots = []          # one entry per variable record, including continuations
    value_label_sets = []
    extensions: dict[int, list[bytes]] = {}

    while True:
        rec = b.i32()
        if rec == 2:
            vtype, has_label, n_miss, print_fmt, _write_fmt = (b.i32() for _ in range(5))
            short = b.read(8)
            label = None
            if has_label:
                ln = b.i32()
                label = b.read(ln)
                b.read((4 - ln % 4) % 4)
            miss = [b.read(8) for _ in range(abs(n_miss))]
            slots.append(dict(type=vtype, short=short, label=label, n_miss=n_miss,
                              miss=miss, fmt=print_fmt))
        elif rec == 3:
            count = b.i32()
            labels = []
            for _ in range(count):
                raw = b.read(8)
                ln = b.read(1)[0]
                lab = b.read(ln)
                b.read((8 - (1 + ln) % 8) % 8)
                labels.append((raw, lab))
            if b.i32() != 4:
                raise SavError("Damaged value-label record.")
            nvars = b.i32()
            idx = [b.i32() for _ in range(nvars)]
            value_label_sets.append((labels, idx))
        elif rec == 6:
            n = b.i32()
            b.read(80 * n)
        elif rec == 7:
            subtype, size, count = b.i32(), b.i32(), b.i32()
            extensions.setdefault(subtype, []).append(b.read(size * count))
        elif rec == 999:
            b.i32()
            break
        else:
            raise SavError(f"Unknown record type {rec}; the file may be damaged.")

    # --- encoding -------------------------------------------------------
    encoding = None
    if 20 in extensions:
        encoding = _codec(extensions[20][0].decode("ascii", "ignore"), None)
    if not encoding and 3 in extensions:
        ints = struct.unpack(endian + "8i", extensions[3][0][:32])
        code = ints[7]
        encoding = CODEPAGES.get(code) or _codec(f"cp{code}", "latin-1")
    encoding = encoding or "utf-8"

    def dec(raw: bytes) -> str:
        raw = raw.rstrip(b" \x00")
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            return raw.decode("latin-1")

    # --- variables: group continuation records -------------------------
    variables = []      # segments (records with type != -1)
    for i, s in enumerate(slots):
        if s["type"] == -1:
            variables[-1]["nslots"] += 1
            continue
        fmt_text, ftype = _fmt_string(s["fmt"])
        variables.append(dict(
            first_slot=i, nslots=1, width=s["type"], short=dec(s["short"]),
            label=dec(s["label"]) if s["label"] is not None else None,
            n_miss=s["n_miss"], miss=s["miss"], format=fmt_text, ftype=ftype,
        ))

    # Measurement levels (subtype 11): per segment, 2 or 3 ints each.
    if 11 in extensions and variables:
        raw = extensions[11][0]
        ints = struct.unpack(endian + f"{len(raw) // 4}i", raw)
        per = len(ints) // len(variables) if len(ints) % len(variables) == 0 else 0
        if per in (2, 3):
            for k, v in enumerate(variables):
                v["measure"] = MEASURES.get(ints[k * per])

    # Long variable names (subtype 13).
    long_names = {}
    if 13 in extensions:
        for pair in dec(extensions[13][0]).split("\t"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                long_names[k.upper()] = v

    # Very long strings (subtype 14): merge segments.
    vls = {}
    if 14 in extensions:
        for pair in extensions[14][0].decode(encoding, "ignore").split("\t"):
            pair = pair.strip("\x00")
            if "=" in pair:
                k, v = pair.split("=", 1)
                vls[k.upper()] = int(v.strip("\x00"))
    merged = []
    i = 0
    while i < len(variables):
        v = variables[i]
        v["segments"] = [v]
        width = vls.get(v["short"].upper())
        if width:
            nseg = (width + 251) // 252
            v["segments"] = variables[i:i + nseg]
            v["width"] = width
            i += nseg
        else:
            i += 1
        v["name"] = long_names.get(v["short"].upper(), v["short"])
        merged.append(v)

    # Value labels: map dictionary index (1-based slot) to variable.
    slot_to_var = {}
    for v in merged:
        slot_to_var[v["first_slot"] + 1] = v
    for labels, idx in value_label_sets:
        for ix in idx:
            v = slot_to_var.get(ix)
            if v is None:
                continue
            vl = v.setdefault("value_labels", [])
            for raw, lab in labels:
                code = dec(raw) if v["width"] > 0 else _clean_code(struct.unpack(endian + "d", raw)[0])
                vl.append([code, dec(lab)])

    # Long string value labels (subtype 21).
    by_name = {v["name"]: v for v in merged}
    if 21 in extensions:
        lb = _Buf(extensions[21][0], endian)
        while lb.pos < len(lb.data):
            name = dec(lb.read(lb.i32()))
            lb.i32()  # width
            n = lb.i32()
            items = []
            for _ in range(n):
                val = dec(lb.read(lb.i32()))
                lab = dec(lb.read(lb.i32()))
                items.append([val, lab])
            if name in by_name:
                by_name[name].setdefault("value_labels", []).extend(items)

    # Long string missing values (subtype 22).
    if 22 in extensions:
        lb = _Buf(extensions[22][0], endian)
        try:
            while lb.pos < len(lb.data):
                name = dec(lb.read(lb.i32()))
                n = lb.read(1)[0]
                vlen = lb.i32()
                vals = [dec(lb.read(vlen)) for _ in range(n)]
                if name in by_name:
                    by_name[name]["long_missing"] = vals
        except SavError:
            pass

    # --- data -----------------------------------------------------------
    nslots = len(slots)
    slot_is_num = [s["type"] == 0 for s in slots]
    body = data[b.pos:]

    if compression == 0:
        fmt = endian + "".join("d" if n else "8s" for n in slot_is_num)
        st = struct.Struct(fmt)
        usable = (len(body) // st.size) * st.size
        rows = list(st.iter_unpack(body[:usable]))
        if ncases >= 0:
            rows = rows[:ncases]
        cols = list(zip(*rows)) if rows else [()] * nslots
    else:
        if compression == 2:
            body = _inflate_zsav(data, b.pos, endian)
        cells = _bytecode_cells(body, bias, endian, slot_is_num, ncases)
        n = len(cells) // nslots if nslots else 0
        cols = [cells[k::nslots][:n] for k in range(nslots)]

    out = {}
    meta = []
    for v in merged:
        if v["width"] == 0:
            col = np.array(cols[v["first_slot"]], dtype="float64")
            col[col == SYSMIS] = np.nan
            if v["ftype"] in DATE_FORMATS:
                series = pd.to_datetime(col - SPSS_EPOCH_OFFSET, unit="s", errors="coerce")
                if v["ftype"] in (20, 23, 24, 28, 29, 30, 38, 39):
                    series = series.normalize()
                out[v["name"]] = series
            else:
                out[v["name"]] = col
        else:
            parts = []
            segs = v["segments"]
            for si, seg in enumerate(segs):
                chunks = [cols[seg["first_slot"] + k] for k in range(seg["nslots"])]
                joined = [b"".join(t) for t in zip(*chunks)] if chunks and chunks[0] else []
                if len(segs) > 1 and si < len(segs) - 1:
                    # SPSS uses the first 252 bytes of each 255-byte segment; some
                    # writers (e.g. ReadStat) fill all 255. Detect which one this is.
                    used = 255 if any(x[252:255].strip(b" \x00") for x in joined) else 252
                    joined = [x[:used] for x in joined]
                else:
                    joined = [x[:seg["width"]] for x in joined]
                parts.append(joined)
            values = [b"".join(t) for t in zip(*parts)] if parts else []
            out[v["name"]] = pd.Series([dec(x) for x in values], dtype=object)

        missing = {"values": [], "range": None}
        if v["width"] == 0 and v["n_miss"]:
            nums = [_num(struct.unpack(endian + "d", m)[0]) for m in v["miss"]]
            if v["n_miss"] in (-2, -3):
                missing["range"] = [nums[0], nums[1]]
                nums = nums[2:]
            missing["values"] = [_clean_code(x) for x in nums]
        elif v["width"] > 0 and v["n_miss"] > 0:
            missing["values"] = [dec(m) for m in v["miss"]]
        if v.get("long_missing"):
            missing["values"] = v["long_missing"]

        meta.append(dict(
            name=v["name"], label=v["label"], value_labels=v.get("value_labels", []),
            missing=missing, measure=v.get("measure"), format=v["format"],
            is_date=v["width"] == 0 and v["ftype"] in DATE_FORMATS,
        ))

    df = pd.DataFrame(out)
    info = dict(
        encoding=encoding,
        file_label=dec(file_label_raw) or None,
        compression={0: "none", 1: "bytecode", 2: "zlib"}.get(compression, str(compression)),
    )
    return df, meta, info


def _inflate_zsav(data: bytes, pos: int, endian: str) -> bytes:
    b = _Buf(data, endian)
    b.pos = pos
    b.i64()  # zheader offset
    ztrailer_ofs = b.i64()
    b.i64()  # ztrailer length
    b.pos = ztrailer_ofs
    b.i64()  # bias
    b.i64()  # zero
    b.i32()  # block size
    n_blocks = b.i32()
    out = []
    for _ in range(n_blocks):
        b.i64()  # uncompressed offset
        c_ofs = b.i64()
        b.i32()  # uncompressed size
        c_size = b.i32()
        out.append(zlib.decompress(data[c_ofs:c_ofs + c_size]))
    return b"".join(out)


def _bytecode_cells(body: bytes, bias: float, endian: str, slot_is_num, ncases: int):
    unpack = struct.Struct(endian + "d").unpack_from
    nslots = len(slot_is_num)
    limit = ncases * nslots if ncases >= 0 else None
    cells = []
    append = cells.append
    pos = 0
    n = len(body)
    spaces = b" " * 8
    nan = float("nan")
    while pos + 8 <= n:
        cmds = body[pos:pos + 8]
        pos += 8
        for c in cmds:
            if c == 0:
                continue
            if c == 252:
                return cells
            k = len(cells) % nslots
            if c == 253:
                raw = body[pos:pos + 8]
                pos += 8
                if slot_is_num[k]:
                    v = unpack(raw)[0]
                    append(nan if v == SYSMIS else v)
                else:
                    append(raw)
            elif c == 254:
                append(spaces if not slot_is_num[k] else nan)
            elif c == 255:
                append(nan if slot_is_num[k] else spaces)
            else:
                append(c - bias if slot_is_num[k] else spaces)
            if limit is not None and len(cells) >= limit:
                return cells
    return cells
