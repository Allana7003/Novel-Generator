#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
modify_prompts.py - 系统提示词智能修改脚本

功能：
- 读取当前 config.json 中配置的两个系统提示词
- 接收用户的修改需求
- 调用大语言模型，根据需求修改提示词
- 自动备份原文件
- 保存修改后的提示词

用法：
    python modify_prompts.py
    python modify_prompts.py "将提示词改为恐怖悬疑风格"
    python modify_prompts.py --list          # 列出所有可用提示词
    python modify_prompts.py --switch 1 2    # 切换到指定提示词（按编号）

作者：AI Assistant
日期：2026-05-09
"""

import json
import os
import sys
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from ai_client import AIClient


class PromptModifier:
    """
    系统提示词修改器
    """

    # 修改提示词时使用的系统提示词（元提示词）
    META_SYSTEM_PROMPT = """你是一位专业的系统提示词（System Prompt）优化专家。
你的任务是根据用户的修改需求，对现有的系统提示词进行修改。

## 修改原则
1. **保留原有结构**：保持原提示词的整体框架和章节结构，不要推倒重来
2. **精准修改**：只修改与用户需求相关的部分，其他部分保持不变
3. **增强而非替代**：在原有内容基础上增强，而不是简单删除替换
4. **保持专业性**：修改后的提示词仍然要专业、清晰、可执行
5. **输出完整内容**：输出修改后的完整提示词内容，不要只输出修改的部分

## 输出格式
直接输出修改后的完整提示词内容，不要添加任何解释或说明。
不要用代码块包裹，直接输出纯文本。"""

    def __init__(self, config_path: str = "config.json"):
        """初始化提示词修改器"""
        self.script_dir = Path(__file__).parent.absolute()
        self.config_path = config_path
        self.client = AIClient(config_path)
        self.config = self.client.config

        # 备份目录
        self.backup_dir = self.script_dir / "prompts" / "backup"
        self.backup_dir.mkdir(exist_ok=True)

    def get_current_prompts(self) -> Tuple[str, str]:
        """
        获取当前配置的两个系统提示词路径和内容

        Returns:
            Tuple[str, str]: (prompt1_path, prompt2_path)
        """
        prompt1_path = self.config["paths"]["system_prompt_1"]
        prompt2_path = self.config["paths"]["system_prompt_2"]

        return prompt1_path, prompt2_path

    def read_prompt(self, prompt_path: str) -> str:
        """读取提示词文件内容"""
        full_path = self.script_dir / prompt_path
        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()

    def backup_prompt(self, prompt_path: str) -> str:
        """
        备份提示词文件

        Args:
            prompt_path: 提示词文件路径（相对于脚本目录）

        Returns:
            str: 备份文件路径
        """
        full_path = self.script_dir / prompt_path
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = Path(prompt_path).stem + f"_{timestamp}.txt"
        backup_path = self.backup_dir / filename

        shutil.copy2(full_path, backup_path)
        print(f"[INFO] 已备份: {backup_path}")
        return str(backup_path)

    def modify_prompt(self, prompt_path: str, user_request: str) -> str:
        """
        调用AI修改提示词

        Args:
            prompt_path: 提示词文件路径
            user_request: 用户的修改需求

        Returns:
            str: 修改后的提示词内容
        """
        # 读取原提示词
        original_content = self.read_prompt(prompt_path)
        print(f"[INFO] 原提示词长度: {len(original_content)} 字符")

        # 构建用户提示词
        user_prompt = f"""## 当前系统提示词内容

```
{original_content}
```

## 修改需求

{user_request}

请根据上述修改需求，对当前的系统提示词进行修改。
输出修改后的完整提示词内容。"""

        # 调用AI修改
        print(f"[INFO] 正在调用AI修改提示词...")
        modified_content = self.client.chat(
            self.META_SYSTEM_PROMPT,
            user_prompt
        )

        print(f"[INFO] 修改后提示词长度: {len(modified_content)} 字符")
        return modified_content

    def save_prompt(self, prompt_path: str, content: str):
        """
        保存修改后的提示词

        Args:
            prompt_path: 提示词文件路径
            content: 修改后的内容
        """
        full_path = self.script_dir / prompt_path
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"[INFO] 已保存: {full_path}")

    def list_all_prompts(self) -> List[Dict]:
        """
        列出所有可用的提示词文件

        Returns:
            List[Dict]: 提示词文件列表
        """
        prompts_dir = self.script_dir / "prompts"
        prompt_files = []

        for f in sorted(prompts_dir.iterdir()):
            if f.is_file() and f.suffix == '.txt' and f.parent.name == 'prompts':
                rel_path = f.relative_to(self.script_dir)
                is_active = (
                    str(rel_path) == self.config["paths"]["system_prompt_1"] or
                    str(rel_path) == self.config["paths"]["system_prompt_2"]
                )
                prompt_files.append({
                    "name": f.name,
                    "path": str(rel_path),
                    "size": f.stat().st_size,
                    "active": is_active
                })

        return prompt_files

    def switch_prompts(self, prompt1_path: str, prompt2_path: str):
        """
        切换当前使用的提示词

        Args:
            prompt1_path: 第一个提示词路径
            prompt2_path: 第二个提示词路径
        """
        self.config["paths"]["system_prompt_1"] = prompt1_path
        self.config["paths"]["system_prompt_2"] = prompt2_path

        config_full_path = self.script_dir / self.config_path
        with open(config_full_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=4)

        print(f"[INFO] 已切换提示词:")
        print(f"  提示词1: {prompt1_path}")
        print(f"  提示词2: {prompt2_path}")

    def get_user_request(self) -> str:
        """
        获取用户的修改需求（交互式输入）

        Returns:
            str: 用户的修改需求
        """
        print("\n请输入您对系统提示词的修改需求：")
        print("提示：可以描述风格、类型、重点等修改方向")
        print("      输入完成后按 Enter 提交")
        print("-" * 60)

        lines = []
        try:
            while True:
                try:
                    line = input()
                    lines.append(line)
                except EOFError:
                    break
        except KeyboardInterrupt:
            print("\n[INFO] 用户取消输入")
            sys.exit(0)

        user_request = "\n".join(lines).strip()
        return user_request

    def run(self, user_request: Optional[str] = None):
        """
        运行提示词修改流程

        Args:
            user_request: 用户的修改需求（如果为None则交互式输入）
        """
        print("=" * 60)
        print("系统提示词智能修改工具")
        print("=" * 60)

        # 获取当前提示词
        prompt1_path, prompt2_path = self.get_current_prompts()

        print(f"\n当前使用的提示词：")
        print(f"  提示词1（大纲生成）: {prompt1_path}")
        print(f"  提示词2（章节写作）: {prompt2_path}")

        # 获取修改需求
        if not user_request:
            user_request = self.get_user_request()

        if not user_request:
            print("[ERROR] 修改需求不能为空")
            return False

        print(f"\n修改需求: {user_request}")
        print("-" * 60)

        # 修改提示词1
        print(f"\n{'=' * 60}")
        print(f"[1/2] 正在修改提示词1（大纲生成）...")
        print(f"{'=' * 60}")

        try:
            self.backup_prompt(prompt1_path)
            modified_prompt1 = self.modify_prompt(prompt1_path, user_request)
            self.save_prompt(prompt1_path, modified_prompt1)
            print(f"[SUCCESS] 提示词1 修改完成")
        except Exception as e:
            print(f"[ERROR] 提示词1 修改失败: {e}")

        # 修改提示词2
        print(f"\n{'=' * 60}")
        print(f"[2/2] 正在修改提示词2（章节写作）...")
        print(f"{'=' * 60}")

        try:
            self.backup_prompt(prompt2_path)
            modified_prompt2 = self.modify_prompt(prompt2_path, user_request)
            self.save_prompt(prompt2_path, modified_prompt2)
            print(f"[SUCCESS] 提示词2 修改完成")
        except Exception as e:
            print(f"[ERROR] 提示词2 修改失败: {e}")

        print(f"\n{'=' * 60}")
        print("修改完成！")
        print(f"{'=' * 60}")
        print(f"\n原文件已备份至: {self.backup_dir}")
        print(f"修改后的提示词：")
        print(f"  {prompt1_path}")
        print(f"  {prompt2_path}")

        return True


def list_prompts(modifier: PromptModifier):
    """列出所有可用提示词"""
    print("=" * 60)
    print("可用提示词列表")
    print("=" * 60)

    prompts = modifier.list_all_prompts()

    # 分组显示
    prompt1_files = [p for p in prompts if "_1_" in p["name"] or p["name"].startswith("system_prompt_1")]
    prompt2_files = [p for p in prompts if "_2_" in p["name"] or p["name"].startswith("system_prompt_2")]

    print(f"\n--- 大纲生成提示词（system_prompt_1）---")
    for i, p in enumerate(prompt1_files, 1):
        active = " ◀ 当前使用" if p["active"] else ""
        size_kb = p["size"] / 1024
        print(f"  {i}. {p['name']} ({size_kb:.1f}KB){active}")

    print(f"\n--- 章节写作提示词（system_prompt_2）---")
    for i, p in enumerate(prompt2_files, 1):
        active = " ◀ 当前使用" if p["active"] else ""
        size_kb = p["size"] / 1024
        print(f"  {i}. {p['name']} ({size_kb:.1f}KB){active}")

    print(f"\n提示：使用 --switch <1编号> <2编号> 切换提示词")


def switch_prompts(modifier: PromptModifier, idx1: int, idx2: int):
    """切换提示词"""
    prompts = modifier.list_all_prompts()

    prompt1_files = [p for p in prompts if "_1_" in p["name"] or p["name"].startswith("system_prompt_1")]
    prompt2_files = [p for p in prompts if "_2_" in p["name"] or p["name"].startswith("system_prompt_2")]

    if idx1 < 1 or idx1 > len(prompt1_files):
        print(f"[ERROR] 提示词1编号无效，可选范围: 1-{len(prompt1_files)}")
        return

    if idx2 < 1 or idx2 > len(prompt2_files):
        print(f"[ERROR] 提示词2编号无效，可选范围: 1-{len(prompt2_files)}")
        return

    p1 = prompt1_files[idx1 - 1]
    p2 = prompt2_files[idx2 - 1]

    modifier.switch_prompts(p1["path"], p2["path"])
    print("[SUCCESS] 提示词切换完成")


def print_usage():
    """打印使用说明"""
    print("""
系统提示词智能修改工具

用法：
    python modify_prompts.py                     交互式修改当前提示词
    python modify_prompts.py "修改需求"          直接传入修改需求
    python modify_prompts.py --list              列出所有可用提示词
    python modify_prompts.py --switch <1> <2>    切换提示词（按编号）

示例：
    python modify_prompts.py "改为恐怖悬疑风格，强调心理描写"
    python modify_prompts.py --list
    python modify_prompts.py --switch 1 3
""")


def main():
    """主函数"""
    args = sys.argv[1:]

    modifier = PromptModifier()

    # 解析命令行参数
    if len(args) == 0:
        # 无参数，交互式运行
        modifier.run()
    elif args[0] == "--list":
        list_prompts(modifier)
    elif args[0] == "--switch":
        if len(args) < 3:
            print("[ERROR] --switch 需要两个编号参数")
            print("用法: python modify_prompts.py --switch <提示词1编号> <提示词2编号>")
            print("先运行 --list 查看编号")
            sys.exit(1)
        try:
            idx1 = int(args[1])
            idx2 = int(args[2])
            switch_prompts(modifier, idx1, idx2)
        except ValueError:
            print("[ERROR] 编号必须是整数")
            sys.exit(1)
    elif args[0] in ["--help", "-h"]:
        print_usage()
    else:
        # 第一个参数作为修改需求
        user_request = " ".join(args)
        modifier.run(user_request)


if __name__ == "__main__":
    main()
