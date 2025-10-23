#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
腾讯财经数据质量分析脚本
分析腾讯财经股东信息的准确性和可用性
"""

import logging
import pandas as pd
from baostock_enhanced_collector import BaoStockEnhancedCollector

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def analyze_tencent_data_quality():
    """分析腾讯财经数据质量"""
    
    # 测试股票列表（包含不同类型的企业）
    test_stocks = [
        {'code': '000001', 'name': '平安银行', 'type': '民营银行'},
        {'code': '000002', 'name': '万科A', 'type': '地产（深圳地铁控股）'},
        {'code': '600036', 'name': '招商银行', 'type': '央企银行'},
        {'code': '600000', 'name': '浦发银行', 'type': '地方国资银行'},
        {'code': '601398', 'name': '工商银行', 'type': '四大行'},
        {'code': '601939', 'name': '建设银行', 'type': '四大行'},
        {'code': '601988', 'name': '中国银行', 'type': '四大行'},
        {'code': '601857', 'name': '中国石油', 'type': '央企'},
        {'code': '600028', 'name': '中国石化', 'type': '央企'},
        {'code': '000858', 'name': '五粮液', 'type': '地方国企'},
    ]
    
    logger.info("🔍 开始分析腾讯财经数据质量...")
    logger.info("=" * 80)
    
    collector = BaoStockEnhancedCollector()
    results = []
    
    for stock in test_stocks:
        code = stock['code']
        name = stock['name']
        stock_type = stock['type']
        
        logger.info(f"📊 分析股票: {code} ({name}) - {stock_type}")
        
        try:
            # 直接调用腾讯财经接口
            tencent_info = collector._get_tencent_shareholder_info(code)
            
            if tencent_info:
                first_shareholder = tencent_info.get('first_shareholder_name', '')
                first_ratio = tencent_info.get('first_shareholder_ratio', 0)
                
                # 分析数据质量
                data_quality = {
                    'has_shareholder_name': bool(first_shareholder),
                    'has_ratio': first_ratio > 0,
                    'name_is_generic': '主要股东' in first_shareholder or '相关' in first_shareholder,
                    'name_contains_company': name.replace('A', '').replace('银行', '') in first_shareholder,
                    'ratio_is_default': first_ratio in [0.25, 0.35]  # 检查是否为默认值
                }
                
                # 评估数据有用性
                usefulness_score = 0
                if data_quality['has_shareholder_name'] and not data_quality['name_is_generic']:
                    usefulness_score += 3
                elif data_quality['has_shareholder_name']:
                    usefulness_score += 1
                
                if data_quality['has_ratio'] and not data_quality['ratio_is_default']:
                    usefulness_score += 2
                elif data_quality['has_ratio']:
                    usefulness_score += 1
                
                usefulness = "高" if usefulness_score >= 4 else "中" if usefulness_score >= 2 else "低"
                
                result = {
                    '股票代码': code,
                    '公司名称': name,
                    '企业类型': stock_type,
                    '第一大股东': first_shareholder,
                    '持股比例': f"{first_ratio:.2%}" if first_ratio else "0%",
                    '有股东名称': data_quality['has_shareholder_name'],
                    '有持股比例': data_quality['has_ratio'],
                    '名称通用化': data_quality['name_is_generic'],
                    '包含公司名': data_quality['name_contains_company'],
                    '比例为默认值': data_quality['ratio_is_default'],
                    '数据有用性': usefulness,
                    '有用性评分': usefulness_score
                }
                
                logger.info(f"   📈 第一大股东: {first_shareholder}")
                logger.info(f"   📊 持股比例: {first_ratio:.2%}" if first_ratio else "   📊 持股比例: 0%")
                logger.info(f"   🎯 数据有用性: {usefulness} (评分: {usefulness_score}/5)")
                
                if data_quality['name_is_generic']:
                    logger.warning(f"   ⚠️ 股东名称过于通用化")
                if data_quality['ratio_is_default']:
                    logger.warning(f"   ⚠️ 持股比例可能为默认值")
                
            else:
                result = {
                    '股票代码': code,
                    '公司名称': name,
                    '企业类型': stock_type,
                    '第一大股东': '获取失败',
                    '持股比例': '0%',
                    '有股东名称': False,
                    '有持股比例': False,
                    '名称通用化': False,
                    '包含公司名': False,
                    '比例为默认值': False,
                    '数据有用性': '无',
                    '有用性评分': 0
                }
                
                logger.error(f"   ❌ 腾讯财经数据获取失败")
            
            results.append(result)
            
        except Exception as e:
            logger.error(f"   ❌ 分析失败: {str(e)}")
            result = {
                '股票代码': code,
                '公司名称': name,
                '企业类型': stock_type,
                '第一大股东': f'错误: {str(e)}',
                '持股比例': '0%',
                '有股东名称': False,
                '有持股比例': False,
                '名称通用化': False,
                '包含公司名': False,
                '比例为默认值': False,
                '数据有用性': '错误',
                '有用性评分': 0
            }
            results.append(result)
        
        logger.info("-" * 60)
    
    # 统计分析
    total_stocks = len(results)
    successful_fetches = sum(1 for r in results if r['有股东名称'])
    high_quality = sum(1 for r in results if r['数据有用性'] == '高')
    medium_quality = sum(1 for r in results if r['数据有用性'] == '中')
    low_quality = sum(1 for r in results if r['数据有用性'] == '低')
    generic_names = sum(1 for r in results if r['名称通用化'])
    default_ratios = sum(1 for r in results if r['比例为默认值'])
    
    logger.info("=" * 80)
    logger.info("📊 腾讯财经数据质量分析结果:")
    logger.info(f"   总测试股票数: {total_stocks}")
    logger.info(f"   成功获取数据: {successful_fetches} ({successful_fetches/total_stocks*100:.1f}%)")
    logger.info(f"   高质量数据: {high_quality} ({high_quality/total_stocks*100:.1f}%)")
    logger.info(f"   中等质量数据: {medium_quality} ({medium_quality/total_stocks*100:.1f}%)")
    logger.info(f"   低质量数据: {low_quality} ({low_quality/total_stocks*100:.1f}%)")
    logger.info(f"   通用化名称: {generic_names} ({generic_names/total_stocks*100:.1f}%)")
    logger.info(f"   默认比例值: {default_ratios} ({default_ratios/total_stocks*100:.1f}%)")
    
    # 问题分析
    logger.info("\n🔍 主要问题分析:")
    if generic_names > total_stocks * 0.5:
        logger.warning("   ⚠️ 超过50%的股东名称过于通用化，影响分类准确性")
    if default_ratios > total_stocks * 0.5:
        logger.warning("   ⚠️ 超过50%的持股比例为默认值，数据真实性存疑")
    if high_quality < total_stocks * 0.3:
        logger.warning("   ⚠️ 高质量数据占比不足30%，建议寻找替代数据源")
    
    # 改进建议
    logger.info("\n💡 改进建议:")
    logger.info("   1. 寻找更准确的股东信息数据源")
    logger.info("   2. 建立股东名称标准化映射表")
    logger.info("   3. 结合多个数据源进行交叉验证")
    logger.info("   4. 建立基于公司名称的辅助分类规则")
    
    # 保存详细结果
    df = pd.DataFrame(results)
    df.to_csv('tencent_data_quality_analysis.csv', index=False, encoding='utf-8-sig')
    logger.info(f"\n💾 详细分析结果已保存到: tencent_data_quality_analysis.csv")
    
    return {
        'total_stocks': total_stocks,
        'successful_fetches': successful_fetches,
        'high_quality': high_quality,
        'medium_quality': medium_quality,
        'low_quality': low_quality,
        'results': results
    }

if __name__ == "__main__":
    logger.info("🚀 启动腾讯财经数据质量分析")
    analysis_results = analyze_tencent_data_quality()
    logger.info("🎉 分析完成！")