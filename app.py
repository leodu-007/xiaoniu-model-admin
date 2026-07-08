#!/usr/bin/env python3
"""
Hermes Model Admin Panel
一个可以随意切换大模型、预设 API Key 和 URL 的管理后台
"""

import os
import json
import yaml
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder='static')

CONFIG_PATH = os.path.expanduser('~/.hermes/config.yaml')
ENV_PATH = os.path.expanduser('~/.hermes/.env')

# ============================================================
# 工具函数
# ============================================================

def load_config():
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)

def save_config(cfg):
    with open(CONFIG_PATH, 'w') as f:
        yaml.dump(cfg, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

def load_env():
    """解析 .env 文件，返回 {KEY: VALUE} 字典"""
    env = {}
    if not os.path.exists(ENV_PATH):
        return env
    with open(ENV_PATH) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, val = line.partition('=')
            env[key.strip()] = val.strip()
    return env

def save_env(env_dict):
    """将环境变量写回 .env 文件，保留注释和格式"""
    lines = []
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH) as f:
            lines = f.readlines()
    
    # 更新已有的键，追加新的
    updated_keys = set()
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#') or '=' not in stripped:
            new_lines.append(line)
            continue
        key = stripped.split('=', 1)[0].strip()
        if key in env_dict:
            new_lines.append(f'{key}={env_dict[key]}\n')
            updated_keys.add(key)
        else:
            new_lines.append(line)
    
    # 添加新的键
    for key, val in env_dict.items():
        if key not in updated_keys:
            new_lines.append(f'{key}={val}\n')
    
    with open(ENV_PATH, 'w') as f:
        f.writelines(new_lines)

# 内置标准提供商列表
BUILTIN_PROVIDERS = {
    'deepseek': {
        'name': 'DeepSeek',
        'api_key_env': 'DEEPSEEK_API_KEY',
        'base_url_env': 'DEEPSEEK_BASE_URL',
        'default_base_url': 'https://api.deepseek.com/v1',
        'default_model': 'deepseek-v4-flash',
    },
    'openai': {
        'name': 'OpenAI',
        'api_key_env': 'OPENAI_API_KEY',
        'base_url_env': 'OPENAI_BASE_URL',
        'default_base_url': 'https://api.openai.com/v1',
        'default_model': 'gpt-4o',
    },
    'openrouter': {
        'name': 'OpenRouter',
        'api_key_env': 'OPENROUTER_API_KEY',
        'base_url_env': 'OPENROUTER_BASE_URL',
        'default_base_url': 'https://openrouter.ai/api/v1',
        'default_model': 'anthropic/claude-sonnet-4',
    },
    'anthropic': {
        'name': 'Anthropic',
        'api_key_env': 'ANTHROPIC_API_KEY',
        'base_url_env': 'ANTHROPIC_BASE_URL',
        'default_base_url': 'https://api.anthropic.com/v1',
        'default_model': 'claude-sonnet-4',
    },
    'google': {
        'name': 'Google Gemini',
        'api_key_env': 'GOOGLE_API_KEY',
        'base_url_env': 'GOOGLE_BASE_URL',
        'default_base_url': 'https://generativelanguage.googleapis.com/v1beta/openai',
        'default_model': 'gemini-2.0-flash',
    },
    'xai': {
        'name': 'X.AI (Grok)',
        'api_key_env': 'XAI_API_KEY',
        'base_url_env': 'XAI_BASE_URL',
        'default_base_url': 'https://api.x.ai/v1',
        'default_model': 'grok-3',
    },
    'mistral': {
        'name': 'Mistral',
        'api_key_env': 'MISTRAL_API_KEY',
        'base_url_env': 'MISTRAL_BASE_URL',
        'default_base_url': 'https://api.mistral.ai/v1',
        'default_model': 'mistral-large-latest',
    },
    'minimax': {
        'name': 'MiniMax',
        'api_key_env': 'MINIMAX_API_KEY',
        'base_url_env': 'MINIMAX_BASE_URL',
        'default_base_url': 'https://api.minimax.chat/v1',
        'default_model': 'minimax-m2.5',
    },
}

# 没有 API Key 的标准提供商（需额外配置）
BUILTIN_PROVIDERS_NO_KEY = {
    'ollama': {
        'name': 'Ollama（本地）',
        'base_url_env': 'OLLAMA_BASE_URL',
        'default_base_url': 'http://localhost:11434/v1',
        'default_model': 'llama3',
    },
    'custom': {
        'name': '自定义（Custom）',
        'api_key_env': None,
        'base_url_env': None,
        'default_base_url': '',
        'default_model': '',
    }
}

# ============================================================
# API 路由
# ============================================================

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/config')
def get_config():
    """获取当前模型配置"""
    cfg = load_config()
    model_cfg = cfg.get('model', {})
    env = load_env()
    
    current = {
        'model': model_cfg.get('default', ''),
        'provider': model_cfg.get('provider', ''),
        'base_url': model_cfg.get('base_url', ''),
        'api_key': model_cfg.get('api_key', ''),
    }
    
    return jsonify({'current': current})

@app.route('/api/providers')
def get_providers():
    """获取所有可用的提供商列表（含已配置的 API Key 状态）"""
    cfg = load_config()
    env = load_env()
    
    providers = []
    
    # 内置标准提供商
    for key, info in BUILTIN_PROVIDERS.items():
        api_key = env.get(info['api_key_env'], '')
        base_url = env.get(info['base_url_env'], info['default_base_url'])
        has_key = bool(api_key)
        
        # 检查是否当前正在使用
        is_active = (cfg.get('model', {}).get('provider') == key)
        
        providers.append({
            'id': key,
            'name': info['name'],
            'type': 'builtin',
            'api_key': mask_key(api_key) if api_key else '',
            'api_key_plain': api_key,
            'base_url': base_url,
            'default_model': info['default_model'],
            'has_key': has_key,
            'is_active': is_active,
        })
    
    # 内置无 Key 提供商
    for key, info in BUILTIN_PROVIDERS_NO_KEY.items():
        base_url = env.get(info.get('base_url_env', ''), info['default_base_url'])
        is_active = (cfg.get('model', {}).get('provider') == key)
        providers.append({
            'id': key,
            'name': info['name'],
            'type': 'builtin',
            'api_key': '',
            'api_key_plain': '',
            'base_url': base_url,
            'default_model': info['default_model'],
            'has_key': True,
            'is_active': is_active,
        })
    
    # 自定义提供商
    custom_providers = cfg.get('custom_providers', [])
    for cp in custom_providers:
        name = cp.get('name', '')
        is_active = (cfg.get('model', {}).get('provider') == f'custom:{name}')
        providers.append({
            'id': f'custom:{name}',
            'name': f'{name} (自定义)',
            'type': 'custom',
            'api_key': mask_key(cp.get('api_key', '')),
            'api_key_plain': cp.get('api_key', ''),
            'base_url': cp.get('base_url', ''),
            'default_model': '',
            'has_key': True,
            'is_active': is_active,
        })
    
    return jsonify({'providers': providers})

@app.route('/api/config', methods=['POST'])
def update_config():
    """更新模型配置"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    provider = data.get('provider', '')
    model_name = data.get('model', '')
    base_url = data.get('base_url', '')
    api_key = data.get('api_key', '')
    
    if not provider:
        return jsonify({'error': 'Provider is required'}), 400
    if not model_name:
        return jsonify({'error': 'Model name is required'}), 400
    
    cfg = load_config()
    
    # 更新 model 配置
    if 'model' not in cfg:
        cfg['model'] = {}
    
    cfg['model']['default'] = model_name
    cfg['model']['provider'] = provider
    cfg['model']['base_url'] = base_url
    if api_key:
        cfg['model']['api_key'] = api_key
    elif 'api_key' in cfg.get('model', {}):
        # 如果传空 API key，删除旧的
        del cfg['model']['api_key']
    
    # ====== 同步更新自定义提供商配置（zai 等） ======
    # 提取提供商名称（去掉 custom: 前缀）
    provider_name = provider.replace('custom:', '') if provider.startswith('custom:') else provider
    
    # 特殊处理 zai：如果 provider 是 zai 或 custom:zai，同步更新 custom_providers 中的条目
    if provider_name == 'zai':
        if 'custom_providers' not in cfg:
            cfg['custom_providers'] = []
        
        # 查找或创建 zai 条目
        zai_entry = None
        for cp in cfg['custom_providers']:
            if cp.get('name') == 'zai':
                zai_entry = cp
                break
        
        if zai_entry is None:
            # 创建新的 zai 条目
            zai_entry = {'name': 'zai'}
            cfg['custom_providers'].append(zai_entry)
        
        # 更新 zai 的 base_url（如果有值）
        if base_url:
            zai_entry['base_url'] = base_url
        
        # zai 的 API Key 需要保存到 .env 的 GLM_API_KEY
        if api_key:
            env = {}
            env['GLM_API_KEY'] = api_key
            save_env(env)
        elif 'base_url' in zai_entry and base_url:
            # 如果只更新了 URL，也要保存到自定义配置
            pass
    
    save_config(cfg)
    
    # 如果是内置提供商，同时保存 API Key 到 .env
    if provider in BUILTIN_PROVIDERS and api_key:
        env = {}
        env[BUILTIN_PROVIDERS[provider]['api_key_env']] = api_key
        env[BUILTIN_PROVIDERS[provider]['base_url_env']] = base_url
        save_env(env)
    
    return jsonify({'success': True, 'message': f'已切换到 {provider} / {model_name}'})

@app.route('/api/models')
def get_models():
    """获取各提供商实际可用的模型列表（从API实时拉取）"""
    cfg = load_config()
    env = load_env()
    
    models_map = {}
    
    # ====== 有已知 API 的提供商，实时查询 ======
    
    # Z.AI (GLM)
    zai_key = env.get('GLM_API_KEY', '')
    if zai_key:
        try:
            import urllib.request
            req = urllib.request.Request(
                f'https://api.z.ai/api/paas/v4/models',
                headers={'Authorization': f'Bearer {zai_key}'}
            )
            resp = urllib.request.urlopen(req, timeout=5)
            data = json.loads(resp.read())
            glm_models = [m['id'] for m in data.get('data', [])]
            if glm_models:
                models_map['custom:zai'] = glm_models
                models_map['zai'] = glm_models
        except Exception:
            pass
    
    # ====== 常用内置提供商模型推荐 ======
    models_map['deepseek'] = [
        'deepseek-v4-pro', 'deepseek-v4-flash', 'deepseek-v3', 'deepseek-v2.5',
        'deepseek-r1', 'deepseek-chat'
    ]
    models_map['openai'] = [
        'gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-4',
        'gpt-3.5-turbo', 'o1', 'o3-mini', 'o4-mini'
    ]
    models_map['anthropic'] = [
        'claude-sonnet-4', 'claude-3.5-sonnet', 'claude-3-haiku',
        'claude-opus-4', 'claude-3-opus'
    ]
    models_map['openrouter'] = [
        'anthropic/claude-sonnet-4', 'openai/gpt-4o',
        'google/gemini-2.0-flash', 'mistral/mistral-large',
        'deepseek/deepseek-r1', 'qwen/qwen-2.5-72b'
    ]
    models_map['google'] = [
        'gemini-2.0-flash', 'gemini-2.0-pro', 'gemini-2.5-pro',
        'gemini-1.5-pro', 'gemini-1.5-flash'
    ]
    models_map['xai'] = [
        'grok-3', 'grok-2', 'grok-2-mini', 'grok-vision'
    ]
    models_map['mistral'] = [
        'mistral-large-latest', 'mistral-small-latest',
        'mistral-medium', 'mistral-7b'
    ]
    models_map['minimax'] = [
        'minimax-m2.5', 'minimax-m1', 'minimax-text-01'
    ]
    models_map['ollama'] = [
        'llama3.1:8b', 'llama3.1:70b', 'mistral', 'mixtral:8x7b',
        'qwen2.5:7b', 'qwen2.5:32b', 'gemma2:9b', 'deepseek-r1:7b'
    ]
    
    # 自定义提供商也给个默认建议
    custom_providers = cfg.get('custom_providers', [])
    for cp in custom_providers:
        cid = f'custom:{cp["name"]}'
        if cid not in models_map:
            models_map[cid] = [f'{cp["name"]}-v1', f'{cp["name"]}-latest']
    
    return jsonify({'models': models_map})


@app.route('/api/custom-providers', methods=['POST'])
def add_custom_provider():
    """添加或更新自定义提供商"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    name = data.get('name', '')
    base_url = data.get('base_url', '')
    api_key = data.get('api_key', '')
    
    if not name or not base_url:
        return jsonify({'error': 'Name and Base URL are required'}), 400
    
    cfg = load_config()
    custom_providers = cfg.get('custom_providers', [])
    
    # 查找是否存在
    found = False
    for cp in custom_providers:
        if cp['name'] == name:
            cp['base_url'] = base_url
            if api_key:
                cp['api_key'] = api_key
            found = True
            break
    
    if not found:
        entry = {'name': name, 'base_url': base_url}
        if api_key:
            entry['api_key'] = api_key
        custom_providers.append(entry)
    
    cfg['custom_providers'] = custom_providers
    save_config(cfg)
    
    return jsonify({'success': True, 'message': f'自定义提供商 {name} 已保存'})

@app.route('/api/custom-providers/<name>', methods=['DELETE'])
def delete_custom_provider(name):
    """删除自定义提供商"""
    cfg = load_config()
    custom_providers = cfg.get('custom_providers', [])
    
    cfg['custom_providers'] = [cp for cp in custom_providers if cp.get('name') != name]
    save_config(cfg)
    
    return jsonify({'success': True, 'message': f'自定义提供商 {name} 已删除'})


def mask_key(key):
    """掩码 API Key，只显示前后4位"""
    if not key:
        return ''
    if len(key) <= 8:
        return key[:4] + '****'
    return key[:4] + '****' + key[-4:]


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8686, debug=True)
