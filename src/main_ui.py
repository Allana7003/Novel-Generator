#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main_ui.py - 小说生成系统Web界面

功能：
1. Web前端配置config.json
2. 根据用户需求调整小说风格（系统提示词）
3. 整合提示词修改、大纲撰写、正文撰写的工作流
4. 在线预览小说大纲和正文

运行：
    python main_ui.py
    访问 http://localhost:5000

作者：AI Assistant
日期：2026-05-09
"""

import json
import os
import sys
import shutil
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# 导入现有模块
from ai_client import AIClient
from generate_outline import OutlineGenerator
from generate_chapters import ChapterGenerator

# 创建Flask应用（templates在src外层的项目根目录下）
SRC_DIR = Path(__file__).parent.absolute()
PROJECT_ROOT = SRC_DIR.parent
app = Flask(__name__, 
            template_folder=str(PROJECT_ROOT / 'templates'),
            static_folder=str(PROJECT_ROOT / 'static'))
CORS(app)

# 全局变量
SCRIPT_DIR = SRC_DIR
CONFIG_PATH = SCRIPT_DIR / "config.json"
PROMPTS_DIR = PROJECT_ROOT / "prompts"
BACKUP_DIR = PROMPTS_DIR / "backup"

# 确保备份目录存在
BACKUP_DIR.mkdir(exist_ok=True)

# 工作流状态
workflow_status = {
    "running": False,
    "stage": "",  # "prompt", "outline", "chapters", "done", "error"
    "progress": 0,
    "message": "",
    "logs": []
}


# ==================== 工具函数 ====================

def load_config() -> Dict:
    """加载配置文件"""
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_config(config: Dict):
    """保存配置文件"""
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=4)


def list_prompts() -> Dict[str, List[Dict]]:
    """列出所有提示词文件"""
    prompts = {"prompt1": [], "prompt2": []}
    
    for f in sorted(PROMPTS_DIR.iterdir()):
        if f.is_file() and f.suffix == '.txt':
            rel_path = f"prompts/{f.name}"
            prompt_info = {
                "name": f.name,
                "path": rel_path,
                "size": f.stat().st_size
            }
            
            if "_1_" in f.name or f.name.startswith("system_prompt_1"):
                prompts["prompt1"].append(prompt_info)
            elif "_2_" in f.name or f.name.startswith("system_prompt_2"):
                prompts["prompt2"].append(prompt_info)
    
    return prompts


def read_prompt(prompt_path: str) -> str:
    """读取提示词内容"""
    full_path = PROJECT_ROOT / prompt_path
    with open(full_path, 'r', encoding='utf-8') as f:
        return f.read()


def save_prompt(prompt_path: str, content: str):
    """保存提示词"""
    full_path = PROJECT_ROOT / prompt_path
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)


def backup_prompt(prompt_path: str) -> str:
    """备份提示词"""
    full_path = PROJECT_ROOT / prompt_path
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = Path(prompt_path).stem + f"_{timestamp}.txt"
    backup_path = BACKUP_DIR / filename
    shutil.copy2(full_path, backup_path)
    return str(backup_path)


def add_log(message: str):
    """添加日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    workflow_status["logs"].append(f"[{timestamp}] {message}")
    # 只保留最近100条日志
    if len(workflow_status["logs"]) > 100:
        workflow_status["logs"] = workflow_status["logs"][-100:]


# ==================== API路由 ====================

@app.route('/api/test-connection', methods=['GET'])
def test_connection():
    """测试API连接"""
    try:
        client = AIClient()
        success = client.test_connection()
        if success:
            return jsonify({"success": True, "message": "连接成功"})
        else:
            return jsonify({"success": False, "error": "连接失败，请检查配置"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置"""
    try:
        config = load_config()
        return jsonify({"success": True, "config": config})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/config', methods=['POST'])
def update_config():
    """更新配置"""
    try:
        data = request.json
        config = load_config()
        
        # 更新配置
        if "ai_config" in data:
            config["ai_config"].update(data["ai_config"])
        if "output_config" in data:
            config["output_config"].update(data["output_config"])
        if "paths" in data:
            config["paths"].update(data["paths"])
        
        save_config(config)
        return jsonify({"success": True, "message": "配置已保存"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts', methods=['GET'])
def get_prompts():
    """获取所有提示词列表"""
    try:
        prompts = list_prompts()
        config = load_config()
        
        # 标记当前使用的提示词
        current_p1 = config["paths"]["system_prompt_1"]
        current_p2 = config["paths"]["system_prompt_2"]
        
        for p in prompts["prompt1"]:
            p["active"] = p["path"] == current_p1
        for p in prompts["prompt2"]:
            p["active"] = p["path"] == current_p2
        
        return jsonify({"success": True, "prompts": prompts})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts/switch', methods=['POST'])
def switch_prompts():
    """切换提示词"""
    try:
        data = request.json
        prompt1_path = data.get("prompt1")
        prompt2_path = data.get("prompt2")
        
        if not prompt1_path or not prompt2_path:
            return jsonify({"success": False, "error": "请选择两个提示词"})
        
        config = load_config()
        config["paths"]["system_prompt_1"] = prompt1_path
        config["paths"]["system_prompt_2"] = prompt2_path
        save_config(config)
        
        return jsonify({"success": True, "message": "提示词已切换"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts/content', methods=['GET'])
def get_prompt_content():
    """获取提示词内容"""
    try:
        prompt_path = request.args.get("path")
        if not prompt_path:
            return jsonify({"success": False, "error": "缺少路径参数"})
        
        content = read_prompt(prompt_path)
        return jsonify({"success": True, "content": content})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts/content', methods=['POST'])
def update_prompt_content():
    """更新提示词内容"""
    try:
        data = request.json
        prompt_path = data.get("path")
        content = data.get("content")
        
        if not prompt_path or content is None:
            return jsonify({"success": False, "error": "缺少参数"})
        
        # 备份原文件
        backup_prompt(prompt_path)
        
        # 保存新内容
        save_prompt(prompt_path, content)
        
        return jsonify({"success": True, "message": "提示词已保存"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts/create', methods=['POST'])
def create_prompt():
    """新建系统提示词"""
    try:
        data = request.json
        prompt_type = data.get("type", "1")  # "1" 或 "2"
        name = data.get("name", "")
        content = data.get("content", "")
        mode = data.get("mode", "manual")  # "manual" 或 "ai"

        if not name:
            return jsonify({"success": False, "error": "请输入提示词名称"})

        # 安全检查文件名
        safe_name = Path(name).name  # 防止路径穿越
        if not safe_name.endswith('.txt'):
            safe_name += '.txt'

        # 目标路径：prompt/ 目录下
        target_path = PROMPTS_DIR / safe_name

        if target_path.exists():
            return jsonify({"success": False, "error": f"文件已存在: {safe_name}"})

        if mode == "ai":
            # AI生成模式：根据需求描述生成提示词
            if not content:
                return jsonify({"success": False, "error": "请输入需求描述"})

            client = AIClient()
            type_label = "大纲生成" if prompt_type == "1" else "章节写作"
            type_desc = "大纲和世界观" if prompt_type == "1" else "章节正文"

            generate_prompt = f"""你是一位专业的小说创作系统提示词编写专家。
请根据以下需求描述，创作一个全新的、完整的{type_label}系统提示词。

【用户的风格需求】
{content}

【重要说明】
- 你需要根据用户的需求，创作一个全新的系统提示词
- 不需要对人物设定和情节走向有过多的限制
- 提示词应该包含：小说主题、写作风格、输出要求等
- 提示词将用于指导AI生成小说的{type_desc}

【输出要求】
1. 直接输出完整的系统提示词内容
2. 不要添加任何解释、说明或markdown代码块标记
3. 提示词应该专业、详细、可直接使用"""

            content = client.chat("你是一位专业的系统提示词编写专家。", generate_prompt)

        # 保存文件
        with open(target_path, 'w', encoding='utf-8') as f:
            f.write(content)

        # 自动切换到新提示词
        config = load_config()
        rel_path = f"prompts/{safe_name}"
        if prompt_type == "1":
            config["paths"]["system_prompt_1"] = rel_path
        else:
            config["paths"]["system_prompt_2"] = rel_path
        save_config(config)

        return jsonify({"success": True, "message": f"提示词 {safe_name} 创建成功，已自动切换"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/prompts/modify', methods=['POST'])
def modify_prompts_ai():
    """使用AI修改提示词"""
    try:
        data = request.json
        user_request = data.get("request")
        modify_prompt1 = data.get("modify_prompt1", True)
        modify_prompt2 = data.get("modify_prompt2", True)
        
        if not user_request:
            return jsonify({"success": False, "error": "请输入修改需求"})
        
        if not modify_prompt1 and not modify_prompt2:
            return jsonify({"success": False, "error": "请至少选择一个提示词"})
        
        config = load_config()
        
        # AI修改提示词
        client = AIClient()
        
        meta_prompt = """你是一位专业的小说创作系统提示词优化专家。
请根据以下需求描述，创作贴合用户需求的系统提示词。

【重要说明】
- 你需要根据用户的需求，优化系统提示词的小说主题、写作风格、输出要求

【输出要求】
1. 直接输出完整的系统提示词内容
2. 不要添加任何解释、说明或markdown代码块标记
3. 提示词应该专业、详细、可直接使用"""

        modified = []
        
        # 修改提示词1
        if modify_prompt1:
            prompt1_path = config["paths"]["system_prompt_1"]
            original1 = read_prompt(prompt1_path)
            user_prompt1 = f"当前提示词：\n{original1}\n\n修改需求：{user_request}"
            modified1 = client.chat(meta_prompt, user_prompt1)
            backup_prompt(prompt1_path)
            save_prompt(prompt1_path, modified1)
            modified.append("Prompt 1")
        
        # 修改提示词2
        if modify_prompt2:
            prompt2_path = config["paths"]["system_prompt_2"]
            original2 = read_prompt(prompt2_path)
            user_prompt2 = f"当前提示词：\n{original2}\n\n修改需求：{user_request}"
            modified2 = client.chat(meta_prompt, user_prompt2)
            backup_prompt(prompt2_path)
            save_prompt(prompt2_path, modified2)
            modified.append("Prompt 2")
        
        return jsonify({"success": True, "message": f"{'、'.join(modified)} 修改完成"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/workflow/status', methods=['GET'])
def get_workflow_status():
    """获取工作流状态"""
    return jsonify({"success": True, **workflow_status})


@app.route('/api/regenerate', methods=['POST'])
def regenerate_novel():
    """基于现有大纲重新生成正文"""
    global workflow_status
    
    if workflow_status["running"]:
        return jsonify({"success": False, "error": "工作流正在运行中"})
    
    data = request.json
    folder = data.get("folder", "")
    
    if not folder:
        return jsonify({"success": False, "error": "请选择小说目录"})
    
    # 检查大纲文件是否存在
    folder_path = Path(folder)
    outline_path = folder_path / "小说大纲.txt"
    if not outline_path.exists():
        return jsonify({"success": False, "error": f"该目录下没有小说大纲.txt"})
    
    # 重置状态
    workflow_status = {
        "running": True,
        "stage": "regenerate",
        "progress": 0,
        "message": "正在准备重新生成...",
        "logs": []
    }
    
    # 在后台线程运行重新生成
    thread = threading.Thread(target=run_regenerate, args=(folder,))
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "重新生成已启动"})


def run_regenerate(folder_path: str):
    """运行重新生成工作流"""
    global workflow_status
    
    try:
        add_log("=" * 50)
        add_log("基于大纲重新生成正文")
        add_log("=" * 50)
        add_log(f"目标文件夹: {folder_path}")
        
        # 阶段：解析大纲
        workflow_status["stage"] = "parse"
        workflow_status["message"] = "正在解析大纲..."
        workflow_status["progress"] = 10
        add_log("-" * 40)
        add_log("[阶段1] 解析大纲文件")
        
        # 阶段：生成章节
        workflow_status["stage"] = "chapters"
        workflow_status["message"] = "正在生成章节..."
        workflow_status["progress"] = 30
        add_log("-" * 40)
        add_log("[阶段2] 开始生成章节")
        
        chapter_gen = ChapterGenerator(log_callback=add_log)
        success = chapter_gen.regenerate_from_outline(folder_path)
        
        if success:
            workflow_status["stage"] = "done"
            workflow_status["message"] = "正文重新生成完成！"
            workflow_status["progress"] = 100
            workflow_status["running"] = False
            add_log("-" * 40)
            add_log("重新生成完成！")
            add_log("=" * 50)
        else:
            workflow_status["stage"] = "error"
            workflow_status["message"] = "重新生成失败"
            workflow_status["running"] = False
            add_log("[ERROR] 重新生成失败")
            
    except Exception as e:
        workflow_status["stage"] = "error"
        workflow_status["message"] = f"错误: {str(e)}"
        workflow_status["running"] = False
        add_log(f"[ERROR] 重新生成失败: {e}")
        import traceback
        add_log(traceback.format_exc())


@app.route('/api/workflow/start', methods=['POST'])
def start_workflow():
    """启动完整工作流"""
    global workflow_status
    
    if workflow_status["running"]:
        return jsonify({"success": False, "error": "工作流正在运行中"})
    
    data = request.json
    user_idea = data.get("idea", "")
    modify_request = data.get("modify_request", "")
    
    if not user_idea:
        return jsonify({"success": False, "error": "请输入小说创意"})
    
    # 重置状态
    workflow_status = {
        "running": True,
        "stage": "init",
        "progress": 0,
        "message": "正在初始化...",
        "logs": []
    }
    
    # 在后台线程运行工作流
    thread = threading.Thread(target=run_workflow, args=(user_idea, modify_request))
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "工作流已启动"})


def run_workflow(user_idea: str, modify_request: str = ""):
    """运行完整工作流"""
    global workflow_status
    
    try:
        add_log("=" * 50)
        add_log("工作流启动")
        add_log(f"小说创意长度: {len(user_idea)} 字符")
        add_log(f"提示词修改需求: {modify_request[:50] + '...' if len(modify_request) > 50 else modify_request or '无'}")
        
        # 阶段1：修改提示词（如果有需求）
        if modify_request:
            workflow_status["stage"] = "prompt"
            workflow_status["message"] = "正在修改提示词..."
            workflow_status["progress"] = 10
            add_log("-" * 40)
            add_log("[阶段1] 开始修改提示词")
            
            try:
                client = AIClient()
                config = load_config()
                
                add_log(f"API类型: {client.api_type}")
                add_log(f"API地址: {client.api_url}")
                add_log(f"模型: {client.model}")
                
                meta_prompt = """你是一位专业的系统提示词优化专家。
根据用户的修改需求，对现有系统提示词进行修改。
保留原有结构，只修改相关部分。
直接输出修改后的完整提示词。"""
                
                prompt1_path = config["paths"]["system_prompt_1"]
                prompt2_path = config["paths"]["system_prompt_2"]
                add_log(f"提示词1路径: {prompt1_path}")
                add_log(f"提示词2路径: {prompt2_path}")
                
                add_log("正在修改提示词1...")
                original1 = read_prompt(prompt1_path)
                add_log(f"  原提示词1长度: {len(original1)} 字符")
                modified1 = client.chat(meta_prompt, f"当前提示词：\n{original1}\n\n修改需求：{modify_request}")
                add_log(f"  新提示词1长度: {len(modified1)} 字符")
                backup_prompt(prompt1_path)
                save_prompt(prompt1_path, modified1)
                add_log("提示词1修改完成")
                
                add_log("正在修改提示词2...")
                original2 = read_prompt(prompt2_path)
                add_log(f"  原提示词2长度: {len(original2)} 字符")
                modified2 = client.chat(meta_prompt, f"当前提示词：\n{original2}\n\n修改需求：{modify_request}")
                add_log(f"  新提示词2长度: {len(modified2)} 字符")
                backup_prompt(prompt2_path)
                save_prompt(prompt2_path, modified2)
                add_log("提示词2修改完成")
                
            except Exception as e:
                add_log(f"[ERROR] 提示词修改失败: {e}")
                import traceback
                add_log(traceback.format_exc())
        
        # 阶段2：生成大纲
        workflow_status["stage"] = "outline"
        workflow_status["message"] = "正在生成大纲..."
        workflow_status["progress"] = 30
        add_log("-" * 40)
        add_log("[阶段2] 开始生成大纲")
        
        generator = OutlineGenerator()
        add_log(f"大纲生成器初始化完成")
        add_log(f"最大章节数: {generator.max_chapters}")
        add_log(f"src目录: {generator.src_dir}")
        add_log(f"根目录: {generator.root_dir}")
        
        # 直接调用内部方法
        add_log("调用AI生成大纲...")
        outline_text = generator.generate_outline(user_idea)
        add_log(f"大纲生成完成，长度: {len(outline_text)} 字符")
        
        add_log("解析章节信息...")
        chapters = generator.parse_chapters(outline_text)
        add_log(f"解析到 {len(chapters)} 个章节")
        
        if not chapters:
            add_log("[ERROR] 大纲解析失败，未识别到章节")
            raise Exception("大纲解析失败，未识别到章节")
        
        for i, ch in enumerate(chapters):
            add_log(f"  第{ch['number']}章: {ch['title']}")
        
        add_log("生成章节提示词...")
        chapter_prompts = generator.generate_chapter_prompts(outline_text, chapters)
        
        add_log("保存大纲结果...")
        generator.save_results(outline_text, chapter_prompts)
        add_log(f"输出目录: {generator.output_dir}")
        add_log(f"大纲生成完成，共{len(chapters)}章")
        
        # 阶段3：生成章节
        workflow_status["stage"] = "chapters"
        workflow_status["message"] = "正在生成章节..."
        workflow_status["progress"] = 50
        add_log("-" * 40)
        add_log("[阶段3] 开始生成章节")
        
        chapter_gen = ChapterGenerator(log_callback=add_log)
        novel_theme, output_dir, chapter_prompts_loaded = chapter_gen.load_chapter_prompts()
        add_log(f"小说主题: {novel_theme}")
        add_log(f"输出目录: {output_dir}")
        add_log(f"待生成章节数: {len(chapter_prompts_loaded)}")
        
        chapter_gen.generate_all_chapters(chapter_prompts_loaded)
        
        add_log("保存完整小说...")
        chapter_gen.save_final_novel()
        add_log("章节生成完成")
        
        # 完成
        workflow_status["stage"] = "done"
        workflow_status["message"] = "小说生成完成！"
        workflow_status["progress"] = 100
        workflow_status["running"] = False
        add_log("-" * 40)
        add_log("工作流完成！")
        add_log("=" * 50)
        
    except Exception as e:
        workflow_status["stage"] = "error"
        workflow_status["message"] = f"错误: {str(e)}"
        workflow_status["running"] = False
        add_log(f"[ERROR] 工作流失败: {e}")
        import traceback
        add_log(traceback.format_exc())


@app.route('/api/preview/folders', methods=['GET'])
def preview_folders():
    """扫描所有生成记录文件夹"""
    try:
        root_dir = SCRIPT_DIR.parent
        folders = []
        
        for d in sorted(root_dir.iterdir(), reverse=True):
            if d.is_dir() and d.name not in ('src', 'templates', '__pycache__', 'prompts'):
                # 检查是否包含小说文件
                has_outline = (d / "小说大纲.txt").exists()
                has_novel = (d / "小说正文.txt").exists()
                if has_outline or has_novel:
                    files = []
                    if has_outline:
                        files.append("小说大纲")
                    if has_novel:
                        files.append("小说正文")
                    folders.append({
                        "name": f"{d.name}（{', '.join(files)}）",
                        "path": str(d)
                    })
        
        return jsonify({"success": True, "folders": folders})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/preview/outline', methods=['GET'])
def preview_outline():
    """预览大纲"""
    try:
        # 优先使用指定的文件夹
        folder = request.args.get("folder", "")
        if folder:
            outline_path = Path(folder) / "小说大纲.txt"
        else:
            # 从 chapter_prompts.json 获取输出目录
            prompts_path = SCRIPT_DIR / "chapter_prompts.json"
            if prompts_path.exists():
                with open(prompts_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                output_dir = Path(data.get("output_dir", ""))
                outline_path = output_dir / "小说大纲.txt"
            else:
                outline_path = SCRIPT_DIR / "novel_outline.txt"
        
        if not outline_path.exists():
            return jsonify({"success": False, "error": "大纲文件不存在，请先生成"})
        
        with open(outline_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return jsonify({"success": True, "content": content})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/preview/novel', methods=['GET'])
def preview_novel():
    """预览小说正文"""
    try:
        # 优先使用指定的文件夹
        folder = request.args.get("folder", "")
        if folder:
            novel_path = Path(folder) / "小说正文.txt"
        else:
            # 从 chapter_prompts.json 获取输出目录
            prompts_path = SCRIPT_DIR / "chapter_prompts.json"
            if prompts_path.exists():
                with open(prompts_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                output_dir = Path(data.get("output_dir", ""))
                novel_path = output_dir / "小说正文.txt"
            else:
                config = load_config()
                novel_path = SCRIPT_DIR / config["output_config"].get("final_novel_file", "完整小说.txt")
        
        if not novel_path.exists():
            return jsonify({"success": False, "error": "小说文件不存在，请先生成"})
        
        with open(novel_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return jsonify({"success": True, "content": content})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route('/api/preview/chapters', methods=['GET'])
def preview_chapters():
    """预览章节列表"""
    try:
        # 优先从 chapter_prompts.json 读取
        prompts_path = SCRIPT_DIR / "chapter_prompts.json"
        if prompts_path.exists():
            with open(prompts_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            chapters = data.get("chapters", [])
            metadata = {
                "novel_theme": data.get("novel_theme", ""),
                "output_dir": data.get("output_dir", "")
            }
        else:
            # 兼容旧路径
            chapters_path = SCRIPT_DIR / "novel_chapters.json"
            if not chapters_path.exists():
                return jsonify({"success": False, "error": "章节文件不存在"})
            
            with open(chapters_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            chapters = data.get("chapters", [])
            metadata = data.get("metadata", {})
        
        return jsonify({
            "success": True, 
            "chapters": chapters,
            "metadata": metadata
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


# ==================== 主函数 ====================

def main():
    """主函数"""
    print("=" * 60)
    print("小说生成系统 Web界面")
    print("=" * 60)
    print(f"访问地址: http://localhost:5000")
    print("按 Ctrl+C 停止服务")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)


if __name__ == "__main__":
    main()
