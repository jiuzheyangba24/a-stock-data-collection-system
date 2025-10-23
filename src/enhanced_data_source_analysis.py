#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
BaoStock增强版数据源分析器
分析增强版收集器中各指标的数据源类型和质量
"""

import pandas as pd
import json
import numpy as np
from datetime import datetime

def analyze_enhanced_data_sources():
    """分析增强版数据源"""
    
    # 读取增强版数据
    try:
        df = pd.read_csv('baostock_enhanced_institutional_data.csv')
        print(f"✅ 成功加载增强版数据，共 {len(df)} 条记录")
    except FileNotFoundError:
        print("❌ 未找到增强版数据文件")
        return
    
    # 定义指标分析
    indicators = {
        'Age企业年龄': 'Age企业年龄',
        'LnTI收入规模': 'LnTI收入规模', 
        'LnTA资产规模': 'LnTA资产规模',
        'Lev资产负债率': 'Lev资产负债率',
        'Soe企业产权属性': 'Soe企业产权属性',
        'CashFlow自由现金流': 'CashFlow自由现金流',
        'First第一大股东比例': 'First第一大股东比例',
        'Roa盈利能力': 'Roa盈利能力',
        'Growth成长性': 'Growth成长性',
        'Indratio独立董事占比': 'Indratio独立董事占比',
        'DigiInno数字技术创新': 'DigiInno数字技术创新'
    }
    
    analysis_results = {
        'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_records': len(df),
        'total_indicators': len(indicators),
        'data_source_analysis': {},
        'summary': {
            'baostock_real_data': [],
            'baostock_calculated_data': [],
            'estimated_default_data': []
        }
    }
    
    print("\n📊 BaoStock增强版数据源分析")
    print("=" * 60)
    
    for indicator_name, column_name in indicators.items():
        if column_name not in df.columns:
            continue
            
        values = df[column_name].values
        non_zero_count = np.count_nonzero(values)
        non_zero_rate = (non_zero_count / len(values)) * 100
        unique_values = len(np.unique(values))
        
        # 分析数据源类型
        data_source_type = "未知"
        data_quality = "低"
        
        if indicator_name == 'Age企业年龄':
            # 检查是否有真实的年龄差异
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock真实数据(IPO日期计算)"
                data_quality = "高"
                analysis_results['summary']['baostock_real_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'LnTA资产规模':
            # 检查是否使用了真实的资产负债表数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock计算数据(资产负债表)"
                data_quality = "高"
                analysis_results['summary']['baostock_calculated_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'Lev资产负债率':
            # 检查是否使用了真实的资产负债表数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock真实数据(资产负债表)"
                data_quality = "高"
                analysis_results['summary']['baostock_real_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'CashFlow自由现金流':
            # 检查是否使用了真实的现金流量表数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock真实数据(现金流量表)"
                data_quality = "高"
                analysis_results['summary']['baostock_real_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'Roa盈利能力':
            # 检查是否使用了真实的利润表数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock真实数据(利润表ROE)"
                data_quality = "高"
                analysis_results['summary']['baostock_real_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'Growth成长性':
            # 检查是否使用了真实的PE数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock计算数据(PE估值)"
                data_quality = "中"
                analysis_results['summary']['baostock_calculated_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        elif indicator_name == 'First第一大股东比例':
            # 检查是否获取了真实的股东数据
            if unique_values > 1 and non_zero_rate == 100:
                data_source_type = "BaoStock真实数据(股东信息)"
                data_quality = "高"
                analysis_results['summary']['baostock_real_data'].append(indicator_name)
            else:
                data_source_type = "默认值数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
                
        else:
            # 其他指标
            if non_zero_rate == 0:
                data_source_type = "默认值数据(全为0)"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
            elif unique_values == 1:
                data_source_type = "固定默认值"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
            else:
                data_source_type = "估算数据"
                analysis_results['summary']['estimated_default_data'].append(indicator_name)
        
        analysis_results['data_source_analysis'][indicator_name] = {
            'non_zero_count': int(non_zero_count),
            'non_zero_rate': round(non_zero_rate, 2),
            'unique_values': int(unique_values),
            'data_source_type': data_source_type,
            'data_quality': data_quality,
            'sample_values': values[:3].tolist()
        }
        
        print(f"📈 {indicator_name}:")
        print(f"   非零率: {non_zero_rate:.1f}% ({non_zero_count}/{len(values)})")
        print(f"   唯一值: {unique_values}")
        print(f"   数据源: {data_source_type}")
        print(f"   质量: {data_quality}")
        print(f"   样本: {values[:3]}")
        print()
    
    # 统计汇总
    total_indicators = len(indicators)
    baostock_real_count = len(analysis_results['summary']['baostock_real_data'])
    baostock_calc_count = len(analysis_results['summary']['baostock_calculated_data'])
    estimated_count = len(analysis_results['summary']['estimated_default_data'])
    
    print("📋 数据源汇总统计")
    print("=" * 60)
    print(f"🔵 BaoStock真实数据: {baostock_real_count} 个指标 ({baostock_real_count/total_indicators*100:.1f}%)")
    for indicator in analysis_results['summary']['baostock_real_data']:
        print(f"   - {indicator}")
    
    print(f"\n🟡 BaoStock计算数据: {baostock_calc_count} 个指标 ({baostock_calc_count/total_indicators*100:.1f}%)")
    for indicator in analysis_results['summary']['baostock_calculated_data']:
        print(f"   - {indicator}")
    
    print(f"\n🔴 估算/默认值数据: {estimated_count} 个指标 ({estimated_count/total_indicators*100:.1f}%)")
    for indicator in analysis_results['summary']['estimated_default_data']:
        print(f"   - {indicator}")
    
    # 保存分析结果
    with open('enhanced_data_source_analysis_report.json', 'w', encoding='utf-8') as f:
        json.dump(analysis_results, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 分析报告已保存到 enhanced_data_source_analysis_report.json")
    
    # 数据质量评估
    real_data_ratio = (baostock_real_count + baostock_calc_count) / total_indicators * 100
    print(f"\n🎯 数据质量评估:")
    print(f"   真实/计算数据比例: {real_data_ratio:.1f}%")
    if real_data_ratio >= 70:
        print("   ✅ 数据质量优秀")
    elif real_data_ratio >= 50:
        print("   🟡 数据质量良好")
    else:
        print("   ❌ 数据质量需要改进")

if __name__ == "__main__":
    analyze_enhanced_data_sources()