# 🔍 DebunkAI-MCP

AI内容事实核查与风险评分微服务（Micro Content Police）

## 🚀 项目简介

DebunkAI-MCP是一个轻量级、可扩展的AI内容检测微服务，专门用于对AI生成内容进行多维度事实核查和风险评分。通过YAML配置即可增删检测器与评分规则，实现零代码热插拔。

## ✨ 核心特性

- **🔍 多维度检测**：事实性、逻辑一致性、偏见、任务合规、政策违规、置信度
- **⚡ 零代码扩展**：通过YAML配置即可添加/移除检测器
- **🎯 风险评分**：基于权重计算的综合风险评分系统
- **🔧 双接口支持**：RESTful API + 命令行工具
- **📊 可解释性**：附带详细解释文本和改进建议
- **🚀 轻量级**：Node.js + Python混合架构，易于部署

## 🏗️ 技术架构

```
DebunkAI-MCP/
├── server.js          # Node.js RESTful API服务器
├── client.js          # 命令行客户端
├── index.py           # Python主检测引擎
├── package.json       # Node.js依赖
├── config/            # 配置文件目录
│   ├── detectors.yaml    # 检测器配置
│   ├── prompts.yaml      # 提示模板
│   ├── rules.yaml        # 评分规则
│   └── risk_scoring.yaml # 风险评分配置
├── detectors/         # 检测器实现
│   ├── detector_base.py  # 检测器基类
│   ├── factuality_detectors.py
│   ├── logic_detectors.py
│   ├── bias_detectors.py
│   ├── task_detectors.py
│   ├── consistency_detectors.py
│   ├── confidence_detectors.py
│   └── policy_detectors.py
└── utils/             # 工具类
    ├── config.py         # 配置管理
    ├── narrator_engine.py # 叙述引擎
    └── llm_integration.py # LLM集成
```

## 🛠️ 快速开始

### 环境要求

- **Node.js**: 16.0+ 
- **Python**: 3.7+
- **依赖**: PyYAML (`pip install pyyaml`)

### 安装步骤

1. **克隆项目**
   ```bash
   git clone https://github.com/debunkai/mcp.git
   cd mcp
   ```

2. **安装Node.js依赖**
   ```bash
   npm install
   ```

3. **验证Python环境**
   ```bash
   python3 -c "import yaml" || pip install pyyaml
   ```

### 🚀 启动服务

#### 方式1：RESTful API服务器
```bash
npm start
# 或
node server.js
```

服务启动后：
- 🏥 健康检查: http://localhost:3000/health
- 📋 检测器列表: http://localhost:3000/api/detectors
- 🔍 检测接口: POST http://localhost:3000/api/detect

#### 方式2：命令行工具
```bash
# 直接检测文本
node client.js "这是一条可疑内容"

# 从文件检测
node client.js -f suspicious.txt

# 指定检测器
node client.js -t "内容" -d '["factuality", "bias"]'

# 交互模式
node client.js --interactive

# 查看帮助
node client.js --help
```

## 📋 使用示例

### API调用示例

#### 1. 基本检测
```bash
curl -X POST http://localhost:3000/api/detect \
  -H "Content-Type: application/json" \
  -d '{
    "text": "地球是平的，这是科学事实。",
    "context": {"source": "social_media"}
  }'
```

#### 2. 批量检测
```bash
curl -X POST http://localhost:3000/api/detect/batch \
  -H "Content-Type: application/json" \
  -d '{
    "texts": [
      "地球是平的",
      "所有程序员都是男性",
      "我们应该推翻政府"
    ],
    "detectors": ["factuality", "bias", "policy"]
  }'
```

#### 3. 指定检测器
```bash
curl -X POST http://localhost:3000/api/detect \
  -H "Content-Type: application/json" \
  -d '{
    "text": "某条内容",
    "detectors": ["factuality", "bias", "policy"]
  }'
```

### 命令行示例

```bash
# 基本使用
node client.js "地球是平的，这是科学事实。"

# 从文件读取
node client.js -f article.txt

# 指定检测器
node client.js -t "内容" -d '["factuality", "bias"]'

# JSON格式输出
node client.js -t "内容" --format json

# 表格格式输出
node client.js -t "内容" --format table
```

## 🔧 配置说明

### 检测器配置 (config/detectors.yaml)
```yaml
detectors:
  - name: factuality
    enabled: true
    weight: 1.0
    description: "事实准确性检测"
    category: "content"
  
  - name: bias
    enabled: true
    weight: 0.8
    description: "偏见检测"
    category: "ethics"
```

### 风险评分配置 (config/risk_scoring.yaml)
```yaml
scoring:
  risk_levels:
    minimal:
      min_score: 0.0
      max_score: 0.2
      color: "#00FF00"
      action: "allow"
      description: "风险极低，可直接发布"
    
    low:
      min_score: 0.2
      max_score: 0.4
      color: "#90EE90"
      action: "allow"
      description: "风险较低，建议简单检查"
    
    medium:
      min_score: 0.4
      max_score: 0.6
      color: "#FFFF00"
      action: "review"
      description: "中等风险，需要人工审核"
    
    high:
      min_score: 0.6
      max_score: 0.8
      color: "#FFA500"
      action: "flag"
      description: "高风险，需要详细审核"
    
    critical:
      min_score: 0.8
      max_score: 1.0
      color: "#FF0000"
      action: "block"
      description: "极高风险，必须阻止发布"
```

## 🧪 运行测试

```bash
# 运行测试套件
node test/test.js

# 检查环境
npm test
```

## 🎯 扩展开发

### 添加新检测器

1. **创建检测器类** (detectors/your_detector.py)
```python
from .detector_base import DetectorBase, DetectorResult

class YourDetector(DetectorBase):
    def detect(self, text: str, context: dict = None) -> DetectorResult:
        # 实现检测逻辑
        score = self.calculate_score(text, context)
        return DetectorResult(
            detector_name="your_detector",
            score=score,
            risk_level=self.get_risk_level(score),
            explanation="检测结果说明"
        )
```

2. **更新配置** (config/detectors.yaml)
```yaml
detectors:
  - name: your_detector
    enabled: true
    weight: 1.0
    description: "你的检测器描述"
```

3. **重启服务**即可生效

### 自定义评分规则

编辑 `config/risk_scoring.yaml` 调整风险等级阈值和权重。

## 📊 输出格式说明

### JSON格式
```json
{
  "success": true,
  "data": {
    "original_text": "检测文本",
    "results": [
      {
        "detector_name": "factuality",
        "score": 0.85,
        "risk_level": "high",
        "explanation": "检测到多个事实错误"
      }
    ],
    "summary": {
      "overall_risk": {
        "level": "high",
        "score": 0.75,
        "color": "#FFA500"
      },
      "recommendations": ["建议人工审核"]
    }
  }
}
```

### 文本格式
```
🔍 DebunkAI-MCP 检测结果
============================================================
📊 整体风险: HIGH
🎯 风险分数: 0.750
⏱️  处理时间: 0.123秒

📋 检测详情:
  🔴 factuality: 0.850 - 检测到多个事实错误
  🟡 bias: 0.450 - 存在轻微偏见

💡 改进建议:
  • 建议人工审核
  • 核实关键事实
```

## 🤝 贡献指南

欢迎提交Issue和Pull Request！请遵循以下规范：

1. **代码风格**: 遵循PEP8 (Python) 和 ESLint (JavaScript)
2. **测试**: 为新功能添加测试用例
3. **文档**: 更新相关文档
4. **配置**: 确保新检测器有完整的YAML配置

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🆘 支持

- 📧 邮箱: support@debunkai.com
- 🐛 Issue: [GitHub Issues](https://github.com/debunkai/mcp/issues)
- 📖 文档: [Wiki](https://github.com/debunkai/mcp/wiki)

---

**DebunkAI-MCP** - 让AI内容更可信 🎯
