#!/usr/bin/env python3
"""启动脚本"""
import os, sys

# 检查依赖
try:
    import yaml
except ImportError:
    os.system('/opt/venv/bin/pip install pyyaml flask 2>/dev/null || pip3 install pyyaml flask 2>/dev/null')

# 创建 static 目录
os.makedirs(os.path.join(os.path.dirname(__file__), 'static'), exist_ok=True)

# 启动
os.chdir(os.path.dirname(__file__))
os.system('python3 app.py')
