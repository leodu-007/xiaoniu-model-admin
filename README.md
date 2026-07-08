# 🤖 模型管家 (Model Admin)

一个优雅的 AI 模型切换管理后台。支持一键切换多种大模型提供商，管理 API Key 和 Base URL。

## ✨ 功能

- 🎯 **一键切换模型** — 在 DeepSeek、OpenAI、Anthropic、Google Gemini 等提供商之间无缝切换
- 🔑 **API Key 管理** — 安全存储和管理多个提供商的 API Key
- 🌐 **自定义提供商** — 支持添加任意兼容 OpenAI API 格式的自定义提供商
- 📱 **移动端友好** — 响应式设计，手机电脑都能用
- 🖥️ **轻量后端** — 基于 Flask，部署简单

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install flask pyyaml
```

### 2. 配置提供商

编辑 `~/.hermes/config.yaml`（或首次运行时自动创建）：

```yaml
model:
  default: deepseek-v4-flash
  provider: deepseek
  base_url: https://api.deepseek.com/v1
  api_key: your-api-key-here
```

API Key 也可以通过 `~/.hermes/.env` 文件管理：

```
DEEPSEEK_API_KEY=sk-xxx
OPENAI_API_KEY=sk-xxx
ANTHROPIC_API_KEY=sk-ant-xxx
```

### 3. 启动

```bash
python3 app.py
```

访问 http://localhost:8686

### 4. （可选）配合 Nginx 反向代理

```nginx
location /model-admin/ {
    proxy_pass http://127.0.0.1:8686/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

## 📋 支持的提供商

| 提供商 | ID | 环境变量 |
|---------|-----|---------|
| DeepSeek | `deepseek` | `DEEPSEEK_API_KEY` |
| OpenAI | `openai` | `OPENAI_API_KEY` |
| Anthropic | `anthropic` | `ANTHROPIC_API_KEY` |
| OpenRouter | `openrouter` | `OPENROUTER_API_KEY` |
| Google Gemini | `google` | `GOOGLE_API_KEY` |
| X.AI (Grok) | `xai` | `XAI_API_KEY` |
| Mistral | `mistral` | `MISTRAL_API_KEY` |
| MiniMax | `minimax` | `MINIMAX_API_KEY` |
| Ollama (本地) | `ollama` | `OLLAMA_BASE_URL` |
| 自定义 | `custom` | — |

## 🏗️ 项目结构

```
model-admin/
├── app.py              # Flask 后端
├── start.sh            # 启动脚本
├── static/
│   └── index.html      # 前端页面（单页应用）
├── .gitignore
└── README.md
```

## 📄 开源协议

MIT
