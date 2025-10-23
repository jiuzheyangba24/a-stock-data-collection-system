#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多数据源财务数据收集器
集成多个免费API，提供数据交叉验证和智能选择功能
"""

import requests
import json
import time
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
import re
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple
import baostock as bs

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('multi_source_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MultiSourceFinancialCollector:
    """多数据源财务数据收集器"""
    
    def __init__(self):
        self.data_sources = {
            'baostock': {'weight': 0.4, 'reliability': 0.9},
            'eastmoney': {'weight': 0.3, 'reliability': 0.8},
            'sina': {'weight': 0.2, 'reliability': 0.7},
            'tencent': {'weight': 0.1, 'reliability': 0.6}
        }
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def get_baostock_data(self, stock_code: str, year: int = 2022, quarter: int = 4) -> Dict:
        """获取BaoStock财务数据"""
        try:
            bs.login()
            
            # 转换股票代码格式
            if stock_code.startswith('6'):
                bs_code = f"sh.{stock_code}"
            else:
                bs_code = f"sz.{stock_code}"
            
            # 获取利润表数据
            profit_rs = bs.query_profit_data(code=bs_code, year=year, quarter=quarter)
            profit_data = {}
            if profit_rs.error_code == '0' and profit_rs.data:
                profit_list = []
                while profit_rs.next():
                    profit_list.append(profit_rs.get_row_data())
                if profit_list:
                    profit_fields = profit_rs.fields
                    profit_row = profit_list[0]
                    for i, field in enumerate(profit_fields):
                        if i < len(profit_row):
                            profit_data[field] = profit_row[i]
            
            # 获取资产负债表数据
            balance_rs = bs.query_balance_data(code=bs_code, year=year, quarter=quarter)
            balance_data = {}
            if balance_rs.error_code == '0' and balance_rs.data:
                balance_list = []
                while balance_rs.next():
                    balance_list.append(balance_rs.get_row_data())
                if balance_list:
                    balance_fields = balance_rs.fields
                    balance_row = balance_list[0]
                    for i, field in enumerate(balance_fields):
                        if i < len(balance_row):
                            balance_data[field] = balance_row[i]
            
            # 获取现金流量表数据
            cash_rs = bs.query_cash_flow_data(code=bs_code, year=year, quarter=quarter)
            cash_data = {}
            if cash_rs.error_code == '0' and cash_rs.data:
                cash_list = []
                while cash_rs.next():
                    cash_list.append(cash_rs.get_row_data())
                if cash_list:
                    cash_fields = cash_rs.fields
                    cash_row = cash_list[0]
                    for i, field in enumerate(cash_fields):
                        if i < len(cash_row):
                            cash_data[field] = cash_row[i]
            
            bs.logout()
            
            # 计算关键指标
            result = {
                'source': 'baostock',
                'stock_code': stock_code,
                'data_time': f"{year}Q{quarter}",
                'raw_data': {
                    'profit': profit_data,
                    'balance': balance_data,
                    'cash_flow': cash_data
                }
            }
            
            # 提取关键财务指标
            try:
                # 营业收入
                operating_revenue = self._safe_float(profit_data.get('MBRevenue', 0))
                # 净利润
                net_profit = self._safe_float(profit_data.get('netProfit', 0))
                # 总资产
                total_assets = self._safe_float(balance_data.get('totalAssets', 0))
                # 总负债
                total_liability = self._safe_float(balance_data.get('totalLiability', 0))
                # 资产负债率
                asset_liability_ratio = self._safe_float(balance_data.get('liabilityToAsset', 0))
                
                result['indicators'] = {
                    'operating_revenue': operating_revenue,
                    'net_profit': net_profit,
                    'total_assets': total_assets,
                    'total_liability': total_liability,
                    'asset_liability_ratio': asset_liability_ratio,
                    'roa': net_profit / total_assets if total_assets > 0 else 0,
                    'ln_assets': np.log(total_assets) if total_assets > 0 else 0,
                    'ln_revenue': np.log(operating_revenue) if operating_revenue > 0 else 0
                }
                
                logger.info(f"BaoStock数据获取成功: {stock_code}")
                return result
                
            except Exception as e:
                logger.warning(f"BaoStock指标计算失败: {e}")
                return result
                
        except Exception as e:
            logger.error(f"BaoStock数据获取失败 {stock_code}: {e}")
            return None
    
    def get_eastmoney_data(self, stock_code: str) -> Dict:
        """获取东方财富财务数据"""
        try:
            url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
            params = {
                'sortColumns': 'NOTICE_DATE,ACTUAL_DATE,REPORT_DATE',
                'sortTypes': '-1,-1,-1',
                'pageSize': '10',
                'pageNumber': '1',
                'reportName': 'RPT_LICO_FN_CPD',
                'columns': 'ALL',
                'filter': f'(SECURITY_CODE="{stock_code}")'
            }
            
            headers = {
                'Referer': 'https://data.eastmoney.com/',
                'Accept': 'application/json, text/plain, */*'
            }
            
            response = self.session.get(url, params=params, headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if 'result' in data and 'data' in data['result'] and data['result']['data']:
                    records = data['result']['data']
                    latest_record = records[0]
                    
                    result = {
                        'source': 'eastmoney',
                        'stock_code': stock_code,
                        'data_time': latest_record.get('REPORT_DATE', ''),
                        'raw_data': latest_record
                    }
                    
                    # 提取关键财务指标
                    try:
                        indicators = {}
                        
                        # 营业收入
                        if 'TOTAL_OPERATE_INCOME' in latest_record:
                            indicators['operating_revenue'] = self._safe_float(latest_record['TOTAL_OPERATE_INCOME'])
                        
                        # 净利润
                        if 'PARENT_NETPROFIT' in latest_record:
                            indicators['net_profit'] = self._safe_float(latest_record['PARENT_NETPROFIT'])
                        
                        # 总资产
                        if 'TOTAL_ASSETS' in latest_record:
                            indicators['total_assets'] = self._safe_float(latest_record['TOTAL_ASSETS'])
                        
                        # 资产负债率
                        if 'ASSET_LIAB_RATIO' in latest_record:
                            indicators['asset_liability_ratio'] = self._safe_float(latest_record['ASSET_LIAB_RATIO'])
                        
                        # ROA
                        if 'ROA' in latest_record:
                            indicators['roa'] = self._safe_float(latest_record['ROA'])
                        
                        # 计算对数指标
                        if 'total_assets' in indicators and indicators['total_assets'] > 0:
                            indicators['ln_assets'] = np.log(indicators['total_assets'])
                        
                        if 'operating_revenue' in indicators and indicators['operating_revenue'] > 0:
                            indicators['ln_revenue'] = np.log(indicators['operating_revenue'])
                        
                        result['indicators'] = indicators
                        
                        logger.info(f"东方财富数据获取成功: {stock_code}")
                        return result
                        
                    except Exception as e:
                        logger.warning(f"东方财富指标提取失败: {e}")
                        return result
                        
        except Exception as e:
            logger.error(f"东方财富数据获取失败 {stock_code}: {e}")
            
        return None
    
    def get_sina_data(self, stock_code: str) -> Dict:
        """获取新浪财经财务数据"""
        try:
            # 新浪财经财务摘要API
            url = f"https://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
            
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                result = {
                    'source': 'sina',
                    'stock_code': stock_code,
                    'data_time': datetime.now().strftime('%Y-%m-%d'),
                    'raw_data': {},
                    'indicators': {}
                }
                
                # 查找财务数据表格
                tables = soup.find_all('table')
                
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            key = cells[0].get_text(strip=True)
                            value = cells[1].get_text(strip=True)
                            
                            # 提取关键指标
                            if '资产负债率' in key:
                                result['indicators']['asset_liability_ratio'] = self._extract_percentage(value)
                            elif '净资产收益率' in key:
                                result['indicators']['roe'] = self._extract_percentage(value)
                            elif '总资产' in key and '周转率' not in key:
                                result['indicators']['total_assets'] = self._extract_number(value)
                            elif '营业收入' in key:
                                result['indicators']['operating_revenue'] = self._extract_number(value)
                            elif '净利润' in key:
                                result['indicators']['net_profit'] = self._extract_number(value)
                
                # 计算对数指标
                if 'total_assets' in result['indicators'] and result['indicators']['total_assets'] > 0:
                    result['indicators']['ln_assets'] = np.log(result['indicators']['total_assets'])
                
                if 'operating_revenue' in result['indicators'] and result['indicators']['operating_revenue'] > 0:
                    result['indicators']['ln_revenue'] = np.log(result['indicators']['operating_revenue'])
                
                if result['indicators']:
                    logger.info(f"新浪财经数据获取成功: {stock_code}")
                    return result
                    
        except Exception as e:
            logger.error(f"新浪财经数据获取失败 {stock_code}: {e}")
            
        return None
    
    def get_tencent_data(self, stock_code: str) -> Dict:
        """获取腾讯财经财务数据"""
        try:
            # 腾讯财经API
            url = f"https://qt.gtimg.cn/q=s_{stock_code}"
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                result = {
                    'source': 'tencent',
                    'stock_code': stock_code,
                    'data_time': datetime.now().strftime('%Y-%m-%d'),
                    'raw_data': content,
                    'indicators': {}
                }
                
                # 解析腾讯财经数据格式
                # 格式通常为: v_s_股票代码="数据1~数据2~数据3~..."
                pattern = rf'v_s_{stock_code}="([^"]+)"'
                match = re.search(pattern, content)
                
                if match:
                    data_parts = match.group(1).split('~')
                    if len(data_parts) > 10:
                        # 腾讯财经数据字段映射（需要根据实际API调整）
                        try:
                            result['indicators']['current_price'] = self._safe_float(data_parts[3])
                            result['indicators']['market_cap'] = self._safe_float(data_parts[45]) if len(data_parts) > 45 else 0
                            
                            logger.info(f"腾讯财经数据获取成功: {stock_code}")
                            return result
                        except:
                            pass
                            
        except Exception as e:
            logger.error(f"腾讯财经数据获取失败 {stock_code}: {e}")
            
        return None
    
    def collect_multi_source_data(self, stock_code: str) -> Dict:
        """收集多数据源财务数据"""
        logger.info(f"开始收集多源数据: {stock_code}")
        
        all_data = {}
        
        # 收集各数据源数据
        sources = [
            ('baostock', self.get_baostock_data),
            ('eastmoney', self.get_eastmoney_data),
            ('sina', self.get_sina_data),
            ('tencent', self.get_tencent_data)
        ]
        
        for source_name, collector_func in sources:
            try:
                if source_name == 'baostock':
                    data = collector_func(stock_code)
                else:
                    data = collector_func(stock_code)
                
                if data:
                    all_data[source_name] = data
                    logger.info(f"{source_name}数据收集成功")
                else:
                    logger.warning(f"{source_name}数据收集失败")
                    
                time.sleep(1)  # 避免请求过快
                
            except Exception as e:
                logger.error(f"{source_name}数据收集异常: {e}")
        
        return all_data
    
    def cross_validate_data(self, multi_source_data: Dict) -> Dict:
        """交叉验证多源数据"""
        if not multi_source_data:
            return None
        
        # 收集所有指标
        all_indicators = {}
        source_weights = {}
        
        for source_name, data in multi_source_data.items():
            if 'indicators' in data:
                source_weight = self.data_sources.get(source_name, {}).get('weight', 0.1)
                source_weights[source_name] = source_weight
                
                for indicator, value in data['indicators'].items():
                    if indicator not in all_indicators:
                        all_indicators[indicator] = []
                    
                    all_indicators[indicator].append({
                        'source': source_name,
                        'value': value,
                        'weight': source_weight
                    })
        
        # 计算加权平均值和置信度
        validated_indicators = {}
        validation_details = {}
        
        for indicator, values in all_indicators.items():
            if not values:
                continue
            
            # 过滤有效数值
            valid_values = [v for v in values if isinstance(v['value'], (int, float)) and not np.isnan(v['value']) and v['value'] != 0]
            
            if not valid_values:
                continue
            
            if len(valid_values) == 1:
                # 只有一个数据源
                validated_indicators[indicator] = valid_values[0]['value']
                validation_details[indicator] = {
                    'sources_count': 1,
                    'confidence': 0.6,
                    'method': 'single_source',
                    'sources': [valid_values[0]['source']]
                }
            else:
                # 多个数据源，计算加权平均
                total_weight = sum(v['weight'] for v in valid_values)
                weighted_sum = sum(v['value'] * v['weight'] for v in valid_values)
                weighted_avg = weighted_sum / total_weight if total_weight > 0 else 0
                
                # 计算数据一致性
                values_list = [v['value'] for v in valid_values]
                std_dev = np.std(values_list)
                mean_val = np.mean(values_list)
                cv = std_dev / mean_val if mean_val != 0 else float('inf')  # 变异系数
                
                # 计算置信度
                consistency_score = max(0, 1 - cv)  # 变异系数越小，一致性越高
                source_score = min(1.0, len(valid_values) / len(self.data_sources))  # 数据源覆盖度
                confidence = (consistency_score * 0.7 + source_score * 0.3)
                
                validated_indicators[indicator] = weighted_avg
                validation_details[indicator] = {
                    'sources_count': len(valid_values),
                    'confidence': confidence,
                    'consistency_score': consistency_score,
                    'coefficient_of_variation': cv,
                    'method': 'weighted_average',
                    'sources': [v['source'] for v in valid_values],
                    'raw_values': {v['source']: v['value'] for v in valid_values}
                }
        
        # 计算整体数据质量评分
        if validation_details:
            avg_confidence = np.mean([details['confidence'] for details in validation_details.values()])
            source_coverage = len(multi_source_data) / len(self.data_sources)
            data_completeness = len(validated_indicators) / 8  # 假设需要8个关键指标
            
            overall_quality = (avg_confidence * 0.5 + source_coverage * 0.3 + min(1.0, data_completeness) * 0.2)
        else:
            overall_quality = 0.0
        
        result = {
            'stock_code': list(multi_source_data.values())[0]['stock_code'],
            'validated_indicators': validated_indicators,
            'validation_details': validation_details,
            'data_sources_used': list(multi_source_data.keys()),
            'overall_quality_score': overall_quality,
            'collection_time': datetime.now().isoformat()
        }
        
        logger.info(f"数据交叉验证完成，质量评分: {overall_quality:.3f}")
        return result
    
    def _safe_float(self, value) -> float:
        """安全转换为浮点数"""
        if value is None or value == '' or value == '--':
            return 0.0
        try:
            if isinstance(value, str):
                # 移除千分位分隔符和百分号
                value = value.replace(',', '').replace('%', '').strip()
            return float(value)
        except (ValueError, TypeError):
            return 0.0
    
    def _extract_number(self, text: str) -> float:
        """从文本中提取数字"""
        if not text:
            return 0.0
        
        # 移除非数字字符，保留小数点和负号
        cleaned = re.sub(r'[^\d.-]', '', text.replace(',', ''))
        
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0
    
    def _extract_percentage(self, text: str) -> float:
        """从文本中提取百分比"""
        if not text:
            return 0.0
        
        # 查找百分比数字
        match = re.search(r'([-+]?\d*\.?\d+)%?', text)
        if match:
            try:
                value = float(match.group(1))
                # 如果文本中包含%，则除以100
                if '%' in text:
                    value = value / 100
                return value
            except ValueError:
                pass
        
        return 0.0

def main():
    """主函数"""
    collector = MultiSourceFinancialCollector()
    
    # 测试股票列表
    test_stocks = ['000001', '600519', '000858', '002415', '300750']
    
    results = []
    
    for stock_code in test_stocks:
        logger.info(f"\n{'='*60}")
        logger.info(f"处理股票: {stock_code}")
        
        try:
            # 收集多源数据
            multi_data = collector.collect_multi_source_data(stock_code)
            
            if multi_data:
                # 交叉验证
                validated_result = collector.cross_validate_data(multi_data)
                
                if validated_result:
                    results.append(validated_result)
                    logger.info(f"股票 {stock_code} 处理完成，质量评分: {validated_result['overall_quality_score']:.3f}")
                else:
                    logger.warning(f"股票 {stock_code} 验证失败")
            else:
                logger.warning(f"股票 {stock_code} 无有效数据")
                
        except Exception as e:
            logger.error(f"处理股票 {stock_code} 时发生异常: {e}")
        
        time.sleep(2)  # 避免请求过快
    
    # 保存结果
    if results:
        # 转换为DataFrame
        df_data = []
        for result in results:
            row = {
                'stock_code': result['stock_code'],
                'overall_quality_score': result['overall_quality_score'],
                'data_sources_count': len(result['data_sources_used']),
                'data_sources_used': ','.join(result['data_sources_used']),
                'collection_time': result['collection_time']
            }
            
            # 添加验证后的指标
            for indicator, value in result['validated_indicators'].items():
                row[f'validated_{indicator}'] = value
            
            # 添加验证详情
            for indicator, details in result['validation_details'].items():
                row[f'{indicator}_confidence'] = details['confidence']
                row[f'{indicator}_sources_count'] = details['sources_count']
            
            df_data.append(row)
        
        df = pd.DataFrame(df_data)
        output_file = 'multi_source_validated_data.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        
        logger.info(f"\n数据收集完成！")
        logger.info(f"成功处理 {len(results)} 只股票")
        logger.info(f"平均质量评分: {np.mean([r['overall_quality_score'] for r in results]):.3f}")
        logger.info(f"结果已保存到: {output_file}")
        
        # 生成质量报告
        quality_report = {
            'summary': {
                'total_stocks': len(results),
                'average_quality_score': float(np.mean([r['overall_quality_score'] for r in results])),
                'high_quality_count': len([r for r in results if r['overall_quality_score'] >= 0.8]),
                'data_sources_coverage': {
                    source: len([r for r in results if source in r['data_sources_used']])
                    for source in ['baostock', 'eastmoney', 'sina', 'tencent']
                }
            },
            'detailed_results': results
        }
        
        with open('multi_source_quality_report.json', 'w', encoding='utf-8') as f:
            json.dump(quality_report, f, ensure_ascii=False, indent=2)
        
        logger.info("质量报告已保存到: multi_source_quality_report.json")

if __name__ == "__main__":
    main()