"""
Qt 后端桥接模块

此模块实现了 Qt/QML 前端与 Python 后端之间的桥接，处理核心业务逻辑。

主要功能：
1. 文件操作：
   - open_file(file_url): 打开 Unity .assets 文件并解析 I2 数据
   - save_file(file_url, data): 保存修改后的 I2 数据到 .assets 文件
   - check_can_save(): 验证是否可以保存

2. 数据访问：
   - get_languages(): 获取所有语言列表
   - get_records(): 获取所有本地化记录

3. 翻译功能：
   - start_translation(): 启动批量翻译任务
   - cancel_translation(): 取消正在运行的翻译

4. 配置管理：
   - 保存和加载 API 配置（加密存储）

Qt 信号：
- i2DataChanged: I2 数据加载完成
- translationStarted: 翻译任务开始
- translationProgress: 翻译进度更新
- translationDataReady: 翻译数据准备完成
- translationCompleted: 翻译任务完成
- recordTranslated: 单条记录翻译完成

作者: tyt
"""

from PySide6.QtCore import QObject, Slot, Signal, Property, QThread

import I2LProcessor
from I2LProcessor import I2, Field
from MyQtUI.TranslationWorker import TranslationWorker, TranslationValidator
from MyQtUI.ConfigManager import ConfigManager


class Backend(QObject):
    triggerMessageDialog = Signal(str)
    i2DataChanged = Signal()  # 属性变化信号

    # 翻译相关信号
    translationProgress = Signal(int, int, int)  # (当前条数, 总条数, 失败数)
    translationCompleted = Signal(bool, str)  # (成功?, 消息)
    translationStarted = Signal()  # 翻译开始信号
    recordTranslated = Signal(int, str)  # (记录索引, 翻译结果) - 单条记录翻译完成
    translationDataReady = Signal(list)  # 翻译后的完整数据

    def __init__(self, parent=None):
        super().__init__(parent)
        self.currentFile = None
        self._currentI2 = None

        # 翻译线程相关
        self.translation_worker = None
        self.translation_thread = None

        # 配置管理器
        self.config_manager = ConfigManager()

    def get_currentI2(self):
        """显式 getter - 获取当前 I2 数据"""
        return self._currentI2

    def set_currentI2(self, value):
        """显式 setter - 设置当前 I2 数据并发送变化信号"""
        # 使用 is 比较避免触发 I2.__eq__，防止 None 比较时崩溃
        if self._currentI2 is not value:
            self._currentI2 = value
            self.i2DataChanged.emit()

    currentI2 = Property(object, fget=get_currentI2, fset=set_currentI2, notify=i2DataChanged)

    @Slot(result=list)
    def get_languages(self):
        """获取语言列表"""
        if self._currentI2 is None:
            return []
        langs = []
        for i in range(0, len(self._currentI2.languages.items), 2):
            langs.append({
                "name": str(self._currentI2.languages.items[i].__str__()),
                "code": str(self._currentI2.languages.items[i + 1].__str__())
            })
        print(langs.__len__())
        print(langs)
        return langs

    @Slot(result=list)
    def get_records(self):
        """获取所有记录"""
        if self._currentI2 is None:
            return []
        records = []
        for record in self._currentI2.body.items:
            record_data = {
                "key": str(record.id),
                "values": [{"data": str(field.__str__()), "isChanged": False} for field in record.items]
            }
            records.append(record_data)
        print(records.__len__())
        print(records[0].get("values").__len__())
        # print(records)
        return records

    @Slot(str)
    def open_file(self, file_url: str):
        try:
            file_url = file_url.removeprefix("file:///")
            print(f"正在打开文件: {file_url}")

            # 先清空当前数据，避免在加载新文件时产生冲突
            self._currentI2 = None
            self.currentFile = None

            # 加载新文件
            new_data = I2LProcessor.read_assets(file_url)

            # 加载成功后再更新
            self.currentFile = file_url
            self.currentI2 = new_data  # 这会自动设置 _has_data
            print(f"文件加载成功")
        except Exception as e:
            print(f"打开文件失败: {e}")
            self._currentI2 = None
            self.currentFile = None
            self.triggerMessageDialog.emit(f"打开文件失败: {str(e)}")
            self.i2DataChanged.emit()

    @Slot(str, list)
    def save_file(self, file_url: str, data: list):
        # if self.currentFile is None or self.currentI2 is None:
        #     self.triggerMessageDialog.emit("未打开文件")
        #     return
        file_url = file_url.removeprefix("file:///")
        print(file_url)
        print(f"接收到的数据行数: {len(data)}")

        # 检查数据有效性
        if not data or self._currentI2 is None:
            print("数据无效或未加载I2对象")
            return

        # 遍历data数组，同步修改到_currentI2
        for row_idx, row_data in enumerate(data):
            # 检查索引是否越界
            if row_idx >= len(self._currentI2.body.items):
                print(f"警告: row_idx={row_idx} 超出范围")
                break

            record = self._currentI2.body.items[row_idx]

            # 从第1列开始遍历（第0列是key，不修改）
            for col_idx in range(1, len(row_data)):
                cell = row_data[col_idx]

                # 计算对应的Field索引（data列索引1对应items[0]）
                field_idx = col_idx - 1

                # 检查索引是否越界
                if field_idx >= len(record.items):
                    print(f"警告: field_idx={field_idx} 超出范围")
                    break

                # 检查是否为字典且isChanged为True
                if isinstance(cell, dict) and cell.get("isChanged", False):
                    new_value = cell.get("data", "")

                    # 创建新的Field对象并替换
                    new_field = Field(new_value)
                    record.items[field_idx] = new_field

                    print(f"更新 Record[{row_idx}].items[{field_idx}] = '{new_value}'")

        print("数据同步完成")

        I2LProcessor.write_assets(file_url, self.currentFile, self._currentI2)

    @Slot(result=bool)
    def check_can_save(self):
        """检查是否可以保存：需要有已打开的文件和已加载的 I2 数据"""
        try:
            has_file = self.currentFile is not None
            has_data = self._currentI2 is not None
            return has_file and has_data
        except Exception as e:
            print(f"check_can_save 错误: {e}")
            return False

    @Slot(str)
    def log(self, log):
        print(log)

    @Slot(result=bool)
    def has_I2(self):
        """检查是否已加载 I2 数据"""
        try:
            return self._currentI2 is not None
        except:
            return False

    # ==================== 翻译功能相关方法 ====================

    @Slot(int, str, str, str, str, list, result=str)
    def start_translation(
        self,
        source_lang_index: int,
        api_base_url: str,
        api_token: str,
        model_name: str,
        prompt: str,
        table_data: list
    ) -> str:
        """
        启动翻译任务

        Args:
            source_lang_index: 源语言索引(从哪个语言列翻译)
            api_base_url: OpenAI API地址
            api_token: API Token
            model_name: 模型名称
            prompt: 翻译提示词
            table_data: tableModel 的数据

        Returns:
            str: 空字符串表示成功,否则返回错误消息
        """
        # 验证参数
        is_valid, error_msg = TranslationValidator.validate(
            table_data, source_lang_index, api_token
        )
        if not is_valid:
            return error_msg

        # 检查是否已有翻译任务在运行
        if self.translation_thread and self.translation_thread.isRunning():
            return "已有翻译任务正在运行,请先取消或等待完成"

        try:
            # 创建工作线程
            self.translation_thread = QThread()
            self.translation_worker = TranslationWorker(
                table_data=table_data,
                source_lang_index=source_lang_index,
                api_base_url=api_base_url,
                api_token=api_token,
                model_name=model_name,
                prompt=prompt
            )

            # 将worker移动到线程
            self.translation_worker.moveToThread(self.translation_thread)

            # 连接信号
            self.translation_thread.started.connect(self.translation_worker.run)
            self.translation_worker.progress.connect(self._on_translation_progress)
            self.translation_worker.recordTranslated.connect(self._on_record_translated)
            self.translation_worker.finished.connect(self._on_translation_finished)
            self.translation_worker.finished.connect(self.translation_thread.quit)
            self.translation_worker.finished.connect(self.translation_worker.deleteLater)
            self.translation_thread.finished.connect(self.translation_thread.deleteLater)
            self.translation_thread.finished.connect(self._on_thread_finished)

            # 启动线程
            self.translation_thread.start()
            self.translationStarted.emit()

            print(f"翻译任务已启动,源语言索引:{source_lang_index}")
            return ""  # 成功

        except Exception as e:
            error_msg = f"启动翻译失败: {str(e)}"
            print(error_msg)
            return error_msg

    @Slot()
    def cancel_translation(self):
        """取消正在进行的翻译任务"""
        if self.translation_worker:
            self.translation_worker.cancel()
            print("已发送取消翻译请求")

    def _on_translation_progress(self, current: int, total: int, failed: int):
        """翻译进度回调"""
        self.translationProgress.emit(current, total, failed)

    def _on_record_translated(self, record_index: int, translated_text: str):
        """单条记录翻译完成回调"""
        # 转发信号给 QML 层
        self.recordTranslated.emit(record_index, translated_text)

    def _on_translation_finished(self, success: bool, message: str, table_data: list):
        """翻译完成回调"""

        # 先发送翻译后的数据
        if success:
            self.translationDataReady.emit(table_data)

        # 然后发送完成信号
        self.translationCompleted.emit(success, message)

        # 注意: 线程引用会在 _on_thread_finished 回调中清理
        # 该回调在 QThread.finished 信号中触发,确保所有清理工作完成后再清空引用

    def _on_thread_finished(self):
        """线程完全清理后的回调 - 在 deleteLater 之后执行"""
        self.translation_worker = None
        self.translation_thread = None
        print("翻译线程已完全清理")

    # ==================== 配置管理相关方法 ====================

    @Slot(result=str)
    def load_config_api_url(self) -> str:
        """加载API URL配置"""
        return self.config_manager.get(ConfigManager.KEY_API_URL)

    @Slot(result=str)
    def load_config_api_token(self) -> str:
        """加载API Token配置(已解密)"""
        return self.config_manager.get(ConfigManager.KEY_API_TOKEN)

    @Slot(result=str)
    def load_config_model_name(self) -> str:
        """加载模型名称配置"""
        return self.config_manager.get(ConfigManager.KEY_MODEL_NAME)

    @Slot(result=str)
    def load_config_prompt(self) -> str:
        """加载提示词配置"""
        return self.config_manager.get(ConfigManager.KEY_PROMPT)

    @Slot(str, str, str, str)
    def save_config(
        self,
        api_url: str,
        api_token: str,
        model_name: str,
        prompt: str
    ):
        """
        保存配置(Token会自动加密)

        Args:
            api_url: API地址
            api_token: API Token (明文)
            model_name: 模型名称
            prompt: 提示词
        """
        try:
            config = {
                ConfigManager.KEY_API_URL: api_url,
                ConfigManager.KEY_API_TOKEN: api_token,
                ConfigManager.KEY_MODEL_NAME: model_name,
                ConfigManager.KEY_PROMPT: prompt
            }
            self.config_manager.save(config)
            print("配置已保存")
        except Exception as e:
            error_msg = f"保存配置失败: {str(e)}"
            print(error_msg)
            self.triggerMessageDialog.emit(error_msg)

