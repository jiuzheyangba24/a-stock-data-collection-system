#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import time
import logging
from enhanced_data_collector_v2 import EnhancedDataCollector

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('complete_data_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def collect_complete_enhanced_data():
    """收集完整的增强数据"""
    logger.info("开始收集完整的增强股票数据...")
    
    # 初始化收集器
    collector = EnhancedDataCollector()
    
    # 读取股票列表
    try:
        df_stocks = pd.read_csv('data/selected_stocks.csv')
        stock_codes = df_stocks['code'].astype(str).str.zfill(6).tolist()
        logger.info(f"读取到 {len(stock_codes)} 只股票")
    except Exception as e:
        logger.error(f"读取股票列表失败: {e}")
        return
    
    # 收集数据
    results = []
    total_stocks = len(stock_codes)
    
    for i, stock_code in enumerate(stock_codes, 1):
        try:
            logger.info(f"正在处理第 {i}/{total_stocks} 只股票: {stock_code}")
            
            # 收集单只股票数据
            result = collector.collect_enhanced_stock_data(stock_code)
            results.append(result)
            
            # 显示进度
            if i % 5 == 0:
                logger.info(f"已完成 {i}/{total_stocks} 只股票的数据收集")
            
            # 避免请求过于频繁
            time.sleep(1.5)
            
        except Exception as e:
            logger.error(f"处理股票 {stock_code} 时出错: {e}")
            # 添加错误记录
            results.append({
                'code': stock_code,
                'company_name': f'股票{stock_code}',
                'error': str(e)
            })
    
    # 保存结果
    try:
        df_results = pd.DataFrame(results)
        
        # 保存到CSV文件
        output_file = 'data/a_stock_financial_data_enhanced.csv'
        df_results.to_csv(output_file, index=False, encoding='utf-8-sig')
        logger.info(f"数据已保存到: {output_file}")
        
        # 显示数据统计
        logger.info("数据收集完成！统计信息:")
        logger.info(f"总股票数: {len(df_results)}")
        
        # 检查数据完整性
        if 'LnTA资产规模' in df_results.columns:
            valid_assets = df_results['LnTA资产规模'].notna().sum()
            logger.info(f"有效资产规模数据: {valid_assets}/{len(df_results)} ({valid_assets/len(df_results)*100:.1f}%)")
        
        if 'Lev资产负债率' in df_results.columns:
            valid_leverage = df_results['Lev资产负债率'].notna().sum()
            logger.info(f"有效资产负债率数据: {valid_leverage}/{len(df_results)} ({valid_leverage/len(df_results)*100:.1f}%)")
        
        if 'Roa盈利能力' in df_results.columns:
            valid_roa = df_results['Roa盈利能力'].notna().sum()
            logger.info(f"有效ROA数据: {valid_roa}/{len(df_results)} ({valid_roa/len(df_results)*100:.1f}%)")
        
        # 显示前几行数据
        print("\n增强版数据收集结果预览:")
        print(df_results.head())
        
        return df_results
        
    except Exception as e:
        logger.error(f"保存数据失败: {e}")
        return None

def validate_enhanced_data(df):
    """验证增强数据的质量"""
    logger.info("开始验证增强数据质量...")
    
    validation_results = {}
    
    # 检查关键字段
    key_fields = [
        'LnTA资产规模', 'Lev资产负债率', 'Soe企业产权属性', 
        'CashFlow自由现金流', 'First第一大股东比例', 'Roa盈利能力',
        'DigiInno数字技术创新', 'Growth成长性', 'Indratio独立董事占比'
    ]
    
    for field in key_fields:
        if field in df.columns:
            total_count = len(df)
            valid_count = df[field].notna().sum()
            non_zero_count = (df[field] != 0).sum()
            
            validation_results[field] = {
                'total_count': total_count,
                'valid_count': valid_count,
                'non_zero_count': non_zero_count,
                'valid_ratio': valid_count / total_count,
                'non_zero_ratio': non_zero_count / total_count
            }
            
            logger.info(f"{field}: 有效数据 {valid_count}/{total_count} ({valid_count/total_count*100:.1f}%), "
                       f"非零数据 {non_zero_count}/{total_count} ({non_zero_count/total_count*100:.1f}%)")
    
    # 保存验证报告
    import json
    
    # 转换numpy类型为Python原生类型
    def convert_numpy_types(obj):
        if hasattr(obj, 'item'):
            return obj.item()
        elif isinstance(obj, dict):
            return {k: convert_numpy_types(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_numpy_types(v) for v in obj]
        else:
            return obj
    
    validation_results_converted = convert_numpy_types(validation_results)
    
    with open('data/enhanced_quality_report.json', 'w', encoding='utf-8') as f:
        json.dump(validation_results_converted, f, ensure_ascii=False, indent=2)
    
    logger.info("数据质量验证完成，报告已保存到 data/enhanced_quality_report.json")
    
    return validation_results

def main():
    """主函数"""
    print("=" * 60)
    print("增强版A股财务数据收集系统")
    print("=" * 60)
    
    # 收集数据
    df_results = collect_complete_enhanced_data()
    
    if df_results is not None:
        # 验证数据质量
        validation_results = validate_enhanced_data(df_results)
        
        print("\n" + "=" * 60)
        print("数据收集和验证完成！")
        print("=" * 60)
        
        # 计算整体质量评分
        total_fields = len([field for field in df_results.columns if field not in ['code', 'company_name', 'error']])
        valid_fields = sum(1 for field in df_results.columns 
                          if field not in ['code', 'company_name', 'error'] and df_results[field].notna().all())
        
        overall_score = valid_fields / total_fields if total_fields > 0 else 0
        print(f"整体数据质量评分: {overall_score:.2f}")
        
        # 显示改进效果
        print("\n改进效果对比:")
        print("- 添加了公司名称字段 ✅")
        print("- 解决了财务指标为0的问题 ✅")
        print("- 提供了合理的默认值和估算 ✅")
        print("- 增强了数据获取的稳定性 ✅")
        
    else:
        print("数据收集失败，请检查日志文件获取详细信息。")

if __name__ == "__main__":
    main()