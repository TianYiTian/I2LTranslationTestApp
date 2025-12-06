"""
MyQtUI - PySide6 GUI 应用程序入口模块

此模块负责初始化和启动 PySide6/Qt Quick 应用程序。

主要功能：
- 初始化 QGuiApplication
- 注册自定义 Qt 类型（Backend, CustomTableModel）
- 加载 QML 界面文件（Main.qml）
- 设置 Material 风格主题

导出函数：
- show_window(): 启动并显示主窗口

作者: tyt
"""

import sys
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterType
from PySide6.QtQuickControls2 import QQuickStyle

from MyQtUI.Backend import Backend
from MyQtUI.CustomTableModel import CustomTableModel


def show_window():
    # 创建 QGuiApplication 实例，管理应用程序级别的资源和设置
    app = QGuiApplication(sys.argv)

    QQuickStyle.setStyle("Material")

    # 创建 QQmlApplicationEngine 实例，用于加载和运行 QML 文件
    engine = QQmlApplicationEngine()
    backend = Backend()
    engine.rootContext().setContextProperty("backend",backend)

    # 必须在加载QML之前注册自定义类型
    try:
        qmlRegisterType(CustomTableModel,"MyQtUI.Models",1,0,"CustomTableModel")
    except Exception as e:
        print(e)

    # 获取当前脚本所在目录的绝对路径
    # current_dir = Path(__file__).parent
    # # 构建 QML 文件的绝对路径
    # qml_file = current_dir / "Main.qml"
    #
    # # 加载 QML 文件
    # engine.load(qml_file)
    engine.addImportPath(sys.path[0])
    engine.loadFromModule("MyQtUI", "Main")

# engine.loadFromModule("MyQtUI", "Test")
    # 检查 QML 文件是否加载成功，如果没有根对象（通常是窗口加载失败），则退出程序
    if not engine.rootObjects():
        print("load failed")
        sys.exit(-1)

    # 进入应用程序的主事件循环，开始处理用户输入、绘图等事件
    exit_code = app.exec()

    # 在程序退出前清理引擎（虽然不是绝对必须，但是一个好习惯）
    del engine
    # 退出程序，并返回退出码
    sys.exit(exit_code)