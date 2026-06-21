#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试解析逻辑"""
import sys, os
sys.path.insert(0, r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')
os.chdir(r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')

from generate_outline import OutlineGenerator
import json

gen = OutlineGenerator()

with open('novel_outline.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

outline_text = data['outline_text']
chapters = gen.parse_chapters(outline_text)

print(f'\n解析结果: {len(chapters)} 章')
for ch in chapters:
    num = ch['number']
    title = ch['title']
    desc = ch['description'][:80]
    print(f'  第{num}章: {title}')
    print(f'    描述: {desc}...')
