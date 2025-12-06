"""
I2LProcessor - I2 Localization 数据处理模块

此模块提供高级 API 用于读取和写入 Unity .assets 文件中的 I2 Localization 数据。

主要功能：
- read_bundle(file): 解析 Unity SerializedFile
- get_i2l_asset(bundle): 定位 I2Languages MonoBehaviour 对象
- read_assets(file): 从 Unity assets 文件提取 I2 数据
- write_assets(file, bundle_file, data): 将修改后的 I2 数据注入回 assets 文件
- read_input(file, format_reader): 从自定义格式读取数据
- write_output(file, data, format_writer): 导出数据到自定义格式

数据流程：
Unity .assets → UnityPy SerializedFile → MonoBehaviour → 原始字节 → I2 对象层次结构

作者: KovacsGG
"""

from UnityPy import streams, files
from UnityPy.classes import MonoBehaviour
import io

from I2LProcessor.I2 import I2, Field


def read_bundle(file: str):
    with open(file, "rb") as in_f:
        reader = streams.EndianBinaryReader(in_f.read())
        bundle = files.SerializedFile(reader)
    return bundle


def get_i2l_asset(bundle):
    for obj in bundle.objects.values():
        if obj.type.name == "MonoBehaviour":
            bin: MonoBehaviour = obj.read(False)
            if bin.m_Name == "I2Languages":
                return obj
    raise ValueError("Bundle does not contain I2Languages asset.")

def read_assets(file: str):
    return I2(io.BytesIO(get_i2l_asset(read_bundle(file)).get_raw_data()))


def write_output(file: str, data: I2, format_writer):
    with open(file, "wb") as out_f:
        out_f.write(format_writer(data).to_bytes())


def read_input(file: str, format_reader):
    return I2(format_reader(file))


def write_assets(file: str, bundle_file: str, data: I2):
    bundle = read_bundle(bundle_file)
    i2l = get_i2l_asset(bundle)
    i2l.set_raw_data(data.to_bytes())
    with open(file, "wb") as out_f:
        out_f.write(bundle.save())
