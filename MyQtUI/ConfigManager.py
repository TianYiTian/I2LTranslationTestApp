# MyQtUI/ConfigManager.py
"""
配置文件管理器
负责翻译配置的加密存储和读取
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional
from base64 import urlsafe_b64encode
from cryptography.fernet import Fernet
import hashlib
import platform


class ConfigManager:
    """
    配置文件管理器
    负责翻译配置的加密存储和读取
    """

    # 配置文件路径: 用户目录/.i2l_translation/config.json
    CONFIG_DIR = Path.home() / ".i2l_translation"
    CONFIG_FILE = CONFIG_DIR / "config.json"

    # 配置项的键名常量
    KEY_API_TOKEN = "apiToken"
    KEY_API_URL = "apiUrl"
    KEY_MODEL_NAME = "modelName"
    KEY_PROMPT = "prompt"

    # 默认配置值
    DEFAULT_CONFIG = {
        KEY_API_URL: "https://api.openai.com/v1",
        KEY_MODEL_NAME: "gpt-3.5-turbo",
        KEY_PROMPT: "你是专业的游戏本地化翻译助手。\n请将以下文本翻译成简体中文。\n保持变量占位符不变(如{0}, {PlayerName}等),只返回翻译结果,不要解释。",
        KEY_API_TOKEN: ""
    }

    def __init__(self):
        """初始化配置管理器"""
        self._config: Dict[str, str] = {}
        self._cipher_suite: Optional[Fernet] = None

        # 初始化加密器
        self._init_encryption()

        # 确保配置目录存在
        self._ensure_config_dir()

        # 加载配置
        self.load()

    def _init_encryption(self):
        """初始化加密器,基于机器特征生成密钥"""
        key = self._generate_machine_key()
        self._cipher_suite = Fernet(key)

    def _generate_machine_key(self) -> bytes:
        """
        基于机器特征生成加密密钥
        使用: 用户名 + 机器名 + 系统类型
        返回: Fernet兼容的32字节base64编码密钥
        """
        # 收集机器特征
        username = os.getenv("USERNAME") or os.getenv("USER") or "default_user"
        machine_name = platform.node() or "default_machine"
        system = platform.system() or "default_system"

        # 组合特征字符串
        machine_identifier = f"{username}_{machine_name}_{system}"

        # 使用SHA256生成32字节哈希
        hash_digest = hashlib.sha256(machine_identifier.encode()).digest()

        # 转换为Fernet兼容的base64密钥
        fernet_key = urlsafe_b64encode(hash_digest)

        return fernet_key

    def _ensure_config_dir(self):
        """确保配置目录存在"""
        if not self.CONFIG_DIR.exists():
            self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            print(f"配置目录已创建: {self.CONFIG_DIR}")

    def _encrypt_token(self, token: str) -> str:
        """
        加密API Token
        Args:
            token: 明文token
        Returns:
            加密后的base64字符串
        """
        if not token:
            return ""

        encrypted_bytes = self._cipher_suite.encrypt(token.encode())
        return encrypted_bytes.decode()

    def _decrypt_token(self, encrypted_token: str) -> str:
        """
        解密API Token
        Args:
            encrypted_token: 加密的token字符串
        Returns:
            解密后的明文token
        """
        if not encrypted_token:
            return ""

        try:
            decrypted_bytes = self._cipher_suite.decrypt(encrypted_token.encode())
            return decrypted_bytes.decode()
        except Exception as e:
            print(f"解密Token失败: {e}")
            return ""

    def load(self) -> Dict[str, str]:
        """
        从文件加载配置
        Returns:
            配置字典
        """
        if not self.CONFIG_FILE.exists():
            print("配置文件不存在,使用默认配置")
            self._config = self.DEFAULT_CONFIG.copy()
            return self._config

        try:
            with open(self.CONFIG_FILE, 'r', encoding='utf-8') as f:
                stored_config = json.load(f)

            # 解密token
            encrypted_token = stored_config.get(self.KEY_API_TOKEN, "")
            decrypted_token = self._decrypt_token(encrypted_token)

            # 合并默认配置(处理新增字段)
            self._config = self.DEFAULT_CONFIG.copy()
            self._config.update({
                self.KEY_API_URL: stored_config.get(self.KEY_API_URL, self.DEFAULT_CONFIG[self.KEY_API_URL]),
                self.KEY_MODEL_NAME: stored_config.get(self.KEY_MODEL_NAME, self.DEFAULT_CONFIG[self.KEY_MODEL_NAME]),
                self.KEY_PROMPT: stored_config.get(self.KEY_PROMPT, self.DEFAULT_CONFIG[self.KEY_PROMPT]),
                self.KEY_API_TOKEN: decrypted_token
            })

            print(f"配置已加载: {self.CONFIG_FILE}")
            return self._config

        except Exception as e:
            print(f"加载配置失败: {e},使用默认配置")
            self._config = self.DEFAULT_CONFIG.copy()
            return self._config

    def save(self, config: Dict[str, str]):
        """
        保存配置到文件
        Args:
            config: 要保存的配置字典
        """
        try:
            # 加密token
            plain_token = config.get(self.KEY_API_TOKEN, "")
            encrypted_token = self._encrypt_token(plain_token)

            # 构建存储的配置(token加密)
            stored_config = {
                self.KEY_API_URL: config.get(self.KEY_API_URL, self.DEFAULT_CONFIG[self.KEY_API_URL]),
                self.KEY_MODEL_NAME: config.get(self.KEY_MODEL_NAME, self.DEFAULT_CONFIG[self.KEY_MODEL_NAME]),
                self.KEY_PROMPT: config.get(self.KEY_PROMPT, self.DEFAULT_CONFIG[self.KEY_PROMPT]),
                self.KEY_API_TOKEN: encrypted_token
            }

            # 写入文件
            with open(self.CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(stored_config, f, ensure_ascii=False, indent=2)

            # 更新内存中的配置
            self._config = config.copy()

            print(f"配置已保存: {self.CONFIG_FILE}")

        except Exception as e:
            print(f"保存配置失败: {e}")
            raise

    def get(self, key: str, default: str = "") -> str:
        """
        获取配置项
        Args:
            key: 配置键名
            default: 默认值
        Returns:
            配置值
        """
        return self._config.get(key, default)

    def get_all(self) -> Dict[str, str]:
        """
        获取所有配置
        Returns:
            完整的配置字典
        """
        return self._config.copy()

    def set(self, key: str, value: str):
        """
        设置配置项(仅在内存中,需要调用save()持久化)
        Args:
            key: 配置键名
            value: 配置值
        """
        self._config[key] = value

    def set_all(self, config: Dict[str, str]):
        """
        批量设置配置项(仅在内存中,需要调用save()持久化)
        Args:
            config: 配置字典
        """
        self._config.update(config)
