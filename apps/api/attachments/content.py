"""Check that a file is what its extension says, from its first bytes."""

PDF_WINDOW = 1024  # a PDF may start with a little junk before "%PDF-"
TEXT_WINDOW = 8192
OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # the old Word and Excel formats

# Extension -> does the beginning of the file look right.
SIGNATURES = {
    "pdf": lambda head: b"%PDF-" in head[:PDF_WINDOW],
    "png": lambda head: head.startswith(b"\x89PNG\r\n\x1a\n"),
    "jpg": lambda head: head.startswith(b"\xff\xd8\xff"),
    "jpeg": lambda head: head.startswith(b"\xff\xd8\xff"),
    "webp": lambda head: head[:4] == b"RIFF" and head[8:12] == b"WEBP",
    "doc": lambda head: head.startswith(OLE),
    "xls": lambda head: head.startswith(OLE),
    # .docx and .xlsx are zip archives.
    "docx": lambda head: head.startswith(b"PK\x03\x04"),
    "xlsx": lambda head: head.startswith(b"PK\x03\x04"),
    # Text has no signature; a binary file has NUL bytes.
    "csv": lambda head: b"\x00" not in head,
    "txt": lambda head: b"\x00" not in head,
}


def matches_extension(file, extension: str) -> bool:
    """True when the content fits the extension, or when there is nothing to check
    it against (HEIC photos are verified by actually decoding them)."""
    check = SIGNATURES.get(extension)
    if check is None:
        return True
    file.seek(0)
    head = file.read(TEXT_WINDOW)
    file.seek(0)
    return check(head)
