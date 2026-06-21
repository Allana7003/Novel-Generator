#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_outline.py - 小说大纲生成脚本

功能：
- 调用 ai_client.py 和 prompt/system_prompt_1.txt
- 根据用户输入生成：小说大纲、人物设定、世界观
- 自动将大纲拆分为最多10个章节的写作提示词
- 输出保存到 src 外部的小说主题文件夹

作者：AI Assistant
日期：2026-05-09
"""

import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# 导入AI客户端
from ai_client import AIClient


class OutlineGenerator:
    """小说大纲生成器"""
    
    def __init__(self):
        """初始化大纲生成器"""
        print("=" * 60)
        print("小说大纲生成器")
        print("=" * 60)
        
        # 初始化AI客户端
        self.client = AIClient()
        self.config = self.client.config
        
        # 获取输出配置
        self.max_chapters = self.config["output_config"]["max_chapters"]
        
        # 获取脚本所在目录（src目录）
        self.src_dir = Path(__file__).parent.absolute()
        # 项目根目录（src的父目录）
        self.root_dir = self.src_dir.parent
        
        # 小说主题（用户输入的第一行）
        self.novel_theme = ""
        # 输出文件夹名称为日期时间 YYYY-MM-DD_HH-MM-SS
        self.folder_name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.output_dir = None
        
    def get_user_input(self) -> str:
        """获取用户的创意输入"""
        print("\n请输入您的小说创意（可以包括：主题、主角、世界观、关键情节等）：")
        print("提示：输入完成后按 Ctrl+Z（Windows）或 Ctrl+D（Linux/Mac）结束输入")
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
        
        user_input = "\n".join(lines).strip()
        
        if not user_input:
            print("[WARNING] 输入为空，使用默认测试内容")
            user_input = "请创作一个科幻悬疑小说"
        
        # 提取小说主题（第一行或前20个字符）
        first_line = lines[0] if lines else user_input[:20]
        # 清理文件名中的非法字符
        self.novel_theme = re.sub(r'[\\/:*?"<>|]', '', first_line[:30]).strip()
        if not self.novel_theme:
            self.novel_theme = "小说"
        
        print(f"\n[INFO] 已接收输入，长度: {len(user_input)} 字符")
        print(f"[INFO] 输出文件夹: {self.folder_name}")
        return user_input
    
    def generate_outline(self, user_input: str) -> str:
        """调用AI生成小说大纲"""
        print("\n" + "-" * 60)
        print("[步骤 1/3] 正在生成小说大纲、人物设定和世界观...")
        print("-" * 60)
        
        user_prompt = f"""请根据以下创意输入，生成完整的小说创作蓝图：

【用户创意】
{user_input}

请按照系统提示词的要求，输出包含世界观设定、人物设定和剧情大纲的完整方案。
特别注意：
1. 分章规划请将故事拆分为最多 {self.max_chapters} 个章节
2. 每个章节需要包含：章节编号、章节标题、核心事件简述
3. 确保章节之间有清晰的逻辑递进关系
"""
        
        system_prompt_file = self.config["paths"]["system_prompt_1"]
        outline_text = self.client.generate(system_prompt_file, user_prompt)
        
        print("[INFO] 大纲生成完成")
        return outline_text
    
    def _clean_markdown(self, text: str) -> str:
        """清理Markdown格式符号"""
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        return text
    
    def parse_chapters(self, outline_text: str) -> List[Dict]:
        """从大纲文本中解析章节信息"""
        print("\n" + "-" * 60)
        print("[步骤 2/3] 正在解析章节信息...")
        print("-" * 60)
        
        chapters = []
        
        # 策略1: 匹配Markdown表格中的章节
        table_row_pattern = r'\|\s*\*{0,2}第(\d+)章\*{0,2}\s*\|\s*\*{0,2}(.+?)\*{0,2}\s*\|\s*(.+?)\s*\|'
        table_matches = re.findall(table_row_pattern, outline_text)
        
        if table_matches:
            print("[INFO] 通过Markdown表格解析章节")
            for match in table_matches[:self.max_chapters]:
                chapter_num = int(match[0])
                chapter_title = self._clean_markdown(match[1].strip())
                chapter_desc = self._clean_markdown(match[2].strip())
                
                if chapter_title in ['标题', '章节', '核心事件简述', '核心事件']:
                    continue
                
                chapters.append({
                    "number": chapter_num,
                    "title": chapter_title,
                    "description": chapter_desc
                })
        
        # 策略2: 匹配"第X章 标题"格式
        if not chapters:
            print("[INFO] 尝试通过文本格式解析章节...")
            pattern = r'第(\d+)章[：:\s]*([^\n]+)\n+([^\n#]+?)(?=\n第\d+章|\n##|\n---|\Z)'
            matches = re.findall(pattern, outline_text, re.DOTALL)
            
            if matches:
                for match in matches[:self.max_chapters]:
                    chapter_num = int(match[0])
                    chapter_title = self._clean_markdown(match[1].strip())
                    chapter_desc = self._clean_markdown(match[2].strip())
                    
                    if any(kw in chapter_title for kw in ['炼气', '筑基', '金丹', '元婴', '化神', '大乘']):
                        continue
                    
                    chapters.append({
                        "number": chapter_num,
                        "title": chapter_title,
                        "description": chapter_desc
                    })
        
        # 策略3: 使用AI辅助解析
        if not chapters:
            print("[INFO] 使用AI辅助解析章节...")
            chapters = self._parse_with_ai(outline_text)
        
        chapters = chapters[:self.max_chapters]
        
        print(f"[INFO] 成功解析 {len(chapters)} 个章节")
        for ch in chapters:
            print(f"  - 第{ch['number']}章: {ch['title']}")
        
        return chapters
    
    def _parse_with_ai(self, outline_text: str) -> List[Dict]:
        """使用AI辅助解析章节信息"""
        parse_prompt = f"""请从以下小说大纲中提取章节信息，并以JSON格式返回。

【大纲文本】
{outline_text}

请提取最多 {self.max_chapters} 个章节，返回格式如下：
[
    {{
        "number": 1,
        "title": "章节标题",
        "description": "章节核心事件描述"
    }},
    ...
]

只返回JSON数组，不要其他说明文字。"""
        
        try:
            response = self.client.chat(
                "你是一个专业的文本解析助手，擅长从文本中提取结构化信息。",
                parse_prompt
            )
            
            json_text = re.sub(r'```json\s*|\s*```', '', response)
            chapters = json.loads(json_text)
            
            return chapters
        except Exception as e:
            print(f"[WARNING] AI解析失败: {e}")
            return [
                {"number": i, "title": f"第{i}章", "description": "待生成"}
                for i in range(1, min(6, self.max_chapters + 1))
            ]
    
    def generate_chapter_prompts(self, outline_text: str, chapters: List[Dict]) -> List[Dict]:
        """为每个章节生成详细的写作提示词"""
        print("\n" + "-" * 60)
        print("[步骤 3/3] 正在生成各章节的写作提示词...")
        print("-" * 60)
        
        max_words = self.config["output_config"]["max_words_per_chapter"]
        chapter_prompts = []
        
        for i, chapter in enumerate(chapters, 1):
            print(f"[INFO] 生成第 {i}/{len(chapters)} 章的提示词...")
            
            prompt = f"""【小说大纲】
{outline_text}

【当前章节信息】
- 章节编号：第{chapter['number']}章
- 章节标题：{chapter['title']}
- 核心事件：{chapter['description']}

【写作要求】
1. 本章必须围绕上述核心事件展开
2. 确保与前后章节的逻辑连贯
3. 展现人物性格和成长
4. 营造科幻悬疑的氛围
5. 字数控制在{max_words}字以内

请根据以上信息，撰写本章的完整正文。"""
            
            chapter_prompts.append({
                "number": chapter["number"],
                "title": chapter["title"],
                "description": chapter["description"],
                "prompt": prompt
            })
        
        print(f"[INFO] 完成 {len(chapter_prompts)} 个章节的提示词生成")
        return chapter_prompts
    
    def save_results(self, outline_text: str, chapter_prompts: List[Dict]):
        """保存生成结果到日期文件夹"""
        print("\n" + "-" * 60)
        print("正在保存结果...")
        print("-" * 60)
        
        # 在 src 外部创建日期文件夹
        self.output_dir = self.root_dir / self.folder_name
        self.output_dir.mkdir(exist_ok=True)
        
        print(f"[INFO] 输出目录: {self.output_dir}")
        
        # 保存小说大纲.txt
        outline_path = self.output_dir / "小说大纲.txt"
        with open(outline_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("小说大纲\n")
            f.write("=" * 60 + "\n\n")
            f.write(outline_text)
            f.write("\n\n" + "=" * 60 + "\n")
            f.write("章节列表\n")
            f.write("=" * 60 + "\n\n")
            
            for ch in chapter_prompts:
                f.write(f"第{ch['number']}章: {ch['title']}\n")
                f.write(f"描述: {ch['description']}\n\n")
        
        print(f"[INFO] 小说大纲已保存: {outline_path}")
        
        # 同时保存JSON格式的章节提示词（供 generate_chapters.py 使用）
        prompts_path = self.src_dir / "chapter_prompts.json"
        prompts_data = {
            "novel_theme": self.novel_theme,
            "folder_name": self.folder_name,
            "output_dir": str(self.output_dir),
            "chapters": chapter_prompts
        }
        
        with open(prompts_path, 'w', encoding='utf-8') as f:
            json.dump(prompts_data, f, ensure_ascii=False, indent=2)
        
        print(f"[INFO] 章节提示词已保存: {prompts_path}")
    
    def run(self):
        """运行完整的大纲生成流程"""
        try:
            # 1. 获取用户输入
            user_input = self.get_user_input()
            
            # 2. 生成大纲
            outline_text = self.generate_outline(user_input)
            
            # 3. 解析章节
            chapters = self.parse_chapters(outline_text)
            
            if not chapters:
                print("[ERROR] 未能从大纲中解析出章节信息")
                return False
            
            # 4. 生成章节提示词
            chapter_prompts = self.generate_chapter_prompts(outline_text, chapters)
            
            # 5. 保存结果
            self.save_results(outline_text, chapter_prompts)
            
            print("\n" + "=" * 60)
            print("大纲生成完成！")
            print("=" * 60)
            print(f"\n输出目录: {self.output_dir}")
            print(f"  - 小说大纲.txt")
            print(f"\n共生成 {len(chapter_prompts)} 个章节")
            print("\n下一步：运行 generate_chapters.py 生成章节正文")
            print("=" * 60)
            
            return True
            
        except Exception as e:
            print(f"\n[ERROR] 生成过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """主函数"""
    generator = OutlineGenerator()
    success = generator.run()
    
    if success:
        print("\n[SUCCESS] 大纲生成成功！")
        sys.exit(0)
    else:
        print("\n[FAILED] 大纲生成失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
