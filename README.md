# A股数据收集与分析系统

## 项目简介

这是一个专门用于收集和分析A股市场数据的Python项目。该系统集成了多个数据源，包括BaoStock、东方财富、新浪财经等，能够全面收集股票的基本信息、财务数据、股东信息、行业分类等多维度数据。

## 主要功能

- **多源数据收集**: 集成BaoStock、东方财富、新浪财经等多个数据源
- **国企分类**: 自动识别和分类国有企业与民营企业
- **财务数据验证**: 多源数据交叉验证，确保数据质量
- **行业分类**: 智能行业分类和标准化
- **数字化创新评分**: 基于专利数据的数字化创新指标计算
- **数据质量评估**: 完整的数据质量报告和统计

## 项目结构

```
├── src/                    # 源代码目录
│   ├── unified_data_collector.py    # 统一数据收集器（主要模块）
│   ├── data_collection_tools.py     # 数据收集工具
│   ├── enhanced_industry_classifier.py  # 行业分类器
│   ├── financial_cross_validator.py     # 财务数据验证器
│   └── ...                 # 其他工具模块
├── docs/                   # 文档目录
│   ├── 数据获取方法详解.md
│   ├── 免费数据获取实施指南.md
│   └── ...                 # 其他文档
├── results/                # 数据结果目录
│   ├── *.csv              # 收集的数据文件
│   ├── *.json             # 配置和结果文件
│   └── *.xlsx             # Excel格式数据
├── logs/                   # 日志目录
└── tests/                  # 测试目录
```

## 安装依赖

```bash
pip install pandas numpy requests beautifulsoup4 baostock openpyxl
```

## 快速开始

### 1. 基本使用

```python
from src.unified_data_collector import UnifiedDataCollector

# 创建数据收集器实例
collector = UnifiedDataCollector()

# 收集单只股票数据
stock_data = collector.collect_single_stock('000001')

# 收集多只股票数据
stock_codes = ['000001', '000002', '600000']
all_data = collector.collect_multiple_stocks(stock_codes)

# 保存数据
collector.save_data(all_data, 'stock_data.csv')
```

### 2. 高级功能

```python
# 生成数据质量报告
quality_report = collector.generate_quality_report(all_data)

# 获取国企分类
soe_classification = collector.get_soe_classification('平安银行')

# 计算数字化创新评分
innovation_score = collector.get_digiinno_score('000001')
```

## 数据源说明

- **BaoStock**: 提供基础财务数据和市场数据
- **东方财富**: 提供股东信息和公司治理数据
- **新浪财经**: 提供董事会信息和实时数据
- **专利数据**: 用于数字化创新指标计算

## 数据字段说明

收集的数据包含以下主要字段：

- 基本信息：股票代码、公司名称、上市日期等
- 财务指标：ROE、ROA、营收增长率、净利润增长率等
- 治理结构：独立董事比例、董事会规模等
- 股东信息：前十大股东、股权集中度等
- 分类信息：行业分类、国企性质等
- 创新指标：数字化创新评分、专利相关指标

## 注意事项

1. 使用前请确保网络连接正常
2. 部分数据源可能有访问频率限制，建议适当设置延时
3. 数据收集过程中会自动进行质量验证和清洗
4. 建议定期更新参考数据文件以保证分类准确性

## 许可证

本项目仅供学习和研究使用，请遵守相关数据源的使用条款。

## 贡献

欢迎提交Issue和Pull Request来改进项目。

## 更新日志

- v1.0.0: 初始版本，集成多个数据收集器
- v1.1.0: 添加统一数据收集器，优化代码结构
- v1.2.0: 增强数据质量验证和错误处理