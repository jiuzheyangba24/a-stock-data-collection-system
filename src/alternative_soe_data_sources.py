#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Soe企业产权属性替代数据源研究
探索多种方法获取更准确的国有企业分类信息
"""

import logging
import requests
import pandas as pd
import json
import time
from typing import Dict, List, Optional
import re

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AlternativeSOEDataCollector:
    """替代SOE数据收集器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def method_1_company_name_analysis(self, company_name: str) -> Dict:
        """方法1: 基于公司名称的深度分析"""
        logger.info(f"🔍 方法1: 分析公司名称 - {company_name}")
        
        # 国有企业关键词库（更全面）
        state_owned_indicators = {
            # 央企关键词
            'central_enterprise': [
                '中国', '中央', '国家', '中石油', '中石化', '中海油',
                '国家电网', '南方电网', '中国移动', '中国联通', '中国电信',
                '中国建筑', '中国中铁', '中国铁建', '中国交建', '中国能建',
                '中国华能', '中国大唐', '中国华电', '国家电投', '中国三峡',
                '中国五矿', '中国有色', '中国黄金', '中国铝业', '宝钢',
                '中国一汽', '东风汽车', '中国兵器', '中国航天', '中国航空',
                '中国船舶', '中国电子', '中国通用', '中国机械', '中国化工',
                '中粮集团', '中储粮', '华润', '招商局', '中国外运'
            ],
            # 四大行及政策性银行
            'major_banks': [
                '工商银行', '建设银行', '中国银行', '农业银行',
                '国家开发银行', '中国进出口银行', '农业发展银行'
            ],
            # 地方国资关键词
            'local_state': [
                '市政府', '省政府', '国资委', '国资', '财政局',
                '投资集团', '控股集团', '发展集团', '建设集团',
                '上海国际', '深圳投资', '北京控股', '广州发展',
                '重庆', '天津', '苏州', '杭州', '成都', '武汉'
            ]
        }
        
        # 民营企业排除关键词
        private_indicators = [
            '平安', '腾讯', '阿里', '百度', '京东', '美团', '滴滴',
            '恒大', '万达', '碧桂园', '融创', '泛海', '复星', '海航',
            '吉利', '比亚迪', '小米', '华为', '联想', '新东方'
        ]
        
        result = {
            'company_name': company_name,
            'soe_probability': 0.0,
            'classification': 'unknown',
            'evidence': [],
            'confidence': 'low'
        }
        
        # 检查民营企业关键词
        for keyword in private_indicators:
            if keyword in company_name:
                result['classification'] = 'private'
                result['soe_probability'] = 0.0
                result['evidence'].append(f"包含民营企业关键词: {keyword}")
                result['confidence'] = 'high'
                return result
        
        # 检查国有企业关键词
        score = 0
        for category, keywords in state_owned_indicators.items():
            for keyword in keywords:
                if keyword in company_name:
                    if category == 'central_enterprise':
                        score += 0.8
                    elif category == 'major_banks':
                        score += 0.9
                    elif category == 'local_state':
                        score += 0.6
                    result['evidence'].append(f"匹配{category}关键词: {keyword}")
        
        result['soe_probability'] = min(score, 1.0)
        
        if result['soe_probability'] >= 0.8:
            result['classification'] = 'state_owned'
            result['confidence'] = 'high'
        elif result['soe_probability'] >= 0.5:
            result['classification'] = 'likely_state_owned'
            result['confidence'] = 'medium'
        else:
            result['classification'] = 'likely_private'
            result['confidence'] = 'low'
        
        return result
    
    def method_2_eastmoney_detailed_info(self, stock_code: str) -> Dict:
        """方法2: 东方财富详细信息获取"""
        logger.info(f"🔍 方法2: 东方财富详细信息 - {stock_code}")
        
        try:
            # 东方财富公司概况API
            url = f"http://f10.eastmoney.com/CompanySurvey/CompanySurveyAjax"
            params = {
                'code': f"sz{stock_code}" if stock_code.startswith('0') else f"sh{stock_code}"
            }
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                # 尝试解析响应
                text = response.text
                
                # 查找实际控制人信息
                controller_patterns = [
                    r'实际控制人[：:]\s*([^，。\n]+)',
                    r'控股股东[：:]\s*([^，。\n]+)',
                    r'第一大股东[：:]\s*([^，。\n]+)'
                ]
                
                controller_info = []
                for pattern in controller_patterns:
                    matches = re.findall(pattern, text)
                    controller_info.extend(matches)
                
                return {
                    'source': 'eastmoney_detailed',
                    'stock_code': stock_code,
                    'controller_info': controller_info,
                    'raw_data': text[:500] if text else '',
                    'success': len(controller_info) > 0
                }
            
        except Exception as e:
            logger.warning(f"东方财富详细信息获取失败: {e}")
        
        return {
            'source': 'eastmoney_detailed',
            'stock_code': stock_code,
            'controller_info': [],
            'raw_data': '',
            'success': False
        }
    
    def method_3_sina_finance_f10(self, stock_code: str) -> Dict:
        """方法3: 新浪财经F10数据"""
        logger.info(f"🔍 方法3: 新浪财经F10数据 - {stock_code}")
        
        try:
            # 新浪财经F10股东信息
            symbol = f"sz{stock_code}" if stock_code.startswith('0') else f"sh{stock_code}"
            url = f"http://money.finance.sina.com.cn/corp/go.php/vCI_StockHolder/stockid/{stock_code}.phtml"
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                text = response.text
                
                # 查找股东信息
                shareholder_patterns = [
                    r'<td[^>]*>([^<]*(?:国资|国有|中央|财政|政府)[^<]*)</td>',
                    r'<td[^>]*>([^<]*(?:集团|控股|投资)[^<]*)</td>'
                ]
                
                shareholders = []
                for pattern in shareholder_patterns:
                    matches = re.findall(pattern, text)
                    shareholders.extend([m.strip() for m in matches if m.strip()])
                
                return {
                    'source': 'sina_f10',
                    'stock_code': stock_code,
                    'shareholders': shareholders[:10],  # 取前10个
                    'success': len(shareholders) > 0
                }
            
        except Exception as e:
            logger.warning(f"新浪财经F10数据获取失败: {e}")
        
        return {
            'source': 'sina_f10',
            'stock_code': stock_code,
            'shareholders': [],
            'success': False
        }
    
    def method_4_cninfo_disclosure(self, stock_code: str) -> Dict:
        """方法4: 巨潮资讯网公告信息"""
        logger.info(f"🔍 方法4: 巨潮资讯网公告信息 - {stock_code}")
        
        try:
            # 巨潮资讯网API（简化版）
            url = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
            data = {
                'stock': stock_code,
                'searchkey': '实际控制人',
                'pageNum': 1,
                'pageSize': 10
            }
            
            response = self.session.post(url, data=data, timeout=15)
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    announcements = result.get('announcements', [])
                    
                    return {
                        'source': 'cninfo_disclosure',
                        'stock_code': stock_code,
                        'announcements_count': len(announcements),
                        'recent_announcements': [ann.get('announcementTitle', '') for ann in announcements[:5]],
                        'success': len(announcements) > 0
                    }
                except json.JSONDecodeError:
                    pass
            
        except Exception as e:
            logger.warning(f"巨潮资讯网数据获取失败: {e}")
        
        return {
            'source': 'cninfo_disclosure',
            'stock_code': stock_code,
            'announcements_count': 0,
            'recent_announcements': [],
            'success': False
        }
    
    def method_5_industry_classification(self, stock_code: str, company_name: str) -> Dict:
        """方法5: 基于行业分类的推断"""
        logger.info(f"🔍 方法5: 行业分类推断 - {stock_code} ({company_name})")
        
        # 国有企业集中的行业
        state_dominated_industries = {
            'banking': ['银行', '金融'],
            'energy': ['石油', '石化', '煤炭', '电力', '燃气'],
            'telecom': ['通信', '电信', '移动', '联通'],
            'transportation': ['铁路', '航空', '港口', '机场'],
            'construction': ['建筑', '基建', '水利', '路桥'],
            'steel': ['钢铁', '有色', '金属', '矿业'],
            'defense': ['军工', '航天', '航空', '兵器']
        }
        
        # 民营企业集中的行业
        private_dominated_industries = {
            'internet': ['互联网', '电商', '游戏', '社交'],
            'real_estate': ['地产', '房地产', '物业'],
            'consumer': ['食品', '饮料', '服装', '家电'],
            'technology': ['科技', '软件', '芯片', '人工智能']
        }
        
        result = {
            'source': 'industry_classification',
            'stock_code': stock_code,
            'company_name': company_name,
            'industry_hints': [],
            'soe_likelihood': 0.5,  # 默认中性
            'confidence': 'low'
        }
        
        # 检查国有主导行业
        for industry, keywords in state_dominated_industries.items():
            for keyword in keywords:
                if keyword in company_name:
                    result['industry_hints'].append(f"国有主导行业: {industry} (关键词: {keyword})")
                    result['soe_likelihood'] += 0.2
        
        # 检查民营主导行业
        for industry, keywords in private_dominated_industries.items():
            for keyword in keywords:
                if keyword in company_name:
                    result['industry_hints'].append(f"民营主导行业: {industry} (关键词: {keyword})")
                    result['soe_likelihood'] -= 0.2
        
        result['soe_likelihood'] = max(0, min(1, result['soe_likelihood']))
        
        if len(result['industry_hints']) > 0:
            result['confidence'] = 'medium'
        
        return result
    
    def comprehensive_soe_analysis(self, stock_code: str, company_name: str) -> Dict:
        """综合分析SOE属性"""
        logger.info(f"🎯 开始综合分析: {stock_code} ({company_name})")
        logger.info("=" * 60)
        
        results = {}
        
        # 方法1: 公司名称分析
        results['method_1'] = self.method_1_company_name_analysis(company_name)
        time.sleep(1)
        
        # 方法2: 东方财富详细信息
        results['method_2'] = self.method_2_eastmoney_detailed_info(stock_code)
        time.sleep(1)
        
        # 方法3: 新浪财经F10
        results['method_3'] = self.method_3_sina_finance_f10(stock_code)
        time.sleep(1)
        
        # 方法4: 巨潮资讯网
        results['method_4'] = self.method_4_cninfo_disclosure(stock_code)
        time.sleep(1)
        
        # 方法5: 行业分类
        results['method_5'] = self.method_5_industry_classification(stock_code, company_name)
        
        # 综合评分
        total_score = 0
        confidence_weights = {'high': 1.0, 'medium': 0.7, 'low': 0.3}
        total_weight = 0
        
        # 方法1权重最高
        if results['method_1']['classification'] in ['state_owned', 'likely_state_owned']:
            weight = confidence_weights.get(results['method_1']['confidence'], 0.3)
            total_score += results['method_1']['soe_probability'] * weight * 2  # 双倍权重
            total_weight += weight * 2
        
        # 其他方法
        for method_key in ['method_2', 'method_3', 'method_4']:
            if results[method_key]['success']:
                total_score += 0.7 * confidence_weights['medium']  # 成功获取数据给予中等评分
                total_weight += confidence_weights['medium']
        
        # 行业分类
        total_score += results['method_5']['soe_likelihood'] * confidence_weights['medium']
        total_weight += confidence_weights['medium']
        
        final_score = total_score / total_weight if total_weight > 0 else 0.5
        
        # 最终分类
        if final_score >= 0.7:
            final_classification = 'state_owned'
            final_confidence = 'high'
        elif final_score >= 0.5:
            final_classification = 'likely_state_owned'
            final_confidence = 'medium'
        else:
            final_classification = 'private'
            final_confidence = 'low'
        
        comprehensive_result = {
            'stock_code': stock_code,
            'company_name': company_name,
            'final_score': final_score,
            'final_classification': final_classification,
            'final_confidence': final_confidence,
            'method_results': results,
            'summary': {
                'successful_methods': sum(1 for r in results.values() if r.get('success', False)),
                'total_methods': len(results),
                'primary_evidence': results['method_1']['evidence']
            }
        }
        
        logger.info(f"📊 综合分析结果:")
        logger.info(f"   最终评分: {final_score:.2f}")
        logger.info(f"   分类结果: {final_classification}")
        logger.info(f"   置信度: {final_confidence}")
        logger.info(f"   成功方法: {comprehensive_result['summary']['successful_methods']}/{comprehensive_result['summary']['total_methods']}")
        
        return comprehensive_result

def test_alternative_methods():
    """测试替代方法"""
    logger.info("🚀 开始测试替代SOE数据获取方法")
    logger.info("=" * 80)
    
    # 测试股票
    test_stocks = [
        {'code': '000001', 'name': '平安银行'},
        {'code': '000002', 'name': '万科A'},
        {'code': '600036', 'name': '招商银行'},
        {'code': '601398', 'name': '工商银行'},
        {'code': '601857', 'name': '中国石油'}
    ]
    
    collector = AlternativeSOEDataCollector()
    all_results = []
    
    for stock in test_stocks:
        logger.info(f"\n📈 测试股票: {stock['code']} ({stock['name']})")
        logger.info("-" * 60)
        
        result = collector.comprehensive_soe_analysis(stock['code'], stock['name'])
        all_results.append(result)
        
        time.sleep(2)  # 避免请求过于频繁
    
    # 保存结果
    df = pd.DataFrame([
        {
            '股票代码': r['stock_code'],
            '公司名称': r['company_name'],
            '最终评分': r['final_score'],
            '分类结果': r['final_classification'],
            '置信度': r['final_confidence'],
            '成功方法数': r['summary']['successful_methods'],
            '主要证据': '; '.join(r['summary']['primary_evidence'][:3])
        }
        for r in all_results
    ])
    
    df.to_csv('alternative_soe_methods_test.csv', index=False, encoding='utf-8-sig')
    
    # 保存详细结果
    with open('alternative_soe_methods_detailed.json', 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    
    logger.info("\n" + "=" * 80)
    logger.info("📊 测试总结:")
    logger.info(f"   测试股票数: {len(all_results)}")
    logger.info(f"   高置信度结果: {sum(1 for r in all_results if r['final_confidence'] == 'high')}")
    logger.info(f"   中等置信度结果: {sum(1 for r in all_results if r['final_confidence'] == 'medium')}")
    logger.info(f"   低置信度结果: {sum(1 for r in all_results if r['final_confidence'] == 'low')}")
    
    logger.info(f"\n💾 结果已保存:")
    logger.info(f"   简要结果: alternative_soe_methods_test.csv")
    logger.info(f"   详细结果: alternative_soe_methods_detailed.json")
    
    return all_results

if __name__ == "__main__":
    test_results = test_alternative_methods()
    logger.info("🎉 替代方法测试完成！")