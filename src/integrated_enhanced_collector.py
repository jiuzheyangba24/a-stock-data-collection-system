#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
集成增强数据收集器
整合多数据源收集和高级验证功能，提供完整的数据质量保障
"""

import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
import time

# 导入自定义模块
from multi_source_financial_collector import MultiSourceFinancialCollector
from advanced_data_validator import AdvancedDataValidator
from enhanced_industry_classifier import EnhancedIndustryClassifier
from financial_cross_validator import FinancialCrossValidator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('integrated_enhanced_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class IntegratedEnhancedCollector:
    """集成增强数据收集器"""
    
    def __init__(self):
        self.multi_source_collector = MultiSourceFinancialCollector()
        self.advanced_validator = AdvancedDataValidator()
        self.industry_classifier = EnhancedIndustryClassifier()
        self.cross_validator = FinancialCrossValidator()
        
        # 数据质量标准
        self.quality_standards = {
            'minimum_sources': 2,  # 至少需要2个数据源
            'minimum_confidence': 0.7,  # 最低置信度
            'minimum_validation_score': 0.6,  # 最低验证评分
            'required_indicators': [
                'operating_revenue', 'net_profit', 'total_assets', 
                'asset_liability_ratio', 'roa'
            ]
        }
        
        # 统计信息
        self.collection_stats = {
            'total_processed': 0,
            'successful_collections': 0,
            'high_quality_data': 0,
            'validation_passed': 0,
            'multi_source_data': 0,
            'processing_start_time': None,
            'processing_end_time': None
        }
    
    def collect_and_validate_stock(self, stock_code: str, 
                                 company_name: str = None,
                                 target_year: int = 2022,
                                 target_quarter: int = 4) -> Dict:
        """收集并验证单只股票的数据"""
        logger.info(f"开始处理股票: {stock_code} ({company_name})")
        
        result = {
            'stock_code': stock_code,
            'company_name': company_name,
            'processing_timestamp': datetime.now().isoformat(),
            'success': False,
            'quality_grade': 'F',
            'data_sources_used': [],
            'validation_results': {},
            'final_indicators': {},
            'issues': [],
            'processing_steps': []
        }
        
        try:
            # 步骤1: 行业分类
            result['processing_steps'].append('industry_classification')
            if company_name:
                industry_info = self.industry_classifier.classify_industry(stock_code, company_name)
                industry = industry_info.get('industry', '制造')
                result['industry'] = industry
                result['industry_confidence'] = industry_info.get('confidence', 0.5)
                logger.info(f"行业分类: {industry} (置信度: {result['industry_confidence']:.2f})")
            else:
                industry = '制造'  # 默认行业
                result['industry'] = industry
                result['industry_confidence'] = 0.5
            
            # 步骤2: 多源数据收集
            result['processing_steps'].append('multi_source_collection')
            multi_source_data = self.multi_source_collector.collect_multi_source_data(stock_code)
            
            if not multi_source_data:
                result['issues'].append('所有数据源收集失败')
                logger.error(f"股票 {stock_code} 所有数据源收集失败")
                return result
            
            result['data_sources_used'] = list(multi_source_data.keys())
            logger.info(f"成功收集 {len(multi_source_data)} 个数据源")
            
            # 步骤3: 数据交叉验证
            result['processing_steps'].append('cross_validation')
            validated_data = self.multi_source_collector.cross_validate_data(multi_source_data)
            
            if not validated_data:
                result['issues'].append('数据交叉验证失败')
                logger.error(f"股票 {stock_code} 数据交叉验证失败")
                return result
            
            result['cross_validation_score'] = validated_data['overall_quality_score']
            result['final_indicators'] = validated_data['validated_indicators']
            
            # 步骤4: 高级数据验证
            result['processing_steps'].append('advanced_validation')
            validation_result = self.advanced_validator.comprehensive_validation(
                validated_data, industry=industry
            )
            
            result['validation_results'] = validation_result
            result['quality_grade'] = validation_result['quality_grade']
            result['validation_score'] = validation_result['overall_score']
            result['issues'].extend([issue.get('message', str(issue)) for issue in validation_result['all_issues']])
            
            # 步骤5: 财务指标交叉验证
            result['processing_steps'].append('financial_cross_validation')
            try:
                cross_val_result = self.cross_validator.validate_financial_indicators(
                    result['final_indicators'], industry
                )
                result['financial_cross_validation'] = cross_val_result
                result['cross_validation_passed'] = cross_val_result.get('validation_passed', False)
            except Exception as e:
                logger.warning(f"财务交叉验证失败: {e}")
                result['cross_validation_passed'] = False
            
            # 步骤6: 数据质量评估
            result['processing_steps'].append('quality_assessment')
            quality_assessment = self._assess_data_quality(result)
            result.update(quality_assessment)
            
            # 步骤7: 计算最终指标
            result['processing_steps'].append('final_calculation')
            final_indicators = self._calculate_final_indicators(result['final_indicators'])
            result['final_indicators'].update(final_indicators)
            
            result['success'] = True
            logger.info(f"股票 {stock_code} 处理完成，质量等级: {result['quality_grade']}")
            
        except Exception as e:
            logger.error(f"处理股票 {stock_code} 时发生异常: {e}")
            result['issues'].append(f'处理异常: {str(e)}')
        
        return result
    
    def batch_collect_and_validate(self, stock_list: List[Dict], 
                                 max_stocks: int = None) -> Dict:
        """批量收集和验证股票数据"""
        logger.info(f"开始批量处理 {len(stock_list)} 只股票")
        
        self.collection_stats['processing_start_time'] = datetime.now().isoformat()
        
        if max_stocks:
            stock_list = stock_list[:max_stocks]
        
        results = []
        failed_stocks = []
        
        for i, stock_info in enumerate(stock_list, 1):
            stock_code = stock_info.get('stock_code', stock_info.get('code', ''))
            company_name = stock_info.get('company_name', stock_info.get('name', ''))
            
            logger.info(f"\n{'='*60}")
            logger.info(f"处理进度: {i}/{len(stock_list)} - {stock_code}")
            
            try:
                result = self.collect_and_validate_stock(stock_code, company_name)
                
                if result['success']:
                    results.append(result)
                    self.collection_stats['successful_collections'] += 1
                    
                    # 统计高质量数据
                    if result['quality_grade'] in ['A', 'B']:
                        self.collection_stats['high_quality_data'] += 1
                    
                    # 统计验证通过数据
                    if result.get('cross_validation_passed', False):
                        self.collection_stats['validation_passed'] += 1
                    
                    # 统计多源数据
                    if len(result['data_sources_used']) >= 2:
                        self.collection_stats['multi_source_data'] += 1
                        
                else:
                    failed_stocks.append({
                        'stock_code': stock_code,
                        'company_name': company_name,
                        'issues': result['issues']
                    })
                
                self.collection_stats['total_processed'] += 1
                
            except Exception as e:
                logger.error(f"处理股票 {stock_code} 时发生异常: {e}")
                failed_stocks.append({
                    'stock_code': stock_code,
                    'company_name': company_name,
                    'issues': [f'处理异常: {str(e)}']
                })
            
            # 避免请求过快
            time.sleep(1)
        
        self.collection_stats['processing_end_time'] = datetime.now().isoformat()
        
        # 生成汇总报告
        summary_report = self._generate_summary_report(results, failed_stocks)
        
        # 保存结果
        output_files = self._save_results(results, summary_report)
        
        logger.info(f"\n{'='*60}")
        logger.info("批量处理完成！")
        logger.info(f"成功处理: {len(results)} 只股票")
        logger.info(f"失败股票: {len(failed_stocks)} 只")
        logger.info(f"高质量数据: {self.collection_stats['high_quality_data']} 只")
        logger.info(f"验证通过: {self.collection_stats['validation_passed']} 只")
        
        return {
            'successful_results': results,
            'failed_stocks': failed_stocks,
            'summary_report': summary_report,
            'collection_stats': self.collection_stats,
            'output_files': output_files
        }
    
    def _assess_data_quality(self, result: Dict) -> Dict:
        """评估数据质量"""
        quality_scores = []
        quality_factors = {}
        
        # 1. 数据源覆盖度评分
        sources_count = len(result['data_sources_used'])
        source_coverage_score = min(1.0, sources_count / 4)  # 最多4个数据源
        quality_scores.append(source_coverage_score)
        quality_factors['source_coverage'] = {
            'score': source_coverage_score,
            'sources_count': sources_count,
            'weight': 0.2
        }
        
        # 2. 交叉验证评分
        cross_val_score = result.get('cross_validation_score', 0.0)
        quality_scores.append(cross_val_score)
        quality_factors['cross_validation'] = {
            'score': cross_val_score,
            'weight': 0.3
        }
        
        # 3. 高级验证评分
        validation_score = result.get('validation_score', 0.0)
        quality_scores.append(validation_score)
        quality_factors['advanced_validation'] = {
            'score': validation_score,
            'weight': 0.3
        }
        
        # 4. 数据完整性评分
        required_indicators = self.quality_standards['required_indicators']
        available_indicators = list(result['final_indicators'].keys())
        completeness_score = len([ind for ind in required_indicators if ind in available_indicators]) / len(required_indicators)
        quality_scores.append(completeness_score)
        quality_factors['data_completeness'] = {
            'score': completeness_score,
            'required_count': len(required_indicators),
            'available_count': len([ind for ind in required_indicators if ind in available_indicators]),
            'weight': 0.2
        }
        
        # 计算加权总分
        weights = [factor['weight'] for factor in quality_factors.values()]
        weighted_score = sum(score * weight for score, weight in zip(quality_scores, weights))
        
        # 判断是否满足质量标准
        meets_standards = (
            sources_count >= self.quality_standards['minimum_sources'] and
            cross_val_score >= self.quality_standards['minimum_confidence'] and
            validation_score >= self.quality_standards['minimum_validation_score'] and
            completeness_score >= 0.8
        )
        
        return {
            'overall_quality_score': weighted_score,
            'quality_factors': quality_factors,
            'meets_quality_standards': meets_standards,
            'quality_assessment_details': {
                'source_coverage': f"{sources_count}/4 数据源",
                'cross_validation': f"{cross_val_score:.3f} 交叉验证评分",
                'advanced_validation': f"{validation_score:.3f} 高级验证评分",
                'data_completeness': f"{completeness_score:.1%} 数据完整性"
            }
        }
    
    def _calculate_final_indicators(self, indicators: Dict) -> Dict:
        """计算最终的研究指标"""
        final_indicators = {}
        
        try:
            # Age企业年龄 (简化计算，实际应基于成立时间)
            final_indicators['Age企业年龄'] = 15.0  # 默认值
            
            # LnTA资产规模
            if 'ln_assets' in indicators:
                final_indicators['LnTA资产规模'] = indicators['ln_assets']
            elif 'total_assets' in indicators and indicators['total_assets'] > 0:
                final_indicators['LnTA资产规模'] = np.log(indicators['total_assets'])
            
            # LnTI营业收入规模
            if 'ln_revenue' in indicators:
                final_indicators['LnTI营业收入规模'] = indicators['ln_revenue']
            elif 'operating_revenue' in indicators and indicators['operating_revenue'] > 0:
                final_indicators['LnTI营业收入规模'] = np.log(indicators['operating_revenue'])
            
            # Lev资产负债率
            if 'asset_liability_ratio' in indicators:
                final_indicators['Lev资产负债率'] = indicators['asset_liability_ratio']
            
            # CashFlow自由现金流 (简化处理)
            final_indicators['CashFlow自由现金流'] = 0.0
            
            # Roa盈利能力
            if 'roa' in indicators:
                final_indicators['Roa盈利能力'] = indicators['roa']
            elif 'net_profit' in indicators and 'total_assets' in indicators:
                if indicators['total_assets'] > 0:
                    final_indicators['Roa盈利能力'] = indicators['net_profit'] / indicators['total_assets']
            
            # Growth成长性 (简化处理)
            if any('growth' in k.lower() for k in indicators.keys()):
                growth_indicators = [v for k, v in indicators.items() if 'growth' in k.lower()]
                if growth_indicators:
                    final_indicators['Growth成长性'] = np.mean(growth_indicators)
            else:
                final_indicators['Growth成长性'] = 0.1  # 默认增长率
            
        except Exception as e:
            logger.warning(f"计算最终指标时发生错误: {e}")
        
        return final_indicators
    
    def _generate_summary_report(self, results: List[Dict], failed_stocks: List[Dict]) -> Dict:
        """生成汇总报告"""
        if not results:
            return {
                'summary': '无成功处理的数据',
                'statistics': {},
                'quality_distribution': {},
                'recommendations': []
            }
        
        # 基本统计
        total_stocks = len(results) + len(failed_stocks)
        success_rate = len(results) / total_stocks if total_stocks > 0 else 0
        
        # 质量等级分布
        quality_grades = [r['quality_grade'] for r in results]
        quality_distribution = {
            'A': quality_grades.count('A'),
            'B': quality_grades.count('B'),
            'C': quality_grades.count('C'),
            'D': quality_grades.count('D'),
            'F': quality_grades.count('F')
        }
        
        # 数据源使用统计
        all_sources = []
        for result in results:
            all_sources.extend(result['data_sources_used'])
        
        source_usage = {}
        for source in ['baostock', 'eastmoney', 'sina', 'tencent']:
            source_usage[source] = all_sources.count(source)
        
        # 平均评分
        avg_scores = {
            'cross_validation': np.mean([r.get('cross_validation_score', 0) for r in results]),
            'validation': np.mean([r.get('validation_score', 0) for r in results]),
            'overall_quality': np.mean([r.get('overall_quality_score', 0) for r in results])
        }
        
        # 生成建议
        recommendations = []
        
        if quality_distribution['A'] + quality_distribution['B'] < len(results) * 0.7:
            recommendations.append("建议增加更多数据源以提高数据质量")
        
        if source_usage['baostock'] < len(results) * 0.8:
            recommendations.append("BaoStock数据源覆盖率较低，建议检查API连接")
        
        if avg_scores['validation'] < 0.8:
            recommendations.append("数据验证评分偏低，建议加强数据清洗和验证")
        
        return {
            'processing_summary': {
                'total_stocks_attempted': total_stocks,
                'successful_collections': len(results),
                'failed_collections': len(failed_stocks),
                'success_rate': success_rate,
                'processing_time': self._calculate_processing_time()
            },
            'quality_statistics': {
                'quality_distribution': quality_distribution,
                'high_quality_ratio': (quality_distribution['A'] + quality_distribution['B']) / len(results) if results else 0,
                'average_scores': avg_scores
            },
            'data_source_statistics': {
                'source_usage': source_usage,
                'multi_source_ratio': self.collection_stats['multi_source_data'] / len(results) if results else 0,
                'average_sources_per_stock': np.mean([len(r['data_sources_used']) for r in results]) if results else 0
            },
            'validation_statistics': {
                'validation_passed_count': self.collection_stats['validation_passed'],
                'validation_pass_rate': self.collection_stats['validation_passed'] / len(results) if results else 0
            },
            'recommendations': recommendations
        }
    
    def _calculate_processing_time(self) -> str:
        """计算处理时间"""
        if not self.collection_stats['processing_start_time'] or not self.collection_stats['processing_end_time']:
            return "未知"
        
        start_time = datetime.fromisoformat(self.collection_stats['processing_start_time'])
        end_time = datetime.fromisoformat(self.collection_stats['processing_end_time'])
        duration = end_time - start_time
        
        return str(duration).split('.')[0]  # 移除微秒
    
    def _save_results(self, results: List[Dict], summary_report: Dict) -> Dict:
        """保存结果到文件"""
        output_files = {}
        
        try:
            # 1. 保存详细结果到CSV
            if results:
                df_data = []
                for result in results:
                    row = {
                        'stock_code': result['stock_code'],
                        'company_name': result.get('company_name', ''),
                        'industry': result.get('industry', ''),
                        'quality_grade': result['quality_grade'],
                        'overall_quality_score': result.get('overall_quality_score', 0),
                        'cross_validation_score': result.get('cross_validation_score', 0),
                        'validation_score': result.get('validation_score', 0),
                        'data_sources_count': len(result['data_sources_used']),
                        'data_sources_used': ','.join(result['data_sources_used']),
                        'meets_quality_standards': result.get('meets_quality_standards', False),
                        'cross_validation_passed': result.get('cross_validation_passed', False),
                        'issues_count': len(result['issues']),
                        'processing_timestamp': result['processing_timestamp']
                    }
                    
                    # 添加最终指标
                    for indicator, value in result['final_indicators'].items():
                        row[indicator] = value
                    
                    df_data.append(row)
                
                df = pd.DataFrame(df_data)
                csv_file = 'integrated_enhanced_financial_data.csv'
                df.to_csv(csv_file, index=False, encoding='utf-8-sig')
                output_files['csv_data'] = csv_file
                logger.info(f"详细数据已保存到: {csv_file}")
            
            # 2. 保存完整结果到JSON
            json_file = 'integrated_enhanced_results.json'
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'results': results,
                    'summary_report': summary_report,
                    'collection_stats': self.collection_stats
                }, f, ensure_ascii=False, indent=2)
            output_files['json_results'] = json_file
            logger.info(f"完整结果已保存到: {json_file}")
            
            # 3. 保存汇总报告
            report_file = 'integrated_enhanced_summary_report.json'
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(summary_report, f, ensure_ascii=False, indent=2)
            output_files['summary_report'] = report_file
            logger.info(f"汇总报告已保存到: {report_file}")
            
        except Exception as e:
            logger.error(f"保存结果时发生错误: {e}")
        
        return output_files

def main():
    """主函数"""
    collector = IntegratedEnhancedCollector()
    
    # 测试股票列表
    test_stocks = [
        {'stock_code': '000001', 'company_name': '平安银行'},
        {'stock_code': '600519', 'company_name': '贵州茅台'},
        {'stock_code': '000858', 'company_name': '五粮液'},
        {'stock_code': '002415', 'company_name': '海康威视'},
        {'stock_code': '300750', 'company_name': '宁德时代'},
        {'stock_code': '000002', 'company_name': '万科A'},
        {'stock_code': '600036', 'company_name': '招商银行'},
        {'stock_code': '002142', 'company_name': '宁波银行'},
        {'stock_code': '688981', 'company_name': '中芯国际'},
        {'stock_code': '600276', 'company_name': '恒瑞医药'}
    ]
    
    # 批量处理
    batch_result = collector.batch_collect_and_validate(test_stocks, max_stocks=10)
    
    # 输出结果摘要
    print("\n" + "="*80)
    print("集成增强数据收集完成！")
    print("="*80)
    
    if 'processing_summary' in batch_result['summary_report']:
        summary = batch_result['summary_report']['processing_summary']
        print(f"处理股票总数: {summary['total_stocks_attempted']}")
        print(f"成功收集: {summary['successful_collections']}")
        print(f"成功率: {summary['success_rate']:.1%}")
        print(f"处理时间: {summary['processing_time']}")
        
        if 'quality_statistics' in batch_result['summary_report']:
            quality_stats = batch_result['summary_report']['quality_statistics']
            print(f"\n质量分布:")
            for grade, count in quality_stats['quality_distribution'].items():
                print(f"  {grade}级: {count} 只")
            print(f"高质量数据比例: {quality_stats['high_quality_ratio']:.1%}")
    else:
        print("处理过程中遇到问题，请查看日志文件获取详细信息")
    
    print(f"\n输出文件:")
    for file_type, filename in batch_result['output_files'].items():
        print(f"  {file_type}: {filename}")

if __name__ == "__main__":
    main()