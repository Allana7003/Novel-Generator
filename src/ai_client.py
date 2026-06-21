#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai_client.py - 核心AI客户端模块

功能：
- 读取 config.json 配置
- 支持 Ollama 本地模型和 OpenAI 兼容 API（DeepSeek、OpenAI、智谱、通义千问等）
- 加载系统提示词和用户提示词
- 调用大模型API进行对话
- 返回 AI 生成的完整文本

作者：AI Assistant
日期：2026-05-09
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional
import requests


class AIClient:
    """
    AI客户端类，支持多种API格式：
    - ollama: 本地 Ollama API
    - openai: OpenAI 兼容 API（DeepSeek、OpenAI、智谱、通义千问等）
    """
    
    def __init__(self, config_path: str = "config.json"):
        """
        初始化AI客户端
        
        Args:
            config_path: 配置文件路径，默认为当前目录下的 config.json
        """
        self.config_path = config_path
        self.config = self._load_config()
        
        ai_config = self.config["ai_config"]
        self.api_type = ai_config.get("api_type", "ollama")
        self.api_url = ai_config["api_url"]
        self.api_key = ai_config.get("api_key", "")
        self.model = ai_config["model"]
        self.timeout = ai_config["timeout"]
        self.stream = ai_config.get("stream", False)
        self.max_tokens = ai_config.get("max_tokens", 4096)
        self.temperature = ai_config.get("temperature", 0.7)
        
    def _load_config(self) -> Dict:
        """
        加载配置文件
        
        Returns:
            Dict: 配置字典
        """
        try:
            script_dir = Path(__file__).parent.absolute()
            config_full_path = script_dir / self.config_path
            
            print(f"[INFO] 正在加载配置文件: {config_full_path}")
            
            with open(config_full_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            ai = config["ai_config"]
            print(f"[INFO] 配置文件加载成功")
            print(f"[INFO] API类型: {ai.get('api_type', 'ollama')}")
            print(f"[INFO] API地址: {ai['api_url']}")
            print(f"[INFO] 使用模型: {ai['model']}")
            
            return config
            
        except FileNotFoundError:
            print(f"[ERROR] 配置文件不存在: {self.config_path}")
            raise
        except json.JSONDecodeError as e:
            print(f"[ERROR] 配置文件格式错误: {e}")
            raise
    
    def load_system_prompt(self, prompt_file: str) -> str:
        """
        加载系统提示词文件
        
        Args:
            prompt_file: 提示词文件路径（相对于项目根目录）
            
        Returns:
            str: 系统提示词内容
        """
        # 提示词存放在项目根目录的 prompts/ 下
        project_root = Path(__file__).parent.parent.absolute()
        prompt_path = project_root / prompt_file
        
        print(f"[INFO] 正在加载系统提示词: {prompt_path}")
        
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"[INFO] 系统提示词加载成功，长度: {len(content)} 字符")
            return content
        except FileNotFoundError:
            print(f"[ERROR] 系统提示词文件不存在: {prompt_path}")
            raise
    
    def chat(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用API进行对话，根据api_type自动选择调用方式
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            str: AI生成的回复文本
        """
        if self.api_type == "openai":
            return self._chat_openai(system_prompt, user_prompt)
        else:
            return self._chat_ollama(system_prompt, user_prompt)
    
    def _chat_ollama(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用 Ollama API（本地模型）
        
        Ollama 响应格式：{"message": {"content": "..."}}
        """
        print(f"[INFO] 正在调用 Ollama API...")
        print(f"[INFO] 用户提示词长度: {len(user_prompt)} 字符")
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {
                "temperature": self.temperature
            }
        }
        
        headers = {"Content-Type": "application/json"}
        
        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=self.timeout,
                headers=headers
            )
            response.raise_for_status()
            result = response.json()
            
            if "message" in result and "content" in result["message"]:
                text = result["message"]["content"]
                print(f"[INFO] API调用成功，生成文本长度: {len(text)} 字符")
                return text
            else:
                print(f"[WARNING] Ollama响应格式异常: {result}")
                return str(result)
                
        except requests.exceptions.ConnectionError:
            print(f"[ERROR] 无法连接到Ollama服务: {self.api_url}")
            raise
        except requests.exceptions.Timeout:
            print(f"[ERROR] API调用超时（{self.timeout}秒）")
            raise
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] API调用失败: {e}")
            raise
    
    def _chat_openai(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用 OpenAI 兼容 API（DeepSeek、OpenAI、智谱、通义千问等）
        
        OpenAI 响应格式：{"choices": [{"message": {"content": "..."}}]}
        """
        print(f"[INFO] 正在调用 OpenAI兼容API...")
        print(f"[INFO] API地址: {self.api_url}")
        print(f"[INFO] 模型: {self.model}")
        print(f"[INFO] 用户提示词长度: {len(user_prompt)} 字符")
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": False
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        # 如果有API Key，添加认证头
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=self.timeout,
                headers=headers
            )
            response.raise_for_status()
            result = response.json()
            
            # OpenAI兼容格式：choices[0].message.content
            if "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                text = choice.get("message", {}).get("content", "")
                
                if not text:
                    # DeepSeek reasoner 模式可能在 reasoning_content 中
                    text = choice.get("message", {}).get("reasoning_content", "")
                
                if text:
                    print(f"[INFO] API调用成功，生成文本长度: {len(text)} 字符")
                    return text
            
            # 兜底：尝试Ollama格式
            if "message" in result and "content" in result["message"]:
                text = result["message"]["content"]
                print(f"[INFO] API调用成功（Ollama格式），生成文本长度: {len(text)} 字符")
                return text
            
            print(f"[WARNING] 响应格式异常: {result}")
            return str(result)
                
        except requests.exceptions.ConnectionError:
            print(f"[ERROR] 无法连接到API服务: {self.api_url}")
            raise
        except requests.exceptions.Timeout:
            print(f"[ERROR] API调用超时（{self.timeout}秒）")
            raise
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] API调用失败: {e}")
            raise
    
    def generate(self, system_prompt_file: str, user_prompt: str) -> str:
        """
        完整的生成流程：加载系统提示词并调用API
        
        Args:
            system_prompt_file: 系统提示词文件路径
            user_prompt: 用户提示词
            
        Returns:
            str: AI生成的文本
        """
        system_prompt = self.load_system_prompt(system_prompt_file)
        return self.chat(system_prompt, user_prompt)
    
    def test_connection(self) -> bool:
        """
        测试API连接是否正常
        
        Returns:
            bool: 连接是否成功
        """
        try:
            response = self.chat("你是测试助手。", "请回复'连接成功'。")
            if response and len(response) > 0:
                print(f"[INFO] 连接测试成功")
                return True
            return False
        except Exception as e:
            print(f"[ERROR] 连接测试失败: {e}")
            return False


def main():
    """测试函数"""
    print("=" * 60)
    print("AI Client 测试")
    print("=" * 60)
    
    try:
        client = AIClient()
        
        print(f"\n当前配置:")
        print(f"  API类型: {client.api_type}")
        print(f"  API地址: {client.api_url}")
        print(f"  模型: {client.model}")
        
        print("\n正在测试连接...")
        success = client.test_connection()
        
        if success:
            print("\n[SUCCESS] 连接测试通过")
        else:
            print("\n[FAILED] 连接测试失败")
        
    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
