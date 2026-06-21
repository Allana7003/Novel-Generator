#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用已有大纲重新生成章节提示词"""
import sys, os, json
sys.path.insert(0, r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')
os.chdir(r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')

from generate_outline import OutlineGenerator

gen = OutlineGenerator()

# 读取已生成的大纲
with open('novel_outline.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

outline_text = data['outline_text']

# 解析章节
chapters = gen.parse_chapters(outline_text)

if chapters:
    # 生成章节提示词
    chapter_prompts = gen.generate_chapter_prompts(outline_text, chapters)
    
    # 保存结果
    gen.save_results(outline_text, chapter_prompts)
    print('\n[SUCCESS] 章节提示词重新生成完成！')
else:
    print('[ERROR] 解析失败')
