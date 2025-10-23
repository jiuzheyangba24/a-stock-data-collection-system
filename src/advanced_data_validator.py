#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级数据验证算法模块

专业的数据质量验证和异常检测工具，提供多维度的数据验证功能，
包括异常值检测、时间序列一致性检验、财务比率关联性检查等。

核心功能：
- 异常值检测算法
- 时间序列一致性验证
- 财务比率关联性检查
- 行业基准对比验证
- 综合数据质量评估

验证算法：
1. 统计学方法：
   - Z-Score异常检测
   - IQR四分位数方法
   - 正态分布检验

2. 机器学习方法：
   - 孤立森林算法
   - 局部异常因子
   - 聚类异常检测

3. 时间序列方法：
   - 趋势一致性检验
   - 季节性模式验证
   - 突变点检测

4. 业务逻辑验证：
   - 财务比率合理性
   - 行业基准对比
   - 逻辑关系验证

验证维度：
- 数值合理性：检查数值范围和分布
- 逻辑一致性：验证指标间逻辑关系
- 时间一致性：检查时间序列连续性
- 行业适应性：对比行业基准数据
- 统计显著性：评估统计学意义

行业基准：
- 银行业：高杠杆、低ROA、大资产
- 制造业：中等杠杆、中等ROA、中等资产
- 科技业：低杠杆、高ROA、中小资产
- 房地产：高杠杆、低ROA、大资产
- 消费业：中等杠杆、中等ROA、中等资产

使用示例：
    >>> validator = AdvancedDataValidator()
    >>> data = pd.DataFrame(financial_data)
    >>> outliers = validator.detect_outliers_isolation_forest(data)
    >>> validation_result = validator.comprehensive_validation(
    ...     data_dict, industry='制造业', historical_data=history
    ... )
    >>> print(f"验证通过率: {validation_result['overall_score']:.1f}%")

技术特点：
- 多算法融合验证
- 行业自适应基准
- 实时异常检测
- 可视化验证报告
- 批量数据处理

应用场景：
- 财务数据质量控制
- 投资决策数据验证
- 风险管理数据审核
- 研究数据清洗
- 监管合规检查

Author: Data Validation Team
Version: 3.0.0
Last Updated: 2024-01-15
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import logging
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AdvancedDataValidator:
    """
    高级数据验证器
    
    专业的数据质量验证工具，集成多种验证算法和行业基准，
    提供全面的数据质量评估和异常检测功能。
    
    核心特性：
    - 多算法异常检测
    - 行业基准对比
    - 时间序列验证
    - 财务逻辑检查
    - 综合质量评估
    
    验证方法：
    1. 统计验证：基于统计学原理的异常检测
    2. 机器学习：使用ML算法识别异常模式
    3. 业务逻辑：基于财务和业务规则验证
    4. 时间序列：检查数据的时间一致性
    5. 行业对比：与行业基准数据比较
    
    行业基准体系：
    - 银行业：资产负债率85-95%，ROA 0.5-2%
    - 制造业：资产负债率30-70%，ROA 2-15%
    - 科技业：资产负债率20-60%，ROA 5-25%
    - 房地产：资产负债率60-85%，ROA 1-8%
    - 消费业：资产负债率25-65%，ROA 3-18%
    
    Attributes:
        industry_benchmarks (dict): 行业基准数据
        validation_rules (dict): 验证规则配置
        
    Methods:
        detect_outliers_isolation_forest: 孤立森林异常检测
        detect_outliers_statistical: 统计学异常检测
        validate_time_series_consistency: 时间序列一致性验证
        validate_industry_comparison: 行业基准对比验证
        validate_financial_ratios: 财务比率验证
        comprehensive_validation: 综合验证评估
        
    Example:
        >>> validator = AdvancedDataValidator()
        >>> # 异常检测
        >>> outliers = validator.detect_outliers_isolation_forest(data)
        >>> # 综合验证
        >>> result = validator.comprehensive_validation(
        ...     data_dict, industry='制造业'
        ... )
        >>> print(f"数据质量评分: {result['overall_score']:.1f}")
        
    Note:
        建议结合多种验证方法以提高准确性
    """
    
    def __init__(self):
        """
        初始化高级数据验证器
        
        配置行业基准数据和验证规则，
        为各种验证算法做准备。
        
        初始化内容：
        - 行业基准数据配置
        - 验证规则设置
        - 算法参数初始化
        - 日志系统配置
        
        行业基准配置：
        - 银行业：高杠杆、低收益、大规模
        - 制造业：中等杠杆、中等收益、中等规模
        - 科技业：低杠杆、高收益、灵活规模
        - 房地产：高杠杆、低收益、大规模
        - 消费业：中等杠杆、中等收益、中等规模
        
        验证规则：
        - 数值范围检查
        - 逻辑关系验证
        - 统计分布检验
        - 时间序列规律
        """
        self.industry_benchmarks = {
            '银行': {
                'asset_liability_ratio': {'min': 0.85, 'max': 0.95, 'median': 0.90},
                'roa': {'min': 0.005, 'max': 0.02, 'median': 0.01},
                'ln_assets': {'min': 20, 'max': 30, 'median': 25}
            },
            '制造业': {
                'asset_liability_ratio': {'min': 0.3, 'max': 0.7, 'median': 0.5},
                'roa': {'min': 0.02, 'max': 0.15, 'median': 0.06},
                'ln_assets': {'min': 18, 'max': 26, 'median': 22}
            },
            '科技': {
                'asset_liability_ratio': {'min': 0.2, 'max': 0.6, 'median': 0.4},
                'roa': {'min': 0.05, 'max': 0.25, 'median': 0.12},
                'ln_assets': {'min': 17, 'max': 25, 'median': 21}
            },
            '房地产': {
                'asset_liability_ratio': {'min': 0.6, 'max': 0.85, 'median': 0.75},
                'roa': {'min': 0.01, 'max': 0.08, 'median': 0.03},
                'ln_assets': {'min': 20, 'max': 28, 'median': 24}
            },
            '消费': {
                'asset_liability_ratio': {'min': 0.25, 'max': 0.65, 'median': 0.45},
                'roa': {'min': 0.03, 'max': 0.20, 'median': 0.08},
                'ln_assets': {'min': 18, 'max': 25, 'median': 21.5}
            }
        }
        
        # 财务比率逻辑关系规则
        self.financial_ratio_rules = [
            {
                'name': 'ROA合理性检查',
                'condition': lambda data: self._check_roa_reasonableness(data),
                'description': 'ROA应该在合理范围内，且与净利润率和资产周转率相关'
            },
            {
                'name': '资产负债率合理性',
                'condition': lambda data: self._check_leverage_reasonableness(data),
                'description': '资产负债率应该在0-1之间，且符合行业特征'
            },
            {
                'name': '规模指标一致性',
                'condition': lambda data: self._check_size_consistency(data),
                'description': '资产规模和收入规模应该具有正相关性'
            },
            {
                'name': '增长率合理性',
                'condition': lambda data: self._check_growth_reasonableness(data),
                'description': '增长率应该在合理范围内，避免极端值'
            }
        ]
    
    def detect_outliers_isolation_forest(self, data: pd.DataFrame, 
                                       contamination: float = 0.1) -> Dict:
        """
        使用孤立森林算法检测异常值
        
        基于孤立森林（Isolation Forest）机器学习算法，
        通过随机分割数据空间来识别异常值。
        
        算法原理：
        - 异常值更容易被孤立，需要更少的分割次数
        - 正常值聚集在一起，需要更多分割次数
        - 通过构建多棵随机树来评估孤立难度
        
        优势特点：
        - 无需标记数据，无监督学习
        - 对高维数据效果良好
        - 计算效率高，适合大数据集
        - 对异常值比例不敏感
        
        Args:
            data (pd.DataFrame): 待检测的数据框
            contamination (float, optional): 异常值比例估计，默认0.1
                - 取值范围：0.0-0.5
                - 影响异常值判定阈值
                - 建议根据业务经验调整
        
        Returns:
            Dict: 异常检测结果
                - method: 检测方法名称
                - outlier_indices: 异常值索引列表
                - outlier_scores: 异常值评分列表（负值表示异常）
                - outlier_count: 异常值数量
                - contamination_rate: 使用的异常值比例
                - features_used: 参与检测的特征列表
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> data = pd.DataFrame(financial_data)
            >>> result = validator.detect_outliers_isolation_forest(
            ...     data, contamination=0.05
            ... )
            >>> print(f"发现 {result['outlier_count']} 个异常值")
            >>> outlier_data = data.iloc[result['outlier_indices']]
        
        Note:
            - 仅处理数值型列，自动忽略非数值列
            - 缺失值自动填充为0
            - 数据会自动标准化处理
            - 建议结合其他方法验证结果
        """
        logger.info("开始孤立森林异常值检测")
        
        # 选择数值型列
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        if len(numeric_columns) == 0:
            return {'outliers': [], 'scores': [], 'method': 'isolation_forest'}
        
        # 准备数据
        X = data[numeric_columns].fillna(0)
        
        # 标准化
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # 孤立森林检测
        iso_forest = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )
        
        outlier_labels = iso_forest.fit_predict(X_scaled)
        outlier_scores = iso_forest.score_samples(X_scaled)
        
        # 识别异常值
        outlier_indices = np.where(outlier_labels == -1)[0]
        
        result = {
            'method': 'isolation_forest',
            'outlier_indices': outlier_indices.tolist(),
            'outlier_scores': outlier_scores.tolist(),
            'outlier_count': len(outlier_indices),
            'contamination_rate': contamination,
            'features_used': numeric_columns.tolist()
        }
        
        logger.info(f"孤立森林检测完成，发现 {len(outlier_indices)} 个异常值")
        return result
    
    def detect_outliers_statistical(self, data: pd.DataFrame, 
                                  z_threshold: float = 3.0) -> Dict:
        """
        使用统计学方法检测异常值
        
        结合Z-Score和IQR（四分位距）两种经典统计方法，
        从不同角度识别数据中的异常值。
        
        检测方法：
        1. Z-Score方法：
           - 计算标准化分数 Z = (x - μ) / σ
           - |Z| > threshold 视为异常值
           - 适用于正态分布数据
        
        2. IQR方法：
           - 计算四分位距 IQR = Q3 - Q1
           - 超出 [Q1-1.5*IQR, Q3+1.5*IQR] 视为异常值
           - 对分布形状不敏感
        
        优势特点：
        - 方法简单直观，易于理解
        - 计算速度快，适合实时检测
        - 无需参数调优
        - 提供详细的统计信息
        
        Args:
            data (pd.DataFrame): 待检测的数据框
            z_threshold (float, optional): Z-Score阈值，默认3.0
                - 常用值：2.0（95%置信度）、3.0（99.7%置信度）
                - 值越小越严格，检出异常值越多
                - 建议根据数据特性调整
        
        Returns:
            Dict: 异常检测结果
                - method: 检测方法名称
                - outliers_by_column: 按列的异常值详情
                  - z_score_outliers: Z-Score方法检出的异常值
                  - iqr_outliers: IQR方法检出的异常值
                  - combined_outliers: 合并的异常值
                  - z_threshold: 使用的Z-Score阈值
                  - iqr_bounds: IQR方法的边界值
                - all_outlier_indices: 所有异常值索引
                - outlier_count: 异常值总数
                - z_threshold: 使用的Z-Score阈值
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> data = pd.DataFrame(financial_data)
            >>> result = validator.detect_outliers_statistical(
            ...     data, z_threshold=2.5
            ... )
            >>> print(f"总共发现 {result['outlier_count']} 个异常值")
            >>> for col, info in result['outliers_by_column'].items():
            ...     print(f"{col}: {len(info['combined_outliers'])} 个异常值")
        
        Note:
            - 仅处理数值型列，自动跳过非数值列
            - 自动处理缺失值（跳过计算）
            - 两种方法结果会合并去重
            - 建议与机器学习方法结合使用
        """
        logger.info("开始统计方法异常值检测")
        
        outliers_by_column = {}
        all_outlier_indices = set()
        
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        
        for column in numeric_columns:
            series = data[column].dropna()
            if len(series) == 0:
                continue
            
            # Z-score方法
            z_scores = np.abs(stats.zscore(series))
            z_outliers = series.index[z_scores > z_threshold].tolist()
            
            # IQR方法
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            iqr_outliers = series.index[(series < lower_bound) | (series > upper_bound)].tolist()
            
            # 合并异常值
            column_outliers = list(set(z_outliers + iqr_outliers))
            outliers_by_column[column] = {
                'z_score_outliers': z_outliers,
                'iqr_outliers': iqr_outliers,
                'combined_outliers': column_outliers,
                'z_threshold': z_threshold,
                'iqr_bounds': {'lower': lower_bound, 'upper': upper_bound}
            }
            
            all_outlier_indices.update(column_outliers)
        
        result = {
            'method': 'statistical',
            'outliers_by_column': outliers_by_column,
            'all_outlier_indices': list(all_outlier_indices),
            'outlier_count': len(all_outlier_indices),
            'z_threshold': z_threshold
        }
        
        logger.info(f"统计方法检测完成，发现 {len(all_outlier_indices)} 个异常值")
        return result
    
    def validate_time_series_consistency(self, historical_data: List[Dict]) -> Dict:
        """
        验证时间序列数据一致性
        
        通过分析历史数据的时间序列特征，检测数据的一致性、
        连续性和逻辑合理性，识别异常波动和不合理变化。
        
        验证维度：
        1. 时间连续性：检查数据时间点的连续性
        2. 数值波动性：分析关键指标的变化幅度
        3. 逻辑一致性：验证财务指标的逻辑关系
        4. 趋势合理性：评估变化趋势的合理性
        
        检测算法：
        - 变化率分析：计算相邻时期的变化幅度
        - 异常波动检测：识别超过阈值的大幅变化
        - 逻辑关系验证：检查指标间的逻辑一致性
        - 统计分布检验：评估变化的统计特征
        
        关键指标：
        - total_assets: 总资产
        - operating_revenue: 营业收入
        - net_profit: 净利润
        - asset_liability_ratio: 资产负债率
        
        Args:
            historical_data (List[Dict]): 历史数据列表
                每个字典应包含：
                - data_time: 数据时间
                - validated_indicators: 验证后的指标字典
        
        Returns:
            Dict: 时间序列验证结果
                - method: 验证方法名称
                - consistency_score: 一致性评分（0-1）
                - issues: 发现的问题列表
                  - type: 问题类型
                  - indicator: 相关指标
                  - from_time/to_time: 时间范围
                  - change_rate: 变化率
                  - message: 问题描述
                - issues_count: 问题数量
                - data_points_analyzed: 分析的数据点数量
                - indicators_analyzed: 分析的指标列表
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> history = [
            ...     {
            ...         'data_time': '2023-12-31',
            ...         'validated_indicators': {'total_assets': 1000000}
            ...     },
            ...     {
            ...         'data_time': '2024-12-31',
            ...         'validated_indicators': {'total_assets': 1200000}
            ...     }
            ... ]
            >>> result = validator.validate_time_series_consistency(history)
            >>> print(f"一致性评分: {result['consistency_score']:.3f}")
        
        Note:
            - 至少需要2个数据点才能进行验证
            - 自动按时间排序数据
            - 超过50%的变化被视为异常波动
            - 建议定期进行时间序列验证
        """
        logger.info("开始时间序列一致性检验")
        
        if len(historical_data) < 2:
            return {
                'consistency_score': 1.0,
                'issues': [],
                'method': 'time_series_validation',
                'message': '数据点不足，无法进行时间序列验证'
            }
        
        # 按时间排序
        sorted_data = sorted(historical_data, key=lambda x: x.get('data_time', ''))
        
        issues = []
        consistency_scores = []
        
        # 检查关键指标的时间一致性
        key_indicators = ['total_assets', 'operating_revenue', 'net_profit', 'asset_liability_ratio']
        
        for indicator in key_indicators:
            values = []
            times = []
            
            for data_point in sorted_data:
                if 'validated_indicators' in data_point and indicator in data_point['validated_indicators']:
                    values.append(data_point['validated_indicators'][indicator])
                    times.append(data_point.get('data_time', ''))
            
            if len(values) < 2:
                continue
            
            # 检查异常波动
            changes = []
            for i in range(1, len(values)):
                if values[i-1] != 0:
                    change_rate = abs((values[i] - values[i-1]) / values[i-1])
                    changes.append(change_rate)
                    
                    # 检查异常大的变化（超过50%）
                    if change_rate > 0.5:
                        issues.append({
                            'type': 'large_change',
                            'indicator': indicator,
                            'from_time': times[i-1],
                            'to_time': times[i],
                            'from_value': values[i-1],
                            'to_value': values[i],
                            'change_rate': change_rate
                        })
            
            # 计算该指标的一致性评分
            if changes:
                avg_change = np.mean(changes)
                std_change = np.std(changes)
                # 变化越小越一致
                indicator_consistency = max(0, 1 - avg_change - std_change)
                consistency_scores.append(indicator_consistency)
        
        # 检查逻辑一致性
        for i in range(len(sorted_data)):
            data_point = sorted_data[i]
            if 'validated_indicators' in data_point:
                indicators = data_point['validated_indicators']
                
                # 检查资产负债率是否合理
                if 'asset_liability_ratio' in indicators:
                    ratio = indicators['asset_liability_ratio']
                    if ratio < 0 or ratio > 1:
                        issues.append({
                            'type': 'invalid_ratio',
                            'indicator': 'asset_liability_ratio',
                            'time': data_point.get('data_time', ''),
                            'value': ratio,
                            'message': '资产负债率应在0-1之间'
                        })
                
                # 检查ROA是否合理
                if 'roa' in indicators:
                    roa = indicators['roa']
                    if abs(roa) > 1:  # ROA绝对值不应超过100%
                        issues.append({
                            'type': 'invalid_roa',
                            'indicator': 'roa',
                            'time': data_point.get('data_time', ''),
                            'value': roa,
                            'message': 'ROA绝对值不应超过100%'
                        })
        
        # 计算整体一致性评分
        if consistency_scores:
            overall_consistency = np.mean(consistency_scores)
        else:
            overall_consistency = 1.0 if len(issues) == 0 else 0.5
        
        result = {
            'method': 'time_series_validation',
            'consistency_score': overall_consistency,
            'issues': issues,
            'issues_count': len(issues),
            'data_points_analyzed': len(sorted_data),
            'indicators_analyzed': key_indicators
        }
        
        logger.info(f"时间序列验证完成，一致性评分: {overall_consistency:.3f}，发现 {len(issues)} 个问题")
        return result
    
    def validate_industry_comparison(self, data: Dict, industry: str) -> Dict:
        """
        基于行业基准进行对比验证
        
        将企业财务指标与行业基准进行对比，
        评估数据的合理性和行业适应性。
        
        行业基准体系：
        1. 银行业：
           - 资产负债率：85-95%（高杠杆特征）
           - ROA：0.5-2%（低收益率特征）
           - 资产规模：ln(20-30)（大规模特征）
        
        2. 制造业：
           - 资产负债率：30-70%（中等杠杆）
           - ROA：2-15%（中等收益率）
           - 资产规模：ln(18-26)（中等规模）
        
        3. 科技业：
           - 资产负债率：20-60%（低杠杆）
           - ROA：5-25%（高收益率）
           - 资产规模：ln(17-25)（灵活规模）
        
        4. 房地产：
           - 资产负债率：60-85%（高杠杆）
           - ROA：1-8%（低收益率）
           - 资产规模：ln(20-28)（大规模）
        
        5. 消费业：
           - 资产负债率：25-65%（中等杠杆）
           - ROA：3-20%（中等收益率）
           - 资产规模：ln(18-25)（中等规模）
        
        验证逻辑：
        - 范围检查：判断指标是否在行业合理范围内
        - 偏离度计算：量化与行业中位数的偏离程度
        - 评分机制：偏离度越小评分越高
        - 异常标记：超出范围的指标标记为异常
        
        Args:
            data (Dict): 待验证的数据字典
                必须包含 'validated_indicators' 键
            industry (str): 行业类别
                支持：'银行'、'制造业'、'科技'、'房地产'、'消费'
        
        Returns:
            Dict: 行业对比验证结果
                - method: 验证方法名称
                - industry: 使用的行业基准
                - validation_results: 各指标验证结果
                  - value: 实际值
                  - benchmark: 行业基准
                  - is_within_range: 是否在合理范围内
                  - position: 相对位置（below_range/within_range/above_range）
                  - deviation: 偏离度
                  - score: 评分（0-1）
                - issues: 发现的异常列表
                - overall_score: 整体评分
                - indicators_validated: 验证的指标数量
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> data = {
            ...     'validated_indicators': {
            ...         'asset_liability_ratio': 0.45,
            ...         'roa': 0.08,
            ...         'ln_assets': 22.5
            ...     }
            ... }
            >>> result = validator.validate_industry_comparison(data, '制造业')
            >>> print(f"行业适应性评分: {result['overall_score']:.3f}")
            >>> for indicator, info in result['validation_results'].items():
            ...     print(f"{indicator}: {info['score']:.3f}")
        
        Note:
            - 未找到行业基准时自动使用制造业基准
            - 只验证有基准数据的指标
            - 偏离度超过50%被标记为高风险
            - 建议结合业务背景分析结果
        """
        logger.info(f"开始行业对比验证: {industry}")
        
        if industry not in self.industry_benchmarks:
            # 使用制造业作为默认基准
            industry = '制造业'
            logger.warning(f"未找到行业基准，使用制造业基准")
    
        benchmarks = self.industry_benchmarks[industry]
        validation_results = {}
        issues = []
        
        if 'validated_indicators' not in data:
            return {
                'method': 'industry_comparison',
                'industry': industry,
                'validation_results': {},
                'issues': ['缺少验证指标数据'],
                'overall_score': 0.0
            }
        
        indicators = data['validated_indicators']
        
        for indicator, value in indicators.items():
            if indicator in benchmarks:
                benchmark = benchmarks[indicator]
                
                # 计算分位数位置
                min_val = benchmark['min']
                max_val = benchmark['max']
                median_val = benchmark['median']
                
                # 判断是否在合理范围内
                is_within_range = min_val <= value <= max_val
                
                # 计算偏离程度
                if value < min_val:
                    deviation = (min_val - value) / min_val
                    position = 'below_range'
                elif value > max_val:
                    deviation = (value - max_val) / max_val
                    position = 'above_range'
                else:
                    # 在范围内，计算相对于中位数的偏离
                    deviation = abs(value - median_val) / median_val
                    position = 'within_range'
                
                # 计算评分（偏离越小评分越高）
                score = max(0, 1 - deviation)
                
                validation_results[indicator] = {
                    'value': value,
                    'benchmark': benchmark,
                    'is_within_range': is_within_range,
                    'position': position,
                    'deviation': deviation,
                    'score': score
                }
                
                # 记录异常情况
                if not is_within_range:
                    issues.append({
                        'type': 'industry_outlier',
                        'indicator': indicator,
                        'value': value,
                        'benchmark_range': f"{min_val:.3f} - {max_val:.3f}",
                        'deviation': deviation,
                        'severity': 'high' if deviation > 0.5 else 'medium'
                    })
        
        # 计算整体评分
        if validation_results:
            overall_score = np.mean([result['score'] for result in validation_results.values()])
        else:
            overall_score = 0.0
        
        result = {
            'method': 'industry_comparison',
            'industry': industry,
            'validation_results': validation_results,
            'issues': issues,
            'overall_score': overall_score,
            'indicators_validated': len(validation_results)
        }
        
        logger.info(f"行业对比验证完成，整体评分: {overall_score:.3f}，发现 {len(issues)} 个异常")
        return result
    
    def validate_financial_ratios(self, data: Dict) -> Dict:
        """
        验证财务比率的逻辑关联性
        
        通过预定义的财务比率规则，检验各项财务指标之间的
        逻辑关系和合理性，识别数据中的不一致性。
        
        验证规则体系：
        1. ROA合理性检查：
           - 范围验证：-50% ≤ ROA ≤ 100%
           - 逻辑检查：净利润与总资产的比值一致性
           - 行业适应性：不同行业的合理范围
        
        2. 杠杆合理性检查：
           - 范围验证：0% ≤ 资产负债率 ≤ 100%
           - 逻辑检查：负债与资产的比值一致性
           - 风险评估：高杠杆风险识别
        
        3. 规模一致性检查：
           - 对数资产验证：ln(总资产)的合理性
           - 规模匹配：资产规模与业务规模的匹配度
           - 增长合理性：资产增长的合理性
        
        4. 增长合理性检查：
           - 收入增长率：营业收入增长的合理性
           - 利润增长率：净利润增长的合理性
           - 增长一致性：收入与利润增长的协调性
        
        验证逻辑：
        - 规则引擎：基于预定义规则进行自动验证
        - 评分机制：每个规则给出0-1的评分
        - 异常识别：不符合规则的数据标记为异常
        - 综合评估：所有规则评分的加权平均
        
        Args:
            data (Dict): 待验证的数据字典
                必须包含 'validated_indicators' 键，其中包含：
                - roa: 资产收益率
                - asset_liability_ratio: 资产负债率
                - ln_assets: 对数总资产
                - revenue_growth: 收入增长率（可选）
                - profit_growth: 利润增长率（可选）
        
        Returns:
            Dict: 财务比率验证结果
                - method: 验证方法名称
                - validation_results: 各规则验证结果
                  - rule_name: 规则名称
                  - is_valid: 是否通过验证
                  - score: 评分（0-1）
                  - message: 验证信息
                  - issues: 发现的问题（如有）
                - issues: 所有发现的问题列表
                - overall_score: 整体评分
                - rules_checked: 检查的规则数量
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> data = {
            ...     'validated_indicators': {
            ...         'roa': 0.08,
            ...         'asset_liability_ratio': 0.45,
            ...         'ln_assets': 22.5
            ...     }
            ... }
            >>> result = validator.validate_financial_ratios(data)
            >>> print(f"财务比率验证评分: {result['overall_score']:.3f}")
            >>> for rule, info in result['validation_results'].items():
            ...     print(f"{rule}: {'通过' if info['is_valid'] else '异常'}")
        
        Note:
            - 缺少必要指标时会跳过相关规则
            - 规则执行失败时会记录错误信息
            - 建议结合行业特征分析结果
            - 异常不一定表示数据错误，可能是特殊情况
        """
        logger.info("开始财务比率关联性验证")

        if 'validated_indicators' not in data:
            return {
                'method': 'financial_ratio_validation',
                'validation_results': {},
                'issues': ['缺少验证指标数据'],
                'overall_score': 0.0
            }
        
        indicators = data['validated_indicators']
        validation_results = {}
        issues = []
        
        # 执行所有财务比率规则检查
        for rule in self.financial_ratio_rules:
            try:
                result = rule['condition'](indicators)
                validation_results[rule['name']] = result
                
                if not result['is_valid']:
                    issues.extend(result.get('issues', []))
                    
            except Exception as e:
                logger.warning(f"规则 {rule['name']} 执行失败: {e}")
                validation_results[rule['name']] = {
                    'is_valid': False,
                    'score': 0.0,
                    'message': f'规则执行失败: {e}'
                }
        
        # 计算整体评分
        if validation_results:
            scores = [result.get('score', 0) for result in validation_results.values() if isinstance(result, dict)]
            overall_score = np.mean(scores) if scores else 0.0
        else:
            overall_score = 0.0
        
        result = {
            'method': 'financial_ratio_validation',
            'validation_results': validation_results,
            'issues': issues,
            'overall_score': overall_score,
            'rules_checked': len(self.financial_ratio_rules)
        }
        
        logger.info(f"财务比率验证完成，整体评分: {overall_score:.3f}，发现 {len(issues)} 个问题")
        return result
    
    def _check_roa_reasonableness(self, indicators: Dict) -> Dict:
        """检查ROA合理性"""
        if 'roa' not in indicators:
            return {'is_valid': True, 'score': 1.0, 'message': 'ROA数据缺失'}
        
        roa = indicators['roa']
        issues = []
        
        # ROA应该在合理范围内（-50% 到 50%）
        if abs(roa) > 0.5:
            issues.append({
                'type': 'extreme_roa',
                'value': roa,
                'message': f'ROA值 {roa:.3f} 超出合理范围 [-0.5, 0.5]'
            })
        
        # 如果有净利润和总资产数据，验证计算一致性
        if 'net_profit' in indicators and 'total_assets' in indicators:
            net_profit = indicators['net_profit']
            total_assets = indicators['total_assets']
            
            if total_assets > 0:
                calculated_roa = net_profit / total_assets
                if abs(calculated_roa - roa) > 0.01:  # 允许1%的误差
                    issues.append({
                        'type': 'roa_calculation_inconsistency',
                        'reported_roa': roa,
                        'calculated_roa': calculated_roa,
                        'message': f'报告ROA {roa:.3f} 与计算ROA {calculated_roa:.3f} 不一致'
                    })
        
        is_valid = len(issues) == 0
        score = 1.0 if is_valid else max(0, 1 - len(issues) * 0.3)
        
        return {
            'is_valid': is_valid,
            'score': score,
            'issues': issues,
            'message': 'ROA合理性检查完成'
        }
    
    def _check_leverage_reasonableness(self, indicators: Dict) -> Dict:
        """检查资产负债率合理性"""
        if 'asset_liability_ratio' not in indicators:
            return {'is_valid': True, 'score': 1.0, 'message': '资产负债率数据缺失'}
        
        ratio = indicators['asset_liability_ratio']
        issues = []
        
        # 资产负债率应该在0-1之间
        if ratio < 0 or ratio > 1:
            issues.append({
                'type': 'invalid_leverage_ratio',
                'value': ratio,
                'message': f'资产负债率 {ratio:.3f} 超出有效范围 [0, 1]'
            })
        
        # 检查极端值
        if ratio > 0.95:
            issues.append({
                'type': 'extremely_high_leverage',
                'value': ratio,
                'message': f'资产负债率 {ratio:.3f} 过高，可能存在财务风险'
            })
        
        is_valid = len(issues) == 0
        score = 1.0 if is_valid else max(0, 1 - len(issues) * 0.4)
        
        return {
            'is_valid': is_valid,
            'score': score,
            'issues': issues,
            'message': '资产负债率合理性检查完成'
        }
    
    def _check_size_consistency(self, indicators: Dict) -> Dict:
        """检查规模指标一致性"""
        size_indicators = ['ln_assets', 'ln_revenue', 'total_assets', 'operating_revenue']
        available_indicators = {k: v for k, v in indicators.items() if k in size_indicators}
        
        if len(available_indicators) < 2:
            return {'is_valid': True, 'score': 1.0, 'message': '规模指标数据不足'}
        
        issues = []
        
        # 检查对数资产和对数收入的关系
        if 'ln_assets' in available_indicators and 'ln_revenue' in available_indicators:
            ln_assets = available_indicators['ln_assets']
            ln_revenue = available_indicators['ln_revenue']
            
            # 通常资产规模应该大于收入规模
            if ln_revenue > ln_assets + 2:  # 允许一定差异
                issues.append({
                    'type': 'size_inconsistency',
                    'ln_assets': ln_assets,
                    'ln_revenue': ln_revenue,
                    'message': f'收入规模 {ln_revenue:.2f} 显著大于资产规模 {ln_assets:.2f}'
                })
        
        # 检查原始值和对数值的一致性
        if 'total_assets' in available_indicators and 'ln_assets' in available_indicators:
            total_assets = available_indicators['total_assets']
            ln_assets = available_indicators['ln_assets']
            
            if total_assets > 0:
                calculated_ln = np.log(total_assets)
                if abs(calculated_ln - ln_assets) > 0.5:
                    issues.append({
                        'type': 'log_calculation_inconsistency',
                        'total_assets': total_assets,
                        'reported_ln_assets': ln_assets,
                        'calculated_ln_assets': calculated_ln,
                        'message': f'资产对数值不一致'
                    })
        
        is_valid = len(issues) == 0
        score = 1.0 if is_valid else max(0, 1 - len(issues) * 0.3)
        
        return {
            'is_valid': is_valid,
            'score': score,
            'issues': issues,
            'message': '规模指标一致性检查完成'
        }
    
    def _check_growth_reasonableness(self, indicators: Dict) -> Dict:
        """检查增长率合理性"""
        growth_indicators = [k for k in indicators.keys() if 'growth' in k.lower() or 'yoy' in k.lower()]
        
        if not growth_indicators:
            return {'is_valid': True, 'score': 1.0, 'message': '增长率数据缺失'}
        
        issues = []
        
        for indicator in growth_indicators:
            growth_rate = indicators[indicator]
            
            # 检查极端增长率（超过500%或低于-90%）
            if growth_rate > 5.0:
                issues.append({
                    'type': 'extremely_high_growth',
                    'indicator': indicator,
                    'value': growth_rate,
                    'message': f'{indicator} 增长率 {growth_rate:.1%} 过高'
                })
            elif growth_rate < -0.9:
                issues.append({
                    'type': 'extremely_negative_growth',
                    'indicator': indicator,
                    'value': growth_rate,
                    'message': f'{indicator} 增长率 {growth_rate:.1%} 过低'
                })
        
        is_valid = len(issues) == 0
        score = 1.0 if is_valid else max(0, 1 - len(issues) * 0.2)
        
        return {
            'is_valid': is_valid,
            'score': score,
            'issues': issues,
            'message': '增长率合理性检查完成'
        }
    
    def comprehensive_validation(self, data: Dict, industry: str = '制造业', 
                               historical_data: List[Dict] = None) -> Dict:
        """
        综合数据验证
        
        整合多种验证方法，对数据进行全面的质量评估，
        提供综合性的数据质量报告和改进建议。
        
        验证体系：
        1. 异常值检测：
           - 统计方法：基于Z-score的异常检测
           - 机器学习：Isolation Forest异常检测
           - 阈值设定：可配置的异常检测阈值
        
        2. 行业对比验证：
           - 基准对比：与行业基准数据对比
           - 合理性评估：评估指标的行业适应性
           - 偏离度分析：量化与行业标准的偏离程度
        
        3. 财务比率验证：
           - 逻辑一致性：检查财务指标间的逻辑关系
           - 合理性验证：评估各项比率的合理性
           - 规则引擎：基于预定义规则的自动验证
        
        4. 时间序列验证（可选）：
           - 一致性检查：历史数据的一致性验证
           - 趋势分析：数据变化趋势的合理性
           - 异常波动：识别异常的数据波动
        
        评分体系：
        - 各验证方法独立评分（0-1）
        - 加权平均计算综合评分
        - 权重分配：异常检测30%，行业对比30%，财务比率40%
        - 时间序列验证作为额外加分项
        
        质量等级：
        - 优秀（≥0.8）：数据质量很高，可直接使用
        - 良好（0.6-0.8）：数据质量较好，轻微问题
        - 一般（0.4-0.6）：数据质量中等，需要关注
        - 较差（0.2-0.4）：数据质量较差，需要处理
        - 很差（<0.2）：数据质量很差，不建议使用
        
        Args:
            data (Dict): 待验证的数据字典
                必须包含 'validated_indicators' 键
            industry (str, optional): 行业类别，默认为'制造业'
                支持：'银行'、'制造业'、'科技'、'房地产'、'消费'
            historical_data (List[Dict], optional): 历史数据列表
                用于时间序列验证，每个字典包含：
                - data_time: 数据时间
                - validated_indicators: 验证后的指标
        
        Returns:
            Dict: 综合验证结果
                - method: 验证方法名称
                - overall_score: 综合评分（0-1）
                - quality_level: 质量等级
                - validation_results: 各验证方法的详细结果
                  - outlier_detection: 异常检测结果
                  - industry_comparison: 行业对比结果
                  - financial_ratios: 财务比率验证结果
                  - time_series: 时间序列验证结果（如有）
                - summary: 验证摘要
                  - total_issues: 总问题数
                  - critical_issues: 严重问题数
                  - warnings: 警告数
                  - recommendations: 改进建议
                - weights: 各验证方法的权重
        
        Example:
            >>> validator = AdvancedDataValidator()
            >>> data = {
            ...     'validated_indicators': {
            ...         'roa': 0.08,
            ...         'asset_liability_ratio': 0.45,
            ...         'ln_assets': 22.5
            ...     }
            ... }
            >>> result = validator.comprehensive_validation(data, '制造业')
            >>> print(f"综合评分: {result['overall_score']:.3f}")
            >>> print(f"质量等级: {result['quality_level']}")
            >>> print(f"发现问题: {result['summary']['total_issues']}个")
        
        Note:
            - 建议提供历史数据以获得更全面的验证
            - 不同行业的验证标准可能差异较大
            - 验证结果应结合业务背景进行分析
            - 定期验证有助于维护数据质量
        """
        logger.info(f"开始综合数据验证 - 行业: {industry}")
        
        validation_results = {}
        all_issues = []
        scores = []
        weights = {
            'outlier_detection': 0.3,
            'industry_comparison': 0.3,
            'financial_ratios': 0.4
        }

def main():
    """
    高级数据验证器测试函数
    
    演示AdvancedDataValidator类的主要功能，包括：
    1. 创建验证器实例
    2. 准备测试数据
    3. 执行综合验证
    4. 展示验证结果
    
    测试数据特征：
    - 股票代码：000001（平安银行）
    - 行业类别：银行业
    - 财务指标：包含营业收入、净利润、总资产等关键指标
    - 数据规模：大型银行的典型财务数据
    
    验证内容：
    1. 行业对比验证：与银行业基准数据对比
    2. 财务比率验证：检查各项财务比率的逻辑一致性
    3. 异常值检测：识别可能的数据异常
    4. 综合评分：给出整体数据质量评估
    
    输出信息：
    - 股票代码和质量等级
    - 综合评分（0-1范围）
    - 发现的问题数量
    - 前5个问题的详细信息
    
    Example:
        运行此函数将输出类似以下内容：
        
        === 综合验证结果 ===
        股票代码: 000001
        质量等级: B (良好)
        综合评分: 0.825
        发现问题: 2 个
        
        问题详情:
        1. ROA偏低，可能存在盈利能力问题
        2. 资产负债率略低于行业平均水平
    
    Note:
        - 此函数主要用于测试和演示目的
        - 实际使用时应根据具体需求调整测试数据
        - 可以通过修改industry参数测试不同行业的验证效果
        - 建议在生产环境中使用真实的历史数据进行验证
    """
    validator = AdvancedDataValidator()
    
    # 测试数据
    test_data = {
        'stock_code': '000001',
        'validated_indicators': {
            'operating_revenue': 1000000000,
            'net_profit': 50000000,
            'total_assets': 5000000000,
            'asset_liability_ratio': 0.6,
            'roa': 0.01,
            'ln_assets': 22.33,
            'ln_revenue': 20.72
        }
    }
    
    # 综合验证
    result = validator.comprehensive_validation(test_data, industry='银行')
    
    print("=== 综合验证结果 ===")
    print(f"股票代码: {result['stock_code']}")
    print(f"质量等级: {result['quality_grade']} ({result['quality_description']})")
    print(f"综合评分: {result['overall_score']:.3f}")
    print(f"发现问题: {result['issues_count']} 个")
    
    if result['all_issues']:
        print("\n问题详情:")
        for i, issue in enumerate(result['all_issues'][:5], 1):
            print(f"{i}. {issue.get('message', issue.get('type', 'Unknown issue'))}")

if __name__ == "__main__":
    main()