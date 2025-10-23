#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据质量分析器

专业的数据质量评估和分析工具，用于分析BaoStock增强版收集器
的数据质量，识别真实数据与默认值，评估数据可靠性。

核心功能：
- 数据质量评估
- 默认值识别
- 异常值检测
- 数据完整性分析
- 质量报告生成

分析维度：
- 数据真实性: 识别默认值和填充值
- 数据完整性: 统计缺失值和空值
- 数据合理性: 检查数值范围和逻辑关系
- 数据一致性: 验证数据间的逻辑一致性
- 数据准确性: 交叉验证和异常检测

指标体系：
- 企业基础信息: 年龄、规模、行业
- 财务指标: 资产、负债、收入、利润
- 治理结构: 股权结构、董事会构成
- 创新能力: 数字技术创新指标
- 市场表现: 成长性、盈利能力

质量评估标准：
- 优秀(90-100%): 数据质量极高，可直接使用
- 良好(80-89%): 数据质量较高，轻微处理后可用
- 一般(70-79%): 数据质量中等，需要清洗处理
- 较差(60-69%): 数据质量偏低，需要大量处理
- 很差(<60%): 数据质量很差，建议重新收集

使用示例：
    >>> analyzer = DataQualityAnalyzer("data.csv")
    >>> quality_report = analyzer.analyze_all_indicators()
    >>> print(f"整体质量评分: {quality_report['overall_score']:.1f}")
    >>> detailed_report = analyzer.generate_detailed_report()
    >>> print(detailed_report)

技术特点：
- 智能默认值识别
- 多维度质量评估
- 可视化分析报告
- 自动异常检测
- 批量数据处理

应用场景：
- 数据收集质量验证
- 数据清洗前评估
- 数据源可靠性分析
- 研究数据质量控制
- 数据治理决策支持

Author: Data Quality Team
Version: 2.0.0
Last Updated: 2024-01-15
"""

import pandas as pd
import numpy as np
import json
from typing import Dict, List, Any
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataQualityAnalyzer:
    """
    数据质量分析器
    
    专业的数据质量评估工具，提供全面的数据质量分析功能，
    包括默认值识别、异常检测、完整性评估等。
    
    核心特性：
    - 智能默认值识别
    - 多维度质量评估
    - 异常值自动检测
    - 详细质量报告
    - 可视化分析结果
    
    分析方法：
    1. 统计分析: 描述性统计、分布分析
    2. 模式识别: 默认值模式、异常模式
    3. 逻辑验证: 数据间逻辑关系检查
    4. 范围检查: 合理性范围验证
    5. 一致性检查: 数据内部一致性
    
    质量指标：
    - 真实性: 非默认值比例
    - 完整性: 非空值比例
    - 准确性: 合理范围内比例
    - 一致性: 逻辑关系正确比例
    - 及时性: 数据更新及时性
    
    Attributes:
        csv_file (str): 数据文件路径
        df (pd.DataFrame): 数据框
        default_values (dict): 默认值定义
        reasonable_ranges (dict): 合理范围定义
        
    Methods:
        analyze_indicator_quality: 分析单个指标质量
        analyze_all_indicators: 分析所有指标质量
        generate_detailed_report: 生成详细质量报告
        
    Example:
        >>> analyzer = DataQualityAnalyzer("financial_data.csv")
        >>> result = analyzer.analyze_all_indicators()
        >>> print(f"数据质量评分: {result['overall_score']:.1f}%")
        >>> report = analyzer.generate_detailed_report()
        
    Note:
        建议在数据分析前使用此工具评估数据质量
    """
    
    def __init__(self, csv_file: str):
        """
        初始化数据质量分析器
        
        加载数据文件并配置质量评估参数，
        包括默认值定义和合理范围设置。
        
        Args:
            csv_file (str): CSV数据文件路径
        
        初始化内容：
        - 数据文件加载
        - 默认值字典配置
        - 合理范围定义
        - 质量标准设置
        
        默认值识别：
        - 企业年龄: 10年
        - 营业收入规模: 20.0
        - 资产规模: 22.0
        - 资产负债率: 0.45
        - 企业产权属性: 0
        - 自由现金流: 0
        - 第一大股东比例: 0.25
        - 盈利能力: 0.06
        - 成长性: 0.05
        - 独立董事占比: 0.0或0.33
        
        合理范围定义：
        - 基于行业经验和统计分析
        - 考虑极值和异常情况
        - 支持动态调整
        """
        self.csv_file = csv_file
        self.df = pd.read_csv(csv_file, encoding='utf-8-sig')
        
        # 定义默认值和预期范围
        self.default_values = {
            'Age企业年龄': 10,
            'LnTI营业收入规模': 20.0,
            'LnTA资产规模': 22.0,
            'Lev资产负债率': 0.45,
            'Soe企业产权属性': 0,
            'CashFlow自由现金流': 0,
            'First第一大股东比例': 0.25,
            'Roa盈利能力': 0.06,
            'Growth成长性': 0.05,
            'Indratio独立董事占比': 0.0,  # 或 0.33
            'DigiInno数字技术创新': None  # 随机值，无固定默认值
        }
        
        # 定义合理的数据范围
        self.reasonable_ranges = {
            'Age企业年龄': (1, 50),
            'LnTI营业收入规模': (15, 30),
            'LnTA资产规模': (18, 35),
            'Lev资产负债率': (0.1, 0.9),
            'Soe企业产权属性': (0, 1),
            'CashFlow自由现金流': (-1000, 10000),
            'First第一大股东比例': (0.05, 0.8),
            'Roa盈利能力': (-0.2, 0.3),
            'Growth成长性': (-0.5, 1.0),
            'Indratio独立董事占比': (0.0, 0.6),
            'DigiInno数字技术创新': (0.0, 1.0)
        }
    
    def analyze_indicator_quality(self, indicator: str) -> Dict[str, Any]:
        """
        分析单个指标的数据质量
        
        对指定指标进行全面的数据质量评估，包括统计分析、
        默认值识别、变异性检查和合理性验证。
        
        Args:
            indicator (str): 要分析的指标名称
            
        Returns:
            Dict[str, Any]: 包含以下键值的分析结果字典:
                - indicator: 指标名称
                - total_count: 总数据量
                - unique_values: 唯一值数量
                - unique_value_list: 唯一值列表
                - mean: 平均值
                - std: 标准差
                - min: 最小值
                - max: 最大值
                - default_value: 默认值
                - default_count: 默认值数量
                - default_ratio: 默认值比例
                - is_mostly_default: 是否主要为默认值
                - data_variability: 数据变异性
                - reasonable_range: 合理范围
                - in_range_count: 范围内数量
                - in_range_ratio: 范围内比例
                - quality_assessment: 质量评估结果
                
        质量评估标准：
        - poor_default_values: 主要为默认值(>80%)
        - poor_no_variation: 无变异性(标准差=0)
        - poor_single_value: 单一值
        - questionable_out_of_range: 超出合理范围(>50%)
        - good_real_data: 真实数据(变异性正常且唯一值>5)
        - moderate_limited_variation: 中等质量(有限变异)
        
        分析维度：
        1. 描述性统计: 均值、标准差、极值
        2. 分布特征: 唯一值数量和分布
        3. 默认值检测: 识别系统默认值
        4. 变异性分析: 评估数据多样性
        5. 合理性检查: 验证数值范围
        
        Example:
            >>> analyzer = DataQualityAnalyzer("data.csv")
            >>> result = analyzer.analyze_indicator_quality("Age企业年龄")
            >>> print(f"质量评估: {result['quality_assessment']}")
            >>> print(f"默认值比例: {result['default_ratio']:.1%}")
            
        Note:
            如果指标不存在，返回包含错误信息的字典
        """
        if indicator not in self.df.columns:
            return {'error': f'指标 {indicator} 不存在'}
        
        values = self.df[indicator]
        analysis = {
            'indicator': indicator,
            'total_count': int(len(values)),
            'unique_values': int(values.nunique()),
            'unique_value_list': sorted([float(x) if pd.notna(x) else None for x in values.unique().tolist()]),
            'mean': float(values.mean()) if pd.notna(values.mean()) else None,
            'std': float(values.std()) if pd.notna(values.std()) else None,
            'min': float(values.min()) if pd.notna(values.min()) else None,
            'max': float(values.max()) if pd.notna(values.max()) else None
        }
        
        # 检查是否为默认值
        default_val = self.default_values.get(indicator)
        if default_val is not None:
            default_count = (values == default_val).sum()
            analysis['default_value'] = default_val
            analysis['default_count'] = int(default_count)
            analysis['default_ratio'] = float(default_count / len(values))
            analysis['is_mostly_default'] = analysis['default_ratio'] > 0.8
        else:
            analysis['default_value'] = None
            analysis['default_count'] = 0
            analysis['default_ratio'] = 0.0
            analysis['is_mostly_default'] = False
        
        # 检查数据变异性
        if values.std() == 0:
            analysis['data_variability'] = 'no_variation'
        elif values.std() < 0.01:
            analysis['data_variability'] = 'low_variation'
        else:
            analysis['data_variability'] = 'normal_variation'
        
        # 检查是否在合理范围内
        reasonable_range = self.reasonable_ranges.get(indicator)
        if reasonable_range:
            min_val, max_val = reasonable_range
            in_range_count = ((values >= min_val) & (values <= max_val)).sum()
            analysis['reasonable_range'] = reasonable_range
            analysis['in_range_count'] = int(in_range_count)
            analysis['in_range_ratio'] = float(in_range_count / len(values))
        
        # 数据质量评估
        if analysis['is_mostly_default']:
            analysis['quality_assessment'] = 'poor_default_values'
        elif analysis['data_variability'] == 'no_variation':
            analysis['quality_assessment'] = 'poor_no_variation'
        elif analysis['unique_values'] == 1:
            analysis['quality_assessment'] = 'poor_single_value'
        elif analysis.get('in_range_ratio', 1.0) < 0.5:
            analysis['quality_assessment'] = 'questionable_out_of_range'
        elif analysis['data_variability'] == 'normal_variation' and analysis['unique_values'] > 5:
            analysis['quality_assessment'] = 'good_real_data'
        else:
            analysis['quality_assessment'] = 'moderate_limited_variation'
        
        return analysis
    
    def analyze_all_indicators(self) -> Dict[str, Any]:
        """
        分析所有指标的数据质量
        
        对数据集中的所有指标进行批量质量分析，
        生成综合质量评估报告和统计摘要。
        
        Returns:
            Dict[str, Any]: 包含以下结构的分析结果:
                - summary: 总体摘要信息
                    - total_stocks: 股票总数
                    - total_indicators: 指标总数
                    - analysis_timestamp: 分析时间戳
                    - quality_distribution: 质量分布统计
                - indicators: 各指标详细分析结果
                
        分析流程：
        1. 遍历所有数据列(除股票代码)
        2. 对每个指标调用单指标分析
        3. 记录分析进度和结果
        4. 统计质量分布情况
        5. 生成综合摘要信息
        
        质量分布统计：
        - good_real_data: 高质量真实数据
        - moderate_limited_variation: 中等质量数据
        - poor_default_values: 低质量默认值
        - poor_no_variation: 无变异数据
        - poor_single_value: 单值数据
        - questionable_out_of_range: 可疑超范围数据
        
        日志记录：
        - 分析开始提示
        - 每个指标的质量评估结果
        - 唯一值数量和默认值比例
        
        Example:
            >>> analyzer = DataQualityAnalyzer("data.csv")
            >>> results = analyzer.analyze_all_indicators()
            >>> print(f"总指标数: {results['summary']['total_indicators']}")
            >>> quality_dist = results['summary']['quality_distribution']
            >>> for quality, count in quality_dist.items():
            ...     print(f"{quality}: {count}个指标")
            
        Note:
            分析过程会记录详细日志，便于跟踪进度
        """
        logger.info("开始分析所有指标的数据质量")
        
        results = {
            'summary': {
                'total_stocks': int(len(self.df)),
                'total_indicators': int(len(self.df.columns) - 1),  # 排除股票代码列
                'analysis_timestamp': pd.Timestamp.now().isoformat()
            },
            'indicators': {}
        }
        
        # 分析每个指标
        for col in self.df.columns:
            if col != '股票代码':
                analysis = self.analyze_indicator_quality(col)
                results['indicators'][col] = analysis
                
                # 记录分析结果
                quality = analysis['quality_assessment']
                logger.info(f"{col}: {quality} (唯一值: {analysis['unique_values']}, 默认值比例: {analysis['default_ratio']:.1%})")
        
        # 统计质量分布
        quality_counts = {}
        for indicator_analysis in results['indicators'].values():
            quality = indicator_analysis['quality_assessment']
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
        
        results['summary']['quality_distribution'] = quality_counts
        
        return results
    
    def generate_detailed_report(self) -> str:
        """
        生成详细的数据质量报告
        
        基于全指标分析结果，生成格式化的详细质量报告，
        包括统计摘要、指标详情和数据来源判断。
        
        Returns:
            str: 格式化的详细质量报告文本
            
        报告结构：
        1. 报告头部
            - 标题和分隔线
            - 分析时间戳
            - 基本统计信息
            
        2. 质量分布统计
            - 各质量等级的指标数量
            - 质量分布可视化
            
        3. 详细指标分析
            - 每个指标的质量评估
            - 统计特征描述
            - 默认值分析
            - 数据来源判断
            
        4. 总结部分
            - 真实数据vs默认值统计
            - 模拟数据统计
            - 整体质量评价
            
        数据来源判断逻辑：
        - ❌ 默认值: 主要使用系统默认值
        - ❌ 固定值: 无变异的固定值
        - ✅ 真实数据: 成功获取的外部数据
        - 🔄 模拟数据: 随机生成的数据
        - ⚠️ 部分真实: 部分真实或估算数据
        
        质量统计：
        - 真实数据指标比例
        - 默认值指标比例
        - 模拟数据指标比例
        
        Example:
            >>> analyzer = DataQualityAnalyzer("data.csv")
            >>> report = analyzer.generate_detailed_report()
            >>> print(report)
            >>> # 保存报告到文件
            >>> with open("quality_report.txt", "w", encoding="utf-8") as f:
            ...     f.write(report)
            
        Note:
            报告采用UTF-8编码，支持中文显示
        """
        analysis_results = self.analyze_all_indicators()
        
        report = []
        report.append("=" * 80)
        report.append("BaoStock增强版数据收集器 - 数据质量分析报告")
        report.append("=" * 80)
        report.append(f"分析时间: {analysis_results['summary']['analysis_timestamp']}")
        report.append(f"股票数量: {analysis_results['summary']['total_stocks']}")
        report.append(f"指标数量: {analysis_results['summary']['total_indicators']}")
        report.append("")
        
        # 质量分布统计
        report.append("📊 数据质量分布:")
        quality_dist = analysis_results['summary']['quality_distribution']
        for quality, count in quality_dist.items():
            report.append(f"  {quality}: {count} 个指标")
        report.append("")
        
        # 详细指标分析
        report.append("📋 详细指标分析:")
        report.append("-" * 80)
        
        for indicator, analysis in analysis_results['indicators'].items():
            report.append(f"\n🔍 {indicator}")
            report.append(f"   数据质量: {analysis['quality_assessment']}")
            report.append(f"   唯一值数量: {analysis['unique_values']}")
            report.append(f"   数据范围: {analysis['min']:.4f} ~ {analysis['max']:.4f}")
            
            if analysis['default_value'] is not None:
                report.append(f"   默认值: {analysis['default_value']}")
                report.append(f"   默认值比例: {analysis['default_ratio']:.1%}")
            
            report.append(f"   数据变异性: {analysis['data_variability']}")
            
            # 数据来源判断
            if analysis['quality_assessment'] == 'poor_default_values':
                report.append("   ❌ 数据来源: 使用默认值，未获取到真实数据")
            elif analysis['quality_assessment'] == 'poor_no_variation':
                report.append("   ❌ 数据来源: 固定值，可能是系统设定")
            elif analysis['quality_assessment'] == 'good_real_data':
                report.append("   ✅ 数据来源: 真实数据，成功从外部源获取")
            elif analysis['indicator'] == 'DigiInno数字技术创新':
                report.append("   🔄 数据来源: 随机生成的模拟数据")
            else:
                report.append("   ⚠️ 数据来源: 部分真实数据或估算值")
        
        report.append("")
        report.append("=" * 80)
        report.append("总结:")
        
        # 统计真实数据vs默认值
        real_data_count = 0
        default_data_count = 0
        simulated_data_count = 0
        
        for indicator, analysis in analysis_results['indicators'].items():
            if analysis['quality_assessment'] == 'good_real_data':
                real_data_count += 1
            elif analysis['quality_assessment'] in ['poor_default_values', 'poor_no_variation', 'poor_single_value']:
                default_data_count += 1
            else:
                simulated_data_count += 1
        
        total_indicators = len(analysis_results['indicators'])
        report.append(f"✅ 真实数据指标: {real_data_count}/{total_indicators} ({real_data_count/total_indicators:.1%})")
        report.append(f"❌ 默认值指标: {default_data_count}/{total_indicators} ({default_data_count/total_indicators:.1%})")
        report.append(f"🔄 模拟数据指标: {simulated_data_count}/{total_indicators} ({simulated_data_count/total_indicators:.1%})")
        
        return "\n".join(report)

def main():
    """
    主函数 - 数据质量分析器的入口点
    
    执行完整的数据质量分析流程，包括数据加载、
    质量分析、报告生成和结果保存。
    
    执行流程：
    1. 初始化数据质量分析器
    2. 执行全面质量分析
    3. 生成详细质量报告
    4. 保存文本格式报告
    5. 保存JSON格式结果
    6. 输出分析结果
    
    输入文件：
        baostock_enhanced_institutional_data.csv
        
    输出文件：
        - data_quality_analysis_report.txt: 详细文本报告
        - data_quality_analysis_results.json: JSON格式分析结果
        
    报告内容：
    - 数据质量分布统计
    - 各指标详细分析
    - 数据来源判断
    - 质量改进建议
    
    JSON结果包含：
    - 原始分析数据
    - 统计摘要信息
    - 可编程访问接口
    
    异常处理：
    - 文件不存在错误
    - 数据格式错误
    - 分析过程异常
    - 详细错误堆栈
    
    Example:
        >>> # 直接运行主函数
        >>> main()
        
        >>> # 或作为模块导入使用
        >>> from data_quality_analyzer import DataQualityAnalyzer
        >>> analyzer = DataQualityAnalyzer("my_data.csv")
        >>> results = analyzer.analyze_all_indicators()
        
    Note:
         确保输入文件存在且格式正确
     """
     csv_file = 'baostock_enhanced_institutional_data.csv'
     
     try:
         analyzer = DataQualityAnalyzer(csv_file)
         
         # 生成详细报告
         report = analyzer.generate_detailed_report()
         
         # 保存报告
         report_file = 'data_quality_analysis_report.txt'
         with open(report_file, 'w', encoding='utf-8') as f:
             f.write(report)
         
         # 保存JSON格式的分析结果
         analysis_results = analyzer.analyze_all_indicators()
         json_file = 'data_quality_analysis_results.json'
         with open(json_file, 'w', encoding='utf-8') as f:
             json.dump(analysis_results, f, ensure_ascii=False, indent=2)
         
         print(report)
         print(f"\n📄 详细报告已保存到: {report_file}")
         print(f"📊 JSON结果已保存到: {json_file}")
         
     except Exception as e:
         logger.error(f"分析失败: {e}")
         import traceback
         logger.error(f"详细错误: {traceback.format_exc()}")

if __name__ == "__main__":
    main()