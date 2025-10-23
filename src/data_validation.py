#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据验证和质量控制工具
确保收集的数据真实有效
"""

import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import re
import requests
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns

# 配置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataValidator:
    """数据验证器"""
    
    def __init__(self):
        self.validation_rules = self._define_validation_rules()
        self.outlier_thresholds = self._define_outlier_thresholds()
    
    def _define_validation_rules(self) -> Dict:
        """定义验证规则"""
        return {
            'Age企业年龄': {
                'min_value': 0,
                'max_value': 100,
                'data_type': 'numeric',
                'required': False,
                'description': '企业年龄应在0-100年之间'
            },
            'LnTA资产规模': {
                'min_value': 10,  # ln(22026) ≈ 10，对应约2.2万元
                'max_value': 30,  # ln(10^13) ≈ 30，对应约10万亿元
                'data_type': 'numeric',
                'required': False,
                'description': '资产规模对数值应在合理范围内'
            },
            'LnTI收入规模': {
                'min_value': 8,   # ln(2981) ≈ 8，对应约3千元
                'max_value': 28,  # ln(10^12) ≈ 28，对应约1万亿元
                'data_type': 'numeric',
                'required': False,
                'description': '收入规模对数值应在合理范围内'
            },
            'Lev资产负债率': {
                'min_value': 0,
                'max_value': 1.5,  # 允许资不抵债的情况
                'data_type': 'numeric',
                'required': False,
                'description': '资产负债率应在0-1.5之间'
            },
            'Soe企业产权属性': {
                'valid_values': [0, 1],
                'data_type': 'categorical',
                'required': False,
                'description': '企业产权属性只能是0(民营)或1(国有)'
            },
            'CashFlow自由现金流': {
                'min_value': -1e12,  # -1万亿
                'max_value': 1e12,   # 1万亿
                'data_type': 'numeric',
                'required': False,
                'description': '自由现金流应在合理范围内'
            },
            'First第一大股东比例': {
                'min_value': 0,
                'max_value': 1,
                'data_type': 'numeric',
                'required': False,
                'description': '第一大股东比例应在0-1之间'
            },
            'Roa盈利能力': {
                'min_value': -1,
                'max_value': 1,
                'data_type': 'numeric',
                'required': False,
                'description': 'ROA应在-1到1之间'
            },
            'Growth成长性': {
                'min_value': -1,
                'max_value': 10,  # 允许高成长
                'data_type': 'numeric',
                'required': False,
                'description': '成长性指标应在合理范围内'
            },
            'DigiInno数字技术创新': {
                'min_value': 0,
                'max_value': 1000,  # 每万字最多1000个关键词
                'data_type': 'numeric',
                'required': False,
                'description': '数字技术创新指标应在合理范围内'
            },
            'Indratio独立董事占比': {
                'min_value': 0,
                'max_value': 1,
                'data_type': 'numeric',
                'required': False,
                'description': '独立董事占比应在0-1之间'
            }
        }
    
    def _define_outlier_thresholds(self) -> Dict:
        """定义异常值阈值"""
        return {
            'z_score_threshold': 3,      # Z分数阈值
            'iqr_multiplier': 1.5,       # IQR倍数
            'percentile_threshold': 0.01  # 百分位阈值
        }
    
    def validate_single_record(self, record: Dict, record_id: str = None) -> Dict:
        """验证单条记录"""
        validation_result = {
            'record_id': record_id or 'unknown',
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'field_validations': {}
        }
        
        for field, rules in self.validation_rules.items():
            if field not in record:
                continue
                
            value = record[field]
            field_result = self._validate_field(field, value, rules)
            validation_result['field_validations'][field] = field_result
            
            if not field_result['is_valid']:
                validation_result['is_valid'] = False
                validation_result['errors'].extend(field_result['errors'])
            
            validation_result['warnings'].extend(field_result['warnings'])
        
        return validation_result
    
    def _validate_field(self, field_name: str, value, rules: Dict) -> Dict:
        """验证单个字段"""
        result = {
            'field': field_name,
            'value': value,
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # 检查空值
        if pd.isna(value) or value is None:
            if rules.get('required', False):
                result['is_valid'] = False
                result['errors'].append(f"{field_name} 是必填字段但为空")
            return result
        
        # 数值类型验证
        if rules['data_type'] == 'numeric':
            try:
                numeric_value = float(value)
                
                # 检查范围
                if 'min_value' in rules and numeric_value < rules['min_value']:
                    result['is_valid'] = False
                    result['errors'].append(f"{field_name} 值 {numeric_value} 小于最小值 {rules['min_value']}")
                
                if 'max_value' in rules and numeric_value > rules['max_value']:
                    result['is_valid'] = False
                    result['errors'].append(f"{field_name} 值 {numeric_value} 大于最大值 {rules['max_value']}")
                
                # 检查是否为无穷大或NaN
                if np.isinf(numeric_value):
                    result['is_valid'] = False
                    result['errors'].append(f"{field_name} 值为无穷大")
                
            except (ValueError, TypeError):
                result['is_valid'] = False
                result['errors'].append(f"{field_name} 不是有效的数值")
        
        # 分类类型验证
        elif rules['data_type'] == 'categorical':
            if 'valid_values' in rules and value not in rules['valid_values']:
                result['is_valid'] = False
                result['errors'].append(f"{field_name} 值 {value} 不在有效值列表中: {rules['valid_values']}")
        
        return result
    
    def validate_dataframe(self, df: pd.DataFrame) -> Dict:
        """验证整个数据框"""
        logger.info("开始验证数据框...")
        
        validation_summary = {
            'total_records': len(df),
            'valid_records': 0,
            'invalid_records': 0,
            'field_statistics': {},
            'data_quality_score': 0,
            'detailed_results': []
        }
        
        # 逐行验证
        for idx, row in df.iterrows():
            record_result = self.validate_single_record(row.to_dict(), str(idx))
            validation_summary['detailed_results'].append(record_result)
            
            if record_result['is_valid']:
                validation_summary['valid_records'] += 1
            else:
                validation_summary['invalid_records'] += 1
        
        # 计算字段统计
        for field in self.validation_rules.keys():
            if field in df.columns:
                field_stats = self._calculate_field_statistics(df[field], field)
                validation_summary['field_statistics'][field] = field_stats
        
        # 计算数据质量评分
        validation_summary['data_quality_score'] = validation_summary['valid_records'] / validation_summary['total_records']
        
        logger.info(f"数据验证完成: {validation_summary['valid_records']}/{validation_summary['total_records']} 条记录有效")
        return validation_summary
    
    def _calculate_field_statistics(self, series: pd.Series, field_name: str) -> Dict:
        """计算字段统计信息"""
        stats = {
            'field_name': field_name,
            'total_count': len(series),
            'missing_count': series.isna().sum(),
            'missing_ratio': series.isna().sum() / len(series),
            'unique_count': series.nunique(),
        }
        
        # 数值字段的额外统计
        if self.validation_rules[field_name]['data_type'] == 'numeric':
            numeric_series = pd.to_numeric(series, errors='coerce')
            valid_numeric = numeric_series.dropna()
            
            if len(valid_numeric) > 0:
                stats.update({
                    'mean': float(valid_numeric.mean()),
                    'median': float(valid_numeric.median()),
                    'std': float(valid_numeric.std()),
                    'min': float(valid_numeric.min()),
                    'max': float(valid_numeric.max()),
                    'q25': float(valid_numeric.quantile(0.25)),
                    'q75': float(valid_numeric.quantile(0.75)),
                })
        
        return stats

class OutlierDetector:
    """异常值检测器"""
    
    def __init__(self):
        self.methods = ['z_score', 'iqr', 'isolation_forest']
    
    def detect_outliers_zscore(self, series: pd.Series, threshold: float = 3) -> pd.Series:
        """使用Z分数检测异常值"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        z_scores = np.abs(stats.zscore(numeric_series.dropna()))
        
        outlier_mask = pd.Series(False, index=series.index)
        valid_indices = numeric_series.dropna().index
        outlier_mask.loc[valid_indices] = z_scores > threshold
        
        return outlier_mask
    
    def detect_outliers_iqr(self, series: pd.Series, multiplier: float = 1.5) -> pd.Series:
        """使用IQR方法检测异常值"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        Q1 = numeric_series.quantile(0.25)
        Q3 = numeric_series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - multiplier * IQR
        upper_bound = Q3 + multiplier * IQR
        
        outlier_mask = (numeric_series < lower_bound) | (numeric_series > upper_bound)
        return outlier_mask.fillna(False)
    
    def detect_outliers_percentile(self, series: pd.Series, threshold: float = 0.01) -> pd.Series:
        """使用百分位数方法检测异常值"""
        numeric_series = pd.to_numeric(series, errors='coerce')
        lower_percentile = numeric_series.quantile(threshold)
        upper_percentile = numeric_series.quantile(1 - threshold)
        
        outlier_mask = (numeric_series < lower_percentile) | (numeric_series > upper_percentile)
        return outlier_mask.fillna(False)
    
    def comprehensive_outlier_detection(self, df: pd.DataFrame) -> Dict:
        """综合异常值检测"""
        logger.info("开始异常值检测...")
        
        outlier_report = {
            'total_records': len(df),
            'field_outliers': {},
            'summary': {}
        }
        
        numeric_fields = [field for field, rules in DataValidator()._define_validation_rules().items() 
                         if rules['data_type'] == 'numeric' and field in df.columns]
        
        for field in numeric_fields:
            field_outliers = {
                'field_name': field,
                'z_score_outliers': self.detect_outliers_zscore(df[field]),
                'iqr_outliers': self.detect_outliers_iqr(df[field]),
                'percentile_outliers': self.detect_outliers_percentile(df[field])
            }
            
            # 综合判断（任意两种方法都认为是异常值）
            outlier_votes = (
                field_outliers['z_score_outliers'].astype(int) +
                field_outliers['iqr_outliers'].astype(int) +
                field_outliers['percentile_outliers'].astype(int)
            )
            field_outliers['consensus_outliers'] = outlier_votes >= 2
            
            outlier_report['field_outliers'][field] = field_outliers
        
        # 生成汇总统计
        for field, field_data in outlier_report['field_outliers'].items():
            outlier_count = field_data['consensus_outliers'].sum()
            outlier_report['summary'][field] = {
                'outlier_count': int(outlier_count),
                'outlier_ratio': float(outlier_count / len(df)),
                'z_score_count': int(field_data['z_score_outliers'].sum()),
                'iqr_count': int(field_data['iqr_outliers'].sum()),
                'percentile_count': int(field_data['percentile_outliers'].sum())
            }
        
        logger.info("异常值检测完成")
        return outlier_report

class DataQualityReporter:
    """数据质量报告生成器"""
    
    def __init__(self):
        self.validator = DataValidator()
        self.outlier_detector = OutlierDetector()
    
    def generate_comprehensive_report(self, df: pd.DataFrame, output_dir: str = 'data') -> Dict:
        """生成综合数据质量报告"""
        logger.info("开始生成数据质量报告...")
        
        # 1. 基础验证
        validation_result = self.validator.validate_dataframe(df)
        
        # 2. 异常值检测
        outlier_result = self.outlier_detector.comprehensive_outlier_detection(df)
        
        # 3. 数据完整性分析
        completeness_analysis = self._analyze_data_completeness(df)
        
        # 4. 数据一致性检查
        consistency_check = self._check_data_consistency(df)
        
        # 5. 生成综合报告
        comprehensive_report = {
            'report_timestamp': datetime.now().isoformat(),
            'dataset_overview': {
                'total_records': len(df),
                'total_fields': len(df.columns),
                'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024 / 1024
            },
            'validation_results': validation_result,
            'outlier_analysis': outlier_result,
            'completeness_analysis': completeness_analysis,
            'consistency_check': consistency_check,
            'overall_quality_score': self._calculate_overall_quality_score(
                validation_result, outlier_result, completeness_analysis, consistency_check
            )
        }
        
        # 6. 保存报告
        report_file = f"{output_dir}/data_quality_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(comprehensive_report, f, ensure_ascii=False, indent=2, default=str)
        
        # 7. 生成可视化报告
        self._generate_visual_report(df, comprehensive_report, output_dir)
        
        logger.info(f"数据质量报告已生成: {report_file}")
        return comprehensive_report
    
    def _analyze_data_completeness(self, df: pd.DataFrame) -> Dict:
        """分析数据完整性"""
        completeness = {}
        
        for column in df.columns:
            total_count = len(df)
            missing_count = df[column].isna().sum()
            completeness[column] = {
                'total_count': total_count,
                'missing_count': int(missing_count),
                'completeness_ratio': float((total_count - missing_count) / total_count),
                'data_type': str(df[column].dtype)
            }
        
        # 整体完整性评分
        overall_completeness = sum([info['completeness_ratio'] for info in completeness.values()]) / len(completeness)
        
        return {
            'field_completeness': completeness,
            'overall_completeness_score': overall_completeness
        }
    
    def _check_data_consistency(self, df: pd.DataFrame) -> Dict:
        """检查数据一致性"""
        consistency_issues = []
        
        # 检查逻辑一致性
        if 'LnTA资产规模' in df.columns and 'LnTI收入规模' in df.columns:
            # 通常资产规模应该大于收入规模
            inconsistent_mask = (df['LnTA资产规模'] < df['LnTI收入规模']) & df['LnTA资产规模'].notna() & df['LnTI收入规模'].notna()
            if inconsistent_mask.any():
                consistency_issues.append({
                    'issue_type': 'logical_inconsistency',
                    'description': '资产规模小于收入规模',
                    'affected_records': int(inconsistent_mask.sum()),
                    'severity': 'warning'
                })
        
        if 'Lev资产负债率' in df.columns:
            # 资产负债率大于1的情况
            high_leverage_mask = (df['Lev资产负债率'] > 1) & df['Lev资产负债率'].notna()
            if high_leverage_mask.any():
                consistency_issues.append({
                    'issue_type': 'high_leverage',
                    'description': '资产负债率大于1（资不抵债）',
                    'affected_records': int(high_leverage_mask.sum()),
                    'severity': 'info'
                })
        
        if 'First第一大股东比例' in df.columns:
            # 第一大股东比例小于0.1的情况（可能存在问题）
            low_ownership_mask = (df['First第一大股东比例'] < 0.1) & df['First第一大股东比例'].notna()
            if low_ownership_mask.any():
                consistency_issues.append({
                    'issue_type': 'low_ownership',
                    'description': '第一大股东比例过低（小于10%）',
                    'affected_records': int(low_ownership_mask.sum()),
                    'severity': 'warning'
                })
        
        return {
            'consistency_issues': consistency_issues,
            'total_issues': len(consistency_issues)
        }
    
    def _calculate_overall_quality_score(self, validation_result: Dict, outlier_result: Dict, 
                                       completeness_analysis: Dict, consistency_check: Dict) -> float:
        """计算整体质量评分"""
        # 验证质量权重：40%
        validation_score = validation_result['data_quality_score'] * 0.4
        
        # 完整性权重：30%
        completeness_score = completeness_analysis['overall_completeness_score'] * 0.3
        
        # 异常值影响权重：20%
        total_records = outlier_result['total_records']
        total_outliers = sum([info['outlier_count'] for info in outlier_result['summary'].values()])
        outlier_score = max(0, 1 - (total_outliers / total_records / len(outlier_result['summary']))) * 0.2
        
        # 一致性权重：10%
        consistency_score = max(0, 1 - (consistency_check['total_issues'] / 10)) * 0.1
        
        overall_score = validation_score + completeness_score + outlier_score + consistency_score
        return round(overall_score, 4)
    
    def _generate_visual_report(self, df: pd.DataFrame, report: Dict, output_dir: str):
        """生成可视化报告"""
        try:
            # 创建图表
            fig, axes = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle('数据质量分析报告', fontsize=16, fontweight='bold')
            
            # 1. 数据完整性图表
            completeness_data = report['completeness_analysis']['field_completeness']
            fields = list(completeness_data.keys())
            completeness_ratios = [completeness_data[field]['completeness_ratio'] for field in fields]
            
            axes[0, 0].barh(fields, completeness_ratios, color='skyblue')
            axes[0, 0].set_title('数据完整性分析')
            axes[0, 0].set_xlabel('完整性比例')
            axes[0, 0].set_xlim(0, 1)
            
            # 2. 异常值统计图表
            if report['outlier_analysis']['summary']:
                outlier_data = report['outlier_analysis']['summary']
                outlier_fields = list(outlier_data.keys())
                outlier_ratios = [outlier_data[field]['outlier_ratio'] for field in outlier_fields]
                
                axes[0, 1].bar(range(len(outlier_fields)), outlier_ratios, color='lightcoral')
                axes[0, 1].set_title('异常值比例分析')
                axes[0, 1].set_ylabel('异常值比例')
                axes[0, 1].set_xticks(range(len(outlier_fields)))
                axes[0, 1].set_xticklabels(outlier_fields, rotation=45, ha='right')
            
            # 3. 数据分布示例（选择一个数值字段）
            numeric_fields = [col for col in df.columns if df[col].dtype in ['int64', 'float64']]
            if numeric_fields:
                sample_field = numeric_fields[0]
                df[sample_field].hist(bins=30, ax=axes[1, 0], color='lightgreen', alpha=0.7)
                axes[1, 0].set_title(f'{sample_field} 数据分布')
                axes[1, 0].set_xlabel('数值')
                axes[1, 0].set_ylabel('频次')
            
            # 4. 质量评分雷达图
            quality_scores = {
                '验证质量': report['validation_results']['data_quality_score'],
                '数据完整性': report['completeness_analysis']['overall_completeness_score'],
                '整体质量': report['overall_quality_score']
            }
            
            categories = list(quality_scores.keys())
            values = list(quality_scores.values())
            
            axes[1, 1].bar(categories, values, color=['gold', 'lightblue', 'lightcoral'])
            axes[1, 1].set_title('质量评分概览')
            axes[1, 1].set_ylabel('评分')
            axes[1, 1].set_ylim(0, 1)
            
            plt.tight_layout()
            plt.savefig(f'{output_dir}/data_quality_visual_report.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"可视化报告已生成: {output_dir}/data_quality_visual_report.png")
            
        except Exception as e:
            logger.warning(f"生成可视化报告时出错: {e}")

def main():
    """主函数 - 演示数据验证功能"""
    # 创建示例数据
    sample_data = {
        'code': ['000001', '000002', '600000'],
        'Age企业年龄': [25.5, 15.2, 30.8],
        'LnTA资产规模': [18.5, 16.2, 20.1],
        'LnTI收入规模': [17.8, 15.9, 19.5],
        'Lev资产负债率': [0.45, 0.62, 0.38],
        'Soe企业产权属性': [1, 0, 1],
        'First第一大股东比例': [0.35, 0.28, 0.42],
        'Roa盈利能力': [0.08, 0.12, 0.06]
    }
    
    df = pd.DataFrame(sample_data)
    
    # 创建数据质量报告器
    reporter = DataQualityReporter()
    
    # 生成综合报告
    quality_report = reporter.generate_comprehensive_report(df)
    
    print("数据质量报告生成完成！")
    print(f"整体质量评分: {quality_report['overall_quality_score']:.4f}")
    print(f"有效记录比例: {quality_report['validation_results']['data_quality_score']:.4f}")
    print(f"数据完整性评分: {quality_report['completeness_analysis']['overall_completeness_score']:.4f}")

if __name__ == "__main__":
    main()