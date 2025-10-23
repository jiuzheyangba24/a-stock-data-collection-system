#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据来源分析脚本
分析当前收集的数据中哪些指标使用的是非真实数据（估算/默认值）
"""

import pandas as pd
import json
from datetime import datetime

def analyze_data_sources():
    """分析数据来源"""
    print("🔍 开始分析数据来源...")
    
    # 加载数据
    try:
        df = pd.read_csv('baostock_integrated_institutional_data.csv')
        print(f"✅ 数据加载成功: {len(df)} 条记录")
    except FileNotFoundError:
        print("❌ 未找到数据文件")
        return
    
    # 定义指标分类
    indicator_sources = {
        # BaoStock真实数据
        'baostock_real': {
            'Age企业年龄': {
                'source': 'BaoStock ipoDate字段',
                'type': '真实数据',
                'description': '基于实际上市时间计算',
                'reliability': '高'
            }
        },
        
        # BaoStock计算数据
        'baostock_calculated': {
            'Growth成长性': {
                'source': 'BaoStock PE数据计算',
                'type': '基于真实数据计算',
                'description': '基于PE估值进行成长性分层',
                'reliability': '中高'
            },
            'LnTA资产规模': {
                'source': 'BaoStock PB+ROA改进估算',
                'type': '改进估算',
                'description': '结合市场数据优化的估算方法',
                'reliability': '中'
            }
        },
        
        # 估算/默认值数据
        'estimated_default': {
            'Roa盈利能力': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '由于财务数据获取失败，使用固定默认值0.06',
                'reliability': '低',
                'issue': '所有股票都是相同值，缺乏个股差异'
            },
            'LnTI收入规模': {
                'source': '市值估算',
                'type': '非真实数据',
                'description': '基于假设市值的50%作为收入估算',
                'reliability': '低',
                'issue': '所有股票使用相同估算逻辑'
            },
            'Lev资产负债率': {
                'source': '行业平均值',
                'type': '非真实数据',
                'description': '固定使用0.45作为行业平均负债率',
                'reliability': '低',
                'issue': '所有股票都是相同值'
            },
            'Soe企业产权属性': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '默认设为0（非国有），缺乏判断逻辑',
                'reliability': '极低',
                'issue': '所有股票都是0，无法区分国有/非国有'
            },
            'CashFlow自由现金流': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '设为0，暂无可靠数据源',
                'reliability': '极低',
                'issue': '所有股票都是0'
            },
            'First第一大股东比例': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '固定使用0.25作为默认值',
                'reliability': '低',
                'issue': '所有股票都是相同值'
            },
            'Indratio独立董事占比': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '网页抓取失败后使用0.33默认值',
                'reliability': '低',
                'issue': '所有股票都是相同值'
            },
            'DigiInno数字技术创新': {
                'source': '默认值',
                'type': '非真实数据',
                'description': '设为0，需要专门的创新数据',
                'reliability': '极低',
                'issue': '所有股票都是0'
            }
        }
    }
    
    # 分析实际数据
    print("\n📊 数据来源分析结果:")
    print("=" * 80)
    
    analysis_results = {}
    
    # 1. 真实数据指标
    print("\n🟢 真实数据指标 (BaoStock直接获取):")
    for indicator, info in indicator_sources['baostock_real'].items():
        if indicator in df.columns:
            values = df[indicator].tolist()
            unique_count = df[indicator].nunique()
            print(f"  ✅ {indicator}")
            print(f"     数据来源: {info['source']}")
            print(f"     数据类型: {info['type']}")
            print(f"     可靠性: {info['reliability']}")
            print(f"     实际值: {values}")
            print(f"     唯一值数量: {unique_count}")
            print()
            
            analysis_results[indicator] = {
                'category': 'real_data',
                'values': values,
                'unique_count': unique_count,
                **info
            }
    
    # 2. 计算数据指标
    print("🟡 基于真实数据计算的指标:")
    for indicator, info in indicator_sources['baostock_calculated'].items():
        if indicator in df.columns:
            values = df[indicator].tolist()
            unique_count = df[indicator].nunique()
            print(f"  ⚡ {indicator}")
            print(f"     数据来源: {info['source']}")
            print(f"     数据类型: {info['type']}")
            print(f"     可靠性: {info['reliability']}")
            print(f"     实际值: {[round(v, 4) for v in values]}")
            print(f"     唯一值数量: {unique_count}")
            print()
            
            analysis_results[indicator] = {
                'category': 'calculated_data',
                'values': values,
                'unique_count': unique_count,
                **info
            }
    
    # 3. 非真实数据指标
    print("🔴 非真实数据指标 (估算/默认值):")
    for indicator, info in indicator_sources['estimated_default'].items():
        if indicator in df.columns:
            values = df[indicator].tolist()
            unique_count = df[indicator].nunique()
            print(f"  ❌ {indicator}")
            print(f"     数据来源: {info['source']}")
            print(f"     数据类型: {info['type']}")
            print(f"     可靠性: {info['reliability']}")
            print(f"     问题: {info['issue']}")
            print(f"     实际值: {[round(v, 4) if isinstance(v, float) else v for v in values]}")
            print(f"     唯一值数量: {unique_count}")
            print()
            
            analysis_results[indicator] = {
                'category': 'non_real_data',
                'values': values,
                'unique_count': unique_count,
                **info
            }
    
    # 生成统计摘要
    generate_summary_report(analysis_results)
    
    return analysis_results

def generate_summary_report(analysis_results):
    """生成统计摘要报告"""
    print("\n📋 数据质量统计摘要:")
    print("=" * 60)
    
    # 分类统计
    real_data_count = len([k for k, v in analysis_results.items() if v['category'] == 'real_data'])
    calculated_data_count = len([k for k, v in analysis_results.items() if v['category'] == 'calculated_data'])
    non_real_data_count = len([k for k, v in analysis_results.items() if v['category'] == 'non_real_data'])
    total_indicators = len(analysis_results)
    
    print(f"📊 指标总数: {total_indicators}")
    print(f"🟢 真实数据指标: {real_data_count} ({real_data_count/total_indicators*100:.1f}%)")
    print(f"🟡 计算数据指标: {calculated_data_count} ({calculated_data_count/total_indicators*100:.1f}%)")
    print(f"🔴 非真实数据指标: {non_real_data_count} ({non_real_data_count/total_indicators*100:.1f}%)")
    
    # 问题指标详细列表
    print(f"\n⚠️ 需要改进的非真实数据指标 ({non_real_data_count}个):")
    problem_indicators = []
    for indicator, info in analysis_results.items():
        if info['category'] == 'non_real_data':
            problem_indicators.append({
                'indicator': indicator,
                'issue': info['issue'],
                'reliability': info['reliability']
            })
            print(f"   • {indicator}: {info['issue']}")
    
    # 保存详细报告
    report = {
        'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'summary': {
            'total_indicators': total_indicators,
            'real_data_count': real_data_count,
            'calculated_data_count': calculated_data_count,
            'non_real_data_count': non_real_data_count,
            'real_data_percentage': round(real_data_count/total_indicators*100, 1),
            'non_real_data_percentage': round(non_real_data_count/total_indicators*100, 1)
        },
        'detailed_analysis': analysis_results,
        'problem_indicators': problem_indicators
    }
    
    with open('data_source_analysis_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 详细分析报告已保存到: data_source_analysis_report.json")

def main():
    """主函数"""
    print("🚀 启动数据来源分析")
    analyze_data_sources()
    print("\n🎉 数据来源分析完成！")

if __name__ == "__main__":
    main()