"""
I2 Localization Translation Tool - 应用程序入口

此文件是应用程序的启动入口，负责初始化并启动 PySide6 GUI 应用。

主要功能：
- 启用错误日志记录（faulthandler）
- 导入 I2LProcessor 数据处理模块
- 启动 MyQtUI 图形界面

作者: Factory
"""

import sys
import I2LProcessor
from I2LProcessor import write_assets
from MyQtUI import show_window
import faulthandler

if __name__ == "__main__":
    faulthandler.enable(all_threads=True)
    show_window()