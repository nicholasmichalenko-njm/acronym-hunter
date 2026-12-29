"""stub"""


def with_output(model, name):
    def field(no, data):
        n, out = len(data), bytearray([no << 3 | 2])
        while n > 127:
            out.append(n & 127 | 128); n >>= 7
        out.append(n)
        return bytes(out) + data
    tensor = field(2, field(1, b"\x08\x01"))
    return model + field(7, field(12, field(1, name.encode()) + tensor))
