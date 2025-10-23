#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据标注分析报告生成器
分析收集到的数据，标明默认值和估算值
"""

import pandas as pd
import json
from datetime import datetime

class DataAnnotationAnalyzer:
    def __init__(self, csv_file):
        self.csv_file = csv_file
        self.df = pd.read_csv(csv_file)
        
        # 定义各指标的数据类型和默认值
        self.indicator_info = {
            'Age企业年龄': {
                'type': '默认值',
                'default_value': 10,
                'description': '所有股票均使用固定默认值10年',
                'data_source': '系统默认'
            },
            'LnTI营业收入规模': {
                'type': '默认值',
                'default_value': 20.0,
                'description': '所有股票均使用固定默认值20.0',
                'data_source': '系统默认'
            },
            'LnTA资产规模': {
                'type': '默认值',
                'default_value': 22.0,
                'description': '所有股票均使用固定默认值22.0',
                'data_source': '系统默认'
            },
            'Lev资产负债率': {
                'type': '默认值',
                'default_value': 0.45,
                'description': '所有股票均使用固定默认值0.45',
                'data_source': '系统默认'
            },
            'Soe企业产权属性': {
                'type': '默认值',
                'default_value': 0,
                'description': '所有股票均为0（民营），SOE分类功能失效',
                'data_source': 'SOE分类模块（失效）'
            },
            'CashFlow自由现金流': {
                'type': '默认值',
                'default_value': 0.0,
                'description': '所有股票均为0，财务数据获取失败',
                'data_source': 'BaoStock API（失效）'
            },
            'First第一大股东比例': {
                'type': '默认值',
                'default_value': 0.25,
                'description': '所有股票均使用固定默认值0.25',
                'data_source': '系统默认'
            },
            'Roa盈利能力': {
                'type': '默认值',
                'default_value': 0.06,
                'description': '所有股票均使用固定默认值0.06',
                'data_source': '系统默认'
            },
            'Growth成长性': {
                'type': '默认值',
                'default_value': 0.05,
                'description': '所有股票均使用固定默认值0.05',
                'data_source': '系统默认'
            },
            'Indratio独立董事占比': {
                'type': '默认值',
                'default_value': 0.0,
                'description': '所有股票均为0，董事会数据获取失败',
                'data_source': 'Sina财经API（失效）'
            },
            'DigiInno数字技术创新': {
                'type': '模拟数据',
                'default_value': None,
                'description': '基于随机数生成的模拟数据，有变化但非真实',
                'data_source': '随机数生成器'
            }
        }
    
    def analyze_data_types(self):
        """分析数据类型"""
        analysis_results = {}
        
        for column in self.df.columns:
            if column == '股票代码':
                continue
                
            if column in self.indicator_info:
                info = self.indicator_info[column]
                values = self.df[column].values
                unique_values = self.df[column].nunique()
                
                analysis_results[column] = {
                    'type': info['type'],
                    'description': info['description'],
                    'data_source': info['data_source'],
                    'unique_count': unique_values,
                    'sample_values': values[:5].tolist(),
                    'is_constant': unique_values == 1,
                    'default_value': info['default_value']
                }
        
        return analysis_results
    
    def generate_annotated_csv(self):
        """生成带标注的CSV文件"""
        # 创建标注行
        annotation_row = {}
        for column in self.df.columns:
            if column == '股票代码':
                annotation_row[column] = '股票标识'
            elif column in self.indicator_info:
                info = self.indicator_info[column]
                annotation_row[column] = f"{info['type']}({info['data_source']})"
            else:
                annotation_row[column] = '未知类型'
        
        # 创建新的DataFrame，第一行为标注
        annotated_df = pd.DataFrame([annotation_row])
        annotated_df = pd.concat([annotated_df, self.df], ignore_index=True)
        
        # 保存带标注的CSV
        output_file = 'baostock_enhanced_institutional_data_annotated.csv'
        annotated_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        
        return output_file
    
    def generate_report(self):
        """生成详细报告"""
        analysis = self.analyze_data_types()
        
        report = {
            'report_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_stocks': len(self.df),
            'total_indicators': len([col for col in self.df.columns if col != '股票代码']),
            'data_quality_summary': {
                '默认值指标': 0,
                '模拟数据指标': 0,
                '真实数据指标': 0
            },
            'indicator_analysis': analysis
        }
        
        # 统计各类型指标数量
        for indicator, info in analysis.items():
            if info['type'] == '默认值':
                report['data_quality_summary']['默认值指标'] += 1
            elif info['type'] == '模拟数据':
                report['data_quality_summary']['模拟数据指标'] += 1
            else:
                report['data_quality_summary']['真实数据指标'] += 1
        
        return report
    
    def save_report(self, report):
        """保存报告"""
        # 保存JSON格式报告
        with open('数据标注分析报告.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # 生成Markdown格式报告
        md_content = self.generate_markdown_report(report)
        with open('数据标注分析报告.md', 'w', encoding='utf-8') as f:
            f.write(md_content)
    
    def generate_markdown_report(self, report):
        """生成Markdown格式报告"""
        md = f"""# 数据收集系统标注分析报告

**报告生成时间**: {report['report_time']}

## 📊 数据概览

- **收集股票数量**: {report['total_stocks']} 只
- **指标总数**: {report['total_indicators']} 个

## 🏷️ 数据质量分类

| 数据类型 | 指标数量 | 占比 |
|---------|---------|------|
| 默认值指标 | {report['data_quality_summary']['默认值指标']} | {report['data_quality_summary']['默认值指标']/report['total_indicators']*100:.1f}% |
| 模拟数据指标 | {report['data_quality_summary']['模拟数据指标']} | {report['data_quality_summary']['模拟数据指标']/report['total_indicators']*100:.1f}% |
| 真实数据指标 | {report['data_quality_summary']['真实数据指标']} | {report['data_quality_summary']['真实数据指标']/report['total_indicators']*100:.1f}% |

## 📋 详细指标分析

"""
        
        for indicator, info in report['indicator_analysis'].items():
            status_icon = "🔴" if info['type'] == '默认值' else "🟡" if info['type'] == '模拟数据' else "🟢"
            
            md += f"""### {status_icon} {indicator}

- **数据类型**: {info['type']}
- **数据来源**: {info['data_source']}
- **描述**: {info['description']}
- **唯一值数量**: {info['unique_count']}
- **是否为常量**: {'是' if info['is_constant'] else '否'}
- **样本值**: {info['sample_values']}

"""
        
        md += f"""## 🎯 收集到的股票数据

共收集了 {report['total_stocks']} 只股票的数据，详细数据请查看生成的CSV文件。"""
        
        md += """\n## ⚠️ 重要说明

1. **默认值指标**: 这些指标使用系统预设的固定值，不反映真实的公司情况
2. **模拟数据指标**: 这些指标使用算法生成的模拟数据，有变化但非真实数据
3. **数据源问题**: 当前系统中多个外部API（BaoStock、Sina财经等）无法正常获取数据

## 🔧 改进建议

1. 修复BaoStock API连接问题
2. 寻找替代的财务数据源
3. 完善SOE分类算法
4. 建立数据验证机制
"""
        
        return md

def main():
    """主函数"""
    print("🔍 开始数据标注分析...")
    
    # 初始化分析器
    analyzer = DataAnnotationAnalyzer('baostock_enhanced_institutional_data.csv')
    
    # 生成带标注的CSV
    annotated_file = analyzer.generate_annotated_csv()
    print(f"✅ 生成带标注CSV文件: {annotated_file}")
    
    # 生成分析报告
    report = analyzer.generate_report()
    analyzer.save_report(report)
    print("✅ 生成分析报告: 数据标注分析报告.json, 数据标注分析报告.md")
    
    # 打印简要统计
    print(f"\n📊 数据质量统计:")
    print(f"   默认值指标: {report['data_quality_summary']['默认值指标']} 个")
    print(f"   模拟数据指标: {report['data_quality_summary']['模拟数据指标']} 个")
    print(f"   真实数据指标: {report['data_quality_summary']['真实数据指标']} 个")
    
    print("\n🎉 数据标注分析完成！")

if __name__ == "__main__":
    main()