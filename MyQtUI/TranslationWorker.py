"""
翻译工作线程模块
负责在后台线程中调用OpenAI API进行批量翻译
"""

from PySide6.QtCore import QObject, Signal, Slot
from openai import OpenAI
from I2LProcessor.I2 import Field
import traceback


class TranslationWorker(QObject):
    """翻译工作线程"""

    # 信号定义
    progress = Signal(int, int, int)  # (当前条数, 总条数, 失败数)
    finished = Signal(bool, str, list)  # (成功?, 消息, 翻译后的table_data)
    recordTranslated = Signal(int, str)  # (record_index, 翻译结果)

    def __init__(
        self,
        table_data: list,
        source_lang_index: int,
        api_base_url: str,
        api_token: str,
        model_name: str,
        prompt: str
    ):
        """
        初始化翻译工作器

        Args:
            table_data: tableModel 的数据 (格式: list[list], 第0列是key, 后续列是 {"data": str, "isChanged": bool})
            source_lang_index: 源语言索引(从哪个语言列翻译, 注意这是语言索引不是列索引)
            api_base_url: OpenAI API地址
            api_token: API Token
            model_name: 模型名称(如 gpt-3.5-turbo)
            prompt: 用户自定义的翻译提示词
        """
        super().__init__()
        self.table_data = table_data
        self.source_lang_index = source_lang_index
        self.api_base_url = api_base_url
        self.api_token = api_token
        self.model_name = model_name
        self.prompt = prompt
        self.cancelled = False

    @Slot()
    def cancel(self):
        """取消翻译任务"""
        self.cancelled = True

    @Slot()
    def run(self):
        """
        执行翻译任务(在独立线程中运行)
        遍历所有记录,逐条调用API翻译源语言列的内容
        """
        try:
            # 初始化OpenAI客户端
            client = OpenAI(
                api_key=self.api_token,
                base_url=self.api_base_url
            )

            total_count = len(self.table_data)
            success_count = 0
            failed_count = 0

            print(f"开始翻译,共{total_count}条记录")

            # 逐条翻译
            for idx, row_data in enumerate(self.table_data):
                # 检查是否被取消
                if self.cancelled:
                    self.finished.emit(False, f"翻译已取消。成功:{success_count},失败:{failed_count}", self.table_data)
                    return

                try:
                    # 计算列索引 (source_lang_index 是语言索引, 需要 +1 因为第0列是key)
                    col_index = self.source_lang_index + 1

                    # 检查列索引是否有效
                    if col_index >= len(row_data):
                        print(f"跳过记录[{idx}]: 列索引{col_index}超出范围")
                        failed_count += 1
                        continue

                    # 获取源语言文本
                    cell_data = row_data[col_index]
                    if not isinstance(cell_data, dict):
                        print(f"跳过记录[{idx}]: 数据格式错误")
                        failed_count += 1
                        continue

                    source_text = cell_data.get("data", "")

                    # 跳过空文本
                    if not source_text.strip():
                        key = row_data[0]
                        print(f"跳过空文本记录[{key}]")
                        self.progress.emit(idx + 1, total_count, failed_count)
                        continue

                    # 构造完整prompt
                    full_prompt = f"{self.prompt}\n\n待翻译文本:\n{source_text}"

                    # 调用OpenAI API
                    response = client.chat.completions.create(
                        model=self.model_name,
                        messages=[
                            {
                                "role": "system",
                                "content": "你是专业的游戏本地化翻译助手"
                            },
                            {
                                "role": "user",
                                "content": full_prompt
                            }
                        ],
                        temperature=0.3,
                        max_tokens=2000
                    )

                    # 提取翻译结果
                    translated_text = response.choices[0].message.content.strip()

                    # 更新 table_data - 覆盖源语言列
                    row_data[col_index]["data"] = translated_text
                    row_data[col_index]["isChanged"] = True
                    print(f"Backend数据:{row_data[col_index]["data"]}")
                    # 发送单条翻译完成信号
                    self.recordTranslated.emit(idx, translated_text)

                    success_count += 1
                    key = row_data[0]
                    print(f"翻译成功 [{idx+1}/{total_count}] {key}:{translated_text}")

                except Exception as e:
                    # 单条记录失败不影响后续翻译
                    failed_count += 1
                    error_msg = str(e)
                    key = row_data[0] if idx < len(self.table_data) else "unknown"
                    print(f"翻译失败 [{key}]: {error_msg}")

                # 更新进度
                self.progress.emit(idx + 1, total_count, failed_count)

            # 翻译完成,返回修改后的 table_data
            if failed_count == 0:
                message = f"翻译完成!成功翻译{success_count}条记录"
            else:
                message = f"翻译完成。成功:{success_count},失败:{failed_count}"

            self.finished.emit(True, message, self.table_data)
            print(message)

        except Exception as e:
            # 致命错误(如网络连接失败、API认证失败等)
            error_msg = f"翻译失败: {str(e)}"
            print(error_msg)
            print(traceback.format_exc())
            # 即使失败也返回 table_data (部分翻译的数据)
            self.finished.emit(False, error_msg, self.table_data)


class TranslationValidator:
    """翻译任务验证器"""

    @staticmethod
    def validate(table_data: list, source_lang_index: int, api_token: str) -> tuple[bool, str]:
        """
        验证翻译任务参数是否有效

        Args:
            table_data: tableModel 的数据
            source_lang_index: 源语言索引
            api_token: API Token

        Returns:
            (是否有效, 错误消息)
        """
        # 检查是否有数据
        if not table_data or len(table_data) == 0:
            return False, "没有数据可翻译,请先打开一个.assets文件"

        # 检查数据格式
        if len(table_data[0]) < 2:
            return False, "数据格式错误,至少需要key列和一个语言列"

        # 检查源语言索引是否有效 (列数 - 1,因为第0列是key)
        lang_count = len(table_data[0]) - 1
        if source_lang_index < 0 or source_lang_index >= lang_count:
            return False, f"源语言索引{source_lang_index}无效,有效范围:0-{lang_count-1}"

        # 检查API Token
        if not api_token or not api_token.strip():
            return False, "请输入API Token"

        return True, ""
