#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东方财富API探索器
测试多个可用的API接口，找到最佳的股东信息获取方案
"""

import requests
import json
import time
import logging
from typing import Dict, List, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class EastmoneyAPIExplorer:
    """东方财富API探索器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive'
        })
        
        # 多个API接口配置
        self.api_configs = {
            'push2_stock_info': {
                'url': 'http://push2.eastmoney.com/api/qt/stock/get',
                'params_template': {
                    'secid': '0.{stock_code}',
                    'fields': 'f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f116,f117,f162,f163,f164,f168,f169,f170,f184,f185'
                }
            },
            'push2_holder': {
                'url': 'http://push2.eastmoney.com/api/qt/stock/holder',
                'params_template': {
                    'secid': '0.{stock_code}'
                }
            },
            'datacenter_holder': {
                'url': 'http://datacenter-web.eastmoney.com/api/data/v1/get',
                'params_template': {
                    'sortColumns': 'HOLDER_RANK',
                    'sortTypes': '1',
                    'pageSize': '10',
                    'pageNumber': '1',
                    'reportName': 'RPT_HOLDERSHARETOP10',
                    'columns': 'ALL',
                    'filter': '(SECURITY_CODE="{stock_code}")',
                    'rt': '53739085'
                }
            },
            'f10_shareholder': {
                'url': 'http://f10.eastmoney.com/api/qt/sstock/get',
                'params_template': {
                    'stype': '2',
                    'code': '{stock_code}',
                    'ut': 'fa5fd1943c7b386f172d6893dbfba10b'
                }
            },
            'f10_company': {
                'url': 'http://f10.eastmoney.com/api/qt/sstock/get',
                'params_template': {
                    'stype': '4',
                    'code': '{stock_code}',
                    'ut': 'fa5fd1943c7b386f172d6893dbfba10b'
                }
            },
            'clist_basic': {
                'url': 'http://80.push2.eastmoney.com/api/qt/clist/get',
                'params_template': {
                    'pn': '1',
                    'pz': '1',
                    'po': '1',
                    'np': '1',
                    'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
                    'fltt': '2',
                    'invt': '2',
                    'fid': 'f3',
                    'fs': 'm:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23',
                    'fields': 'f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152'
                }
            }
        }
    
    def test_api(self, api_name: str, stock_code: str) -> Dict:
        """测试单个API接口"""
        logger.info(f"🔍 测试API: {api_name} - 股票: {stock_code}")
        
        config = self.api_configs.get(api_name)
        if not config:
            return {'error': f'未知API: {api_name}'}
        
        # 构建参数
        params = {}
        for key, value in config['params_template'].items():
            if isinstance(value, str) and '{stock_code}' in value:
                params[key] = value.format(stock_code=stock_code)
            else:
                params[key] = value
        
        try:
            response = self.session.get(
                config['url'], 
                params=params, 
                timeout=15
            )
            
            result = {
                'api_name': api_name,
                'stock_code': stock_code,
                'url': config['url'],
                'params': params,
                'status_code': response.status_code,
                'response_length': len(response.text),
                'success': False,
                'data': None,
                'error': None
            }
            
            if response.status_code == 200:
                if response.text.strip():
                    try:
                        data = response.json()
                        result['success'] = True
                        result['data'] = data
                        
                        # 分析数据结构
                        result['data_analysis'] = self._analyze_response_data(data, api_name)
                        
                        logger.info(f"✅ API {api_name} 成功返回数据")
                    except json.JSONDecodeError as e:
                        result['error'] = f'JSON解析失败: {e}'
                        logger.warning(f"❌ API {api_name} JSON解析失败")
                else:
                    result['error'] = '响应内容为空'
                    logger.warning(f"❌ API {api_name} 响应为空")
            else:
                result['error'] = f'HTTP状态码: {response.status_code}'
                logger.warning(f"❌ API {api_name} HTTP错误: {response.status_code}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ API {api_name} 请求异常: {e}")
            return {
                'api_name': api_name,
                'stock_code': stock_code,
                'success': False,
                'error': str(e)
            }
    
    def _analyze_response_data(self, data: Dict, api_name: str) -> Dict:
        """分析响应数据结构"""
        analysis = {
            'has_shareholder_info': False,
            'has_company_info': False,
            'data_keys': list(data.keys()) if isinstance(data, dict) else [],
            'data_type': type(data).__name__,
            'estimated_quality': 'unknown'
        }
        
        # 根据API类型分析数据
        if api_name == 'push2_holder':
            if isinstance(data, dict) and 'data' in data:
                holder_data = data.get('data', {})
                if 'gdrs' in holder_data:
                    analysis['has_shareholder_info'] = True
                    analysis['shareholder_count'] = len(holder_data.get('gdrs', []))
                    analysis['estimated_quality'] = 'high'
        
        elif api_name == 'datacenter_holder':
            if isinstance(data, dict) and 'result' in data:
                result_data = data.get('result', {})
                if 'data' in result_data and result_data['data']:
                    analysis['has_shareholder_info'] = True
                    analysis['shareholder_count'] = len(result_data['data'])
                    analysis['estimated_quality'] = 'high'
        
        elif api_name == 'f10_shareholder':
            if isinstance(data, dict) and 'data' in data:
                analysis['has_shareholder_info'] = True
                analysis['estimated_quality'] = 'medium'
        
        elif api_name == 'push2_stock_info':
            if isinstance(data, dict) and 'data' in data:
                analysis['has_company_info'] = True
                analysis['estimated_quality'] = 'medium'
        
        return analysis
    
    def test_all_apis(self, stock_code: str) -> List[Dict]:
        """测试所有API接口"""
        logger.info(f"🚀 开始测试所有API接口 - 股票: {stock_code}")
        
        results = []
        
        for api_name in self.api_configs.keys():
            result = self.test_api(api_name, stock_code)
            results.append(result)
            
            # 请求间隔
            time.sleep(1)
        
        return results
    
    def find_best_apis(self, stock_codes: List[str]) -> Dict:
        """找到最佳的API组合"""
        logger.info(f"🎯 寻找最佳API组合，测试股票: {stock_codes}")
        
        api_scores = {api_name: 0 for api_name in self.api_configs.keys()}
        detailed_results = []
        
        for stock_code in stock_codes:
            logger.info(f"📊 测试股票: {stock_code}")
            
            results = self.test_all_apis(stock_code)
            detailed_results.extend(results)
            
            # 评分
            for result in results:
                if result.get('success'):
                    api_name = result['api_name']
                    analysis = result.get('data_analysis', {})
                    
                    # 基础成功分
                    api_scores[api_name] += 10
                    
                    # 股东信息加分
                    if analysis.get('has_shareholder_info'):
                        api_scores[api_name] += 20
                    
                    # 公司信息加分
                    if analysis.get('has_company_info'):
                        api_scores[api_name] += 10
                    
                    # 质量加分
                    quality = analysis.get('estimated_quality', 'unknown')
                    if quality == 'high':
                        api_scores[api_name] += 15
                    elif quality == 'medium':
                        api_scores[api_name] += 8
            
            time.sleep(2)  # 股票间隔
        
        # 排序API
        sorted_apis = sorted(api_scores.items(), key=lambda x: x[1], reverse=True)
        
        summary = {
            'best_apis': sorted_apis,
            'recommendations': self._generate_recommendations(sorted_apis, detailed_results),
            'detailed_results': detailed_results
        }
        
        return summary
    
    def _generate_recommendations(self, sorted_apis: List, detailed_results: List) -> Dict:
        """生成推荐方案"""
        recommendations = {
            'primary_api': None,
            'backup_apis': [],
            'api_combination': [],
            'implementation_notes': []
        }
        
        # 找到最佳API
        if sorted_apis:
            best_api = sorted_apis[0]
            recommendations['primary_api'] = {
                'name': best_api[0],
                'score': best_api[1],
                'reason': '综合评分最高'
            }
            
            # 备用API
            for api_name, score in sorted_apis[1:4]:
                if score > 0:
                    recommendations['backup_apis'].append({
                        'name': api_name,
                        'score': score
                    })
        
        # 分析成功的API组合
        successful_apis = [api[0] for api in sorted_apis if api[1] > 0]
        
        if 'datacenter_holder' in successful_apis:
            recommendations['api_combination'].append({
                'purpose': '股东信息',
                'api': 'datacenter_holder',
                'priority': 1
            })
        
        if 'push2_holder' in successful_apis:
            recommendations['api_combination'].append({
                'purpose': '股东信息备用',
                'api': 'push2_holder',
                'priority': 2
            })
        
        if 'f10_company' in successful_apis:
            recommendations['api_combination'].append({
                'purpose': '公司基本信息',
                'api': 'f10_company',
                'priority': 1
            })
        
        # 实施建议
        recommendations['implementation_notes'] = [
            '优先使用评分最高的API作为主要数据源',
            '设置多个备用API以提高数据获取成功率',
            '实施请求频率控制，避免被限制',
            '对不同API的数据格式进行统一处理',
            '建立数据质量评估机制'
        ]
        
        return recommendations

def main():
    """主函数"""
    explorer = EastmoneyAPIExplorer()
    
    # 测试股票列表
    test_stocks = [
        '000001',  # 平安银行
        '000002',  # 万科A
        '600036',  # 招商银行
        '600000',  # 浦发银行
        '601398'   # 工商银行
    ]
    
    logger.info("🚀 开始东方财富API探索")
    
    # 寻找最佳API组合
    summary = explorer.find_best_apis(test_stocks)
    
    # 输出结果
    logger.info("=" * 60)
    logger.info("📊 API测试结果汇总:")
    logger.info("=" * 60)
    
    print("\n🏆 API评分排行:")
    for i, (api_name, score) in enumerate(summary['best_apis'], 1):
        print(f"  {i}. {api_name}: {score}分")
    
    print(f"\n🎯 推荐主要API: {summary['recommendations']['primary_api']}")
    
    print(f"\n🔄 推荐备用API:")
    for backup in summary['recommendations']['backup_apis']:
        print(f"  - {backup['name']}: {backup['score']}分")
    
    print(f"\n🛠️ 推荐API组合:")
    for combo in summary['recommendations']['api_combination']:
        print(f"  - {combo['purpose']}: {combo['api']} (优先级: {combo['priority']})")
    
    print(f"\n📝 实施建议:")
    for note in summary['recommendations']['implementation_notes']:
        print(f"  - {note}")
    
    # 保存详细结果
    import json
    with open('eastmoney_api_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    logger.info("💾 详细结果已保存到: eastmoney_api_test_results.json")
    logger.info("🎉 API探索完成!")

if __name__ == "__main__":
    main()