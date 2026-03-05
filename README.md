# DocMind - 智能文档处理助手

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**DocMind** 是一个使用 LLM 的智能文档处理助手，可以自动从各种文档中提取结构化数据。

## ✨ 功能特性

- 📄 **多格式支持** - PDF、Word、Excel、图片 (OCR)、文本文件
- 🏷️ **自动分类** - 自动识别发票、合同、账单、通知等文档类型
- 📊 **信息提取** - 提取金额、日期、单位名称等关键字段
- 📥 **批量处理** - 一次性处理整个文件夹的文档
- 💾 **多格式导出** - 导出为 JSON、CSV、Excel、Markdown
- 🔒 **本地处理** - 文档内容可选本地处理，保护隐私

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/whilelan/docmind.git
cd docmind

# 安装依赖
pip install -e .

# 或直接安装
pip install docmind
```

### 基础使用

```bash
# 处理单个文档
docmind process invoice.pdf

# 处理并导出为 Excel
docmind process invoice.pdf -o result.xlsx -f excel

# 批量处理整个目录
docmind batch ./documents -r -o export.csv

# 查看统计信息
docmind stats
```

### Python API

```python
from docmind import DocumentProcessor, DataExporter

# 初始化处理器
processor = DocumentProcessor()

# 处理单个文档
result = processor.process("invoice.pdf")

if result.success:
    print(f"文档类型：{result.metadata.document_type.value}")
    print(f"提取数据：{result.extracted_data.to_dict()}")

# 批量处理
results = processor.process_directory("./documents")

# 导出结果
exporter = DataExporter()
exporter.export(results, format="excel", output_file="output.xlsx")
```

## 📋 支持的文档类型

| 类型 | 描述 | 提取字段示例 |
|------|------|-------------|
| 📝 发票 (invoice) | 增值税发票、电子发票 | 发票号码、金额、税额、购买方、销售方 |
| 🧾 收据/账单 (receipt) | 收款收据、缴费通知 | 金额、付款人、收款人、日期 |
| 📑 合同 (contract) | 各类合同、协议 | 合同金额、甲方乙方、履行期限 |
| 📊 对账单 (statement) | 银行对账单、往来对账 | 期初余额、本期收支、期末余额 |
| 📢 通知 (notice) | 公司公告、部门通知 | 发布日期、截止日、联系人 |
| 📄 报告 (report) | 分析报告、总结报告 | 关键数据、主要结论 |
| 📋 表格 (form) | 申请表、登记表 | 申请人、申请事项、审批结果 |
| ✉️ 信件 (letter) | 商务信函 | 发信人、收信人、主要事项 |

## 🔧 配置

### 环境变量

```bash
# 设置 LLM API Key（可选，用于增强提取）
export ANTHROPIC_API_KEY="your-api-key"
```

如果不设置 API Key，DocMind 将使用基于规则的提取模式（适用于发票金额、日期等）。

## 📊 导出格式

### JSON 导出
```json
[
  {
    "filename": "invoice_001.pdf",
    "document_type": "invoice",
    "extracted_data": {
      "summary": "增值税电子普通发票",
      "amount": 1234.56,
      "currency": "CNY",
      "date": "2025-03-01",
      "vendor_name": "某某科技有限公司"
    }
  }
]
```

### Excel 导出
自动生成带有表头的 Excel 表格，包含所有提取字段。

## 🛠️ 开发

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest tests/

# 代码格式化
black docmind/
ruff check docmind/
```

## 📁 项目结构

```
docmind/
├── docmind/
│   ├── __init__.py          # 包入口
│   ├── types.py             # 数据模型
│   ├── core.py              # 核心处理器
│   ├── classifiers.py       # 文档分类器
│   ├── extractors.py        # 信息提取器
│   ├── exporters.py         # 数据导出器
│   └── cli.py               # 命令行接口
├── tests/
├── examples/
├── pyproject.toml
├── README.md
└── .gitignore
```

## 🔐 隐私与安全

- **本地处理**: 文档内容默认在本地处理
- **可选 LLM**: LLM 增强提取是可选的
- **无数据上传**: 不会将文档上传到任何服务器

## 📝 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**DocMind** - 让文档处理变得简单 ⚡
