import sys, os, json
sys.path.insert(0, r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')
os.chdir(r'd:\.pogget\user_storage\u_e7c302\Progames\Trae solo test')

from generate_outline import OutlineGenerator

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

if chapters:
    chapter_prompts = gen.generate_chapter_prompts(outline_text, chapters)
    gen.save_results(outline_text, chapter_prompts)
    print('\n[SUCCESS] 章节提示词重新生成完成！')
else:
    print('[ERROR] 解析失败')
