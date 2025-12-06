"""
I2 数据处理二进制工具函数模块

此模块提供用于处理 I2 二进制格式的底层工具函数。

主要功能：
- align(i): 计算 4字节对齐后的值
- to_i32(file): 从文件流读取 32位小端序整数
- i32(i): 将整数或整数列表转换为 32位小端序字节

所有整数操作都基于 32位小端序（little-endian）格式。

作者: KovacsGG
"""

from io import BufferedIOBase



def align(i: int):
    """Return the required number of padding bytes to be 4-byte aligned."""
    return (4 - i % 4) % 4


def to_i32(file: BufferedIOBase):
    """Read a 32bit int from a byte stream."""
    return int.from_bytes(file.read(4), "little")


def i32(i: int | list[int]) -> bytearray:
    """Return a 32bit bytearray encoding the given int. (Little endian)"""
    if isinstance(i, int):
        return bytearray(i.to_bytes(4, "little"))
    elif isinstance(i, list):
        b = bytearray()
        for x in i:
            b += i32(x)
        return b
    else:
        raise ValueError()