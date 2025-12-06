# I2 Localization Translation Tool

一个用于提取、修改和重新打包 Unity 游戏中 I2 Localization 本地化数据的工具。

## ✨ 功能特性

- 📦 读取和修改 Unity `.assets` 文件中的 I2 Localization 数据
- 🖥️ 基于 PySide6 的图形化用户界面
- 🤖 集成一键 AI 翻译功能（支持 OpenAI API）
- 🌍 为未包含中文的 I2 Localization 游戏添加本地化支持

## 🚀 快速开始

### 环境要求

- Python 3.11.9 或更高版本
- Windows / macOS / Linux

### 安装步骤

1. **克隆仓库**
```bash
git clone <repository-url>
cd I2LTranslationTest
```

2. **创建虚拟环境**
```bash
python -m venv venv
```

3. **激活虚拟环境**
```bash
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

4. **安装依赖**
```bash
pip install -r requirements.txt
```

### 运行应用

```bash
python _main_.py
```

## 📚 依赖项

- **UnityPy** 1.22.2 - Unity 资源文件读写
- **PySide6** - Qt6 图形界面框架
- **OpenAI** - AI 翻译功能支持
- **cryptography** - 加密相关功能

## 📁 项目结构

```
I2LTranslationTest/
├── I2LProcessor/          # 核心处理模块
│   ├── I2.py             # I2 数据结构定义
│   ├── utils.py          # 二进制工具函数
│   └── __init__.py       # 高级 API
├── MyQtUI/               # GUI 界面
│   ├── Backend.py        # Qt 后端桥接
│   ├── Main.qml          # 主窗口 QML
│   └── __init__.py       # 应用入口
├── _main_.py             # 程序启动入口
├── requirements.txt      # 项目依赖
└── CLAUDE.md            # 开发指南

```

## 🎯 使用说明

1. 启动应用后，点击「打开」按钮
2. 选择游戏目录下的 `.assets` 文件（如 `resources.assets`）
3. 在界面中编辑或翻译本地化文本
4. 点击「保存」按钮将修改写回文件
5. 将修改后的文件替换到游戏目录即可

## ⚠️ 注意事项

- 修改游戏文件前请务必备份原始文件
- 仅支持使用 I2 Localization 插件的 Unity 游戏
- 建议在测试环境中验证修改后再应用到正式游戏

## 📄 许可证

本项目仅供学习交流使用。

## 🙏 致谢

本项目的 `I2LProcessor` 模块中大部分代码来自于 [KovacsGG/pyI2L](https://github.com/KovacsGG/pyI2L) 项目。

特别感谢 [@KovacsGG](https://github.com/KovacsGG) 为 I2 Localization 格式解析提供的出色工作,为本项目奠定了坚实的基础。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
