#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_chapters.py - 小说章节生成脚本

功能：
- 调用 ai_client.py
- 读取 generate_outline.py 生成的分章提示词
- 结合 prompt/system_prompt_2.txt 系统提示词
- 逐章生成小说正文
- 每章不超过 2000 字
- 总章节不超过 10 章
- 最终保存到小说主题文件夹

作者：AI Assistant
日期：2026-05-09
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# 导入AI客户端
from ai_client import AIClient


class ChapterGenerator:
    """小说章节生成器"""
    
    def __init__(self, log_callback=None):
        """初始化章节生成器
        
        Args:
            log_callback: 日志回调函数，用于Web界面显示日志
        """
        print("=" * 60)
        print("小说章节生成器")
        print("=" * 60)
        
        self.log_callback = log_callback
        
        # 初始化AI客户端
        self.client = AIClient()
        self.config = self.client.config
        
        # 获取输出配置
        self.max_words_per_chapter = self.config["output_config"]["max_words_per_chapter"]
        
        # 获取脚本所在目录（src目录）
        self.src_dir = Path(__file__).parent.absolute()
        # 项目根目录（src的父目录）
        self.root_dir = self.src_dir.parent
        
        # 存储生成的章节
        self.generated_chapters: List[Dict] = []
        self.novel_theme = ""
        self.output_dir = None
    
    def _log(self, message: str):
        """输出日志（同时打印到控制台和回调）"""
        print(message)
        if self.log_callback:
            self.log_callback(message)
        
    def load_chapter_prompts(self) -> tuple:
        """
        加载章节提示词数据
        
        Returns:
            tuple: (novel_theme, output_dir, chapter_prompts)
        """
        print("\n" + "-" * 60)
        print("正在加载章节提示词...")
        print("-" * 60)
        
        prompts_path = self.src_dir / "chapter_prompts.json"
        
        if not prompts_path.exists():
            print(f"[ERROR] 章节提示词文件不存在: {prompts_path}")
            print("[INFO] 请先运行 generate_outline.py 生成章节提示词")
            raise FileNotFoundError(f"章节提示词文件不存在: {prompts_path}")
        
        with open(prompts_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.novel_theme = data.get("novel_theme", "小说")
        self.output_dir = Path(data.get("output_dir", self.root_dir / self.novel_theme))
        chapter_prompts = data.get("chapters", [])
        
        print(f"[INFO] 小说主题: {self.novel_theme}")
        print(f"[INFO] 输出目录: {self.output_dir}")
        print(f"[INFO] 章节数量: {len(chapter_prompts)}")
        
        return self.novel_theme, self.output_dir, chapter_prompts
    
    def generate_chapter(self, chapter_info: Dict, previous_summary: str = "") -> str:
        """
        生成单个章节
        
        Args:
            chapter_info: 章节信息
            previous_summary: 前文章节摘要
            
        Returns:
            str: 生成的章节正文
        """
        chapter_num = chapter_info["number"]
        chapter_title = chapter_info["title"]
        
        print(f"\n[生成第 {chapter_num} 章] {chapter_title}")
        print("-" * 60)
        
        # 构建用户提示词
        user_prompt = chapter_info.get("prompt", "")
        
        # 如果有前文章节摘要，添加上下文
        if previous_summary:
            user_prompt += f"""

【前文章节摘要】
{previous_summary}

请确保本章与上文衔接自然，保持故事连贯性。"""
        
        # 调用AI生成
        system_prompt_file = self.config["paths"]["system_prompt_2"]
        
        try:
            chapter_content = self.client.generate(system_prompt_file, user_prompt)
            
            # 统计字数
            word_count = len(chapter_content)
            print(f"[INFO] 第 {chapter_num} 章生成完成，字数: {word_count}")
            
            return chapter_content
            
        except Exception as e:
            print(f"[ERROR] 生成第 {chapter_num} 章时出错: {e}")
            raise
    
    def generate_all_chapters(self, chapter_prompts: List[Dict]):
        """
        生成所有章节
        
        Args:
            chapter_prompts: 章节提示词列表
        """
        self._log("\n" + "=" * 60)
        self._log("开始生成章节正文")
        self._log("=" * 60)
        
        total_chapters = len(chapter_prompts)
        previous_summary = ""
        
        for i, chapter_info in enumerate(chapter_prompts, 1):
            self._log(f"\n{'=' * 60}")
            self._log(f"进度: {i}/{total_chapters} ({i/total_chapters*100:.1f}%)")
            self._log(f"正在生成: 第{chapter_info['number']}章 - {chapter_info['title']}")
            self._log("=" * 60)
            
            try:
                # 生成章节
                chapter_content = self.generate_chapter(chapter_info, previous_summary)
                
                # 保存章节信息
                self.generated_chapters.append({
                    "number": chapter_info["number"],
                    "title": chapter_info["title"],
                    "content": chapter_content,
                    "word_count": len(chapter_content)
                })
                
                self._log(f"[OK] 第{chapter_info['number']}章生成完成，字数: {len(chapter_content)}")
                
                # 更新前文章节摘要
                summary = f"第{chapter_info['number']}章《{chapter_info['title']}》: {chapter_info.get('description', '')[:100]}..."
                if len(previous_summary) > 500:
                    previous_summary = summary
                else:
                    previous_summary += "\n" + summary
                
            except KeyboardInterrupt:
                self._log(f"\n[INFO] 用户中断生成")
                self._log(f"[INFO] 已生成 {len(self.generated_chapters)}/{total_chapters} 章")
                break
            except Exception as e:
                self._log(f"\n[ERROR] 生成第 {i} 章时出错: {e}")
                self._log(f"[INFO] 已生成 {len(self.generated_chapters)}/{total_chapters} 章")
                break
        
        self._log(f"\n{'=' * 60}")
        self._log(f"章节生成完成！共生成 {len(self.generated_chapters)} 章")
        self._log(f"{'=' * 60}")
    
    def save_final_novel(self):
        """保存完整小说到小说主题文件夹"""
        if not self.generated_chapters:
            print("[WARNING] 没有可保存的章节")
            return
        
        # 确保输出目录存在
        if self.output_dir:
            self.output_dir.mkdir(exist_ok=True)
        else:
            self.output_dir = self.root_dir / self.novel_theme
            self.output_dir.mkdir(exist_ok=True)
        
        print("\n" + "-" * 60)
        print("正在保存完整小说...")
        print("-" * 60)
        
        # 生成文件路径
        final_path = self.output_dir / "小说正文.txt"
        
        # 构建小说内容
        novel_content = []
        novel_content.append("=" * 60)
        novel_content.append(f"《{self.novel_theme}》")
        novel_content.append("=" * 60)
        novel_content.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        novel_content.append(f"总章节数: {len(self.generated_chapters)}")
        novel_content.append("=" * 60)
        novel_content.append("")
        
        total_words = 0
        
        for chapter in self.generated_chapters:
            novel_content.append(chapter["content"])
            novel_content.append("")
            novel_content.append("-" * 60)
            novel_content.append("")
            total_words += chapter["word_count"]
        
        novel_content.append("")
        novel_content.append("=" * 60)
        novel_content.append("全文完")
        novel_content.append(f"总字数: {total_words}")
        novel_content.append("=" * 60)
        
        # 写入文件
        with open(final_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(novel_content))
        
        print(f"[INFO] 完整小说已保存: {final_path}")
        print(f"[INFO] 总章节数: {len(self.generated_chapters)}")
        print(f"[INFO] 总字数: {total_words}")
    
    def load_outline_from_folder(self, folder_path: str) -> List[Dict]:
        """
        从指定文件夹的小说大纲.txt解析章节信息
        
        Args:
            folder_path: 小说文件夹路径（如 2026-05-10_17-45-19）
            
        Returns:
            List[Dict]: 章节提示词列表
        """
        folder = Path(folder_path)
        outline_path = folder / "小说大纲.txt"
        
        if not outline_path.exists():
            raise FileNotFoundError(f"大纲文件不存在: {outline_path}")
        
        self._log(f"[INFO] 正在读取大纲: {outline_path}")
        
        with open(outline_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析章节列表部分
        chapter_prompts = []
        lines = content.split('\n')
        in_chapter_list = False
        current_chapter = None
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # 检测章节列表区域
            if '章节列表' in line_stripped or '章节规划' in line_stripped:
                in_chapter_list = True
                continue
            
            # 检测其他区域标题（退出章节列表）
            if in_chapter_list and (line_stripped.startswith('#') or line_stripped.startswith('===')):
                if chapter_prompts:
                    in_chapter_list = False
                    continue
            
            if in_chapter_list and ('第' in line_stripped and '章' in line_stripped):
                import re
                match = re.match(r'第\s*(\d+)\s*章[:\s]*(.*)', line_stripped)
                if match:
                    # 保存上一章的描述
                    if current_chapter is not None and current_chapter < len(chapter_prompts):
                        pass
                    
                    chapter_num = int(match.group(1))
                    chapter_title = match.group(2).strip()
                    current_chapter = chapter_num
                    
                    # 收集该章节的描述（后续非空行）
                    description_lines = []
                    for j in range(i + 1, min(i + 10, len(lines))):
                        next_line = lines[j].strip()
                        if not next_line:
                            if description_lines:
                                break
                            continue
                        if re.match(r'第\s*\d+\s*章', next_line):
                            break
                        description_lines.append(next_line)
                    
                    description = '\n'.join(description_lines) if description_lines else chapter_title
                    
                    # 构建章节提示词：包含大纲全文作为上下文
                    prompt = f"""【小说大纲】
{content}

【当前任务】
请根据以上大纲，撰写第{chapter_num}章《{chapter_title}》的正文内容。

【章节描述】
{description}

【写作要求】
1. 严格按照大纲中该章节的设定和情节走向
2. 与前文保持连贯
3. 字数控制在2000字以内
4. 直接输出正文，不要添加"第X章"标题"""

                    chapter_prompts.append({
                        "number": chapter_num,
                        "title": chapter_title,
                        "description": description,
                        "prompt": prompt
                    })
        
        # 如果没解析到，尝试从正文部分提取
        if not chapter_prompts:
            self._log("[INFO] 尝试从正文提取章节信息...")
            import re
            chapter_matches = re.findall(r'第\s*(\d+)\s*章[:\s]*([^\n]*)', content)
            for num, title in chapter_matches:
                chapter_prompts.append({
                    "number": int(num),
                    "title": title.strip() or f"第{num}章",
                    "description": f"第{num}章: {title.strip() or f'第{num}章'}",
                    "prompt": f"请根据以下大纲撰写第{num}章的正文：\n\n{content}\n\n直接输出正文，字数控制在2000字以内。"
                })
        
        self.output_dir = folder
        self.novel_theme = folder.name
        
        self._log(f"[INFO] 解析到 {len(chapter_prompts)} 个章节")
        for ch in chapter_prompts:
            self._log(f"  第{ch['number']}章: {ch['title']}")
        
        return chapter_prompts
    
    def regenerate_from_outline(self, folder_path: str) -> bool:
        """
        基于现有大纲重新生成正文
        
        Args:
            folder_path: 小说文件夹路径
            
        Returns:
            bool: 是否成功
        """
        try:
            self._log("\n" + "=" * 60)
            self._log("基于大纲重新生成正文")
            self._log("=" * 60)
            
            # 从大纲解析章节
            chapter_prompts = self.load_outline_from_folder(folder_path)
            
            if not chapter_prompts:
                self._log("[ERROR] 未能从大纲解析到章节")
                return False
            
            # 清空之前生成的章节
            self.generated_chapters = []
            
            # 生成所有章节
            self.generate_all_chapters(chapter_prompts)
            
            # 保存最终小说
            self.save_final_novel()
            
            self._log("\n" + "=" * 60)
            self._log("正文重新生成完成！")
            self._log("=" * 60)
            
            return True
            
        except Exception as e:
            self._log(f"\n[ERROR] 重新生成失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def run(self):
        """运行完整的章节生成流程"""
        try:
            # 加载章节提示词
            novel_theme, output_dir, chapter_prompts = self.load_chapter_prompts()
            
            if not chapter_prompts:
                print("[ERROR] 没有章节需要生成")
                return False
            
            # 生成所有章节
            self.generate_all_chapters(chapter_prompts)
            
            # 保存最终小说
            self.save_final_novel()
            
            print("\n" + "=" * 60)
            print("小说生成完成！")
            print("=" * 60)
            print(f"\n输出目录: {self.output_dir}")
            print(f"  - 小说大纲.txt")
            print(f"  - 小说正文.txt")
            print("=" * 60)
            
            return True
            
        except FileNotFoundError as e:
            print(f"\n[ERROR] 文件错误: {e}")
            return False
        except Exception as e:
            print(f"\n[ERROR] 生成过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """主函数"""
    generator = ChapterGenerator()
    success = generator.run()
    
    if success:
        print("\n[SUCCESS] 章节生成成功！")
        sys.exit(0)
    else:
        print("\n[FAILED] 章节生成失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
