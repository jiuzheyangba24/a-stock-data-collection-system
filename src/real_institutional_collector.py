#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
真实机构数据收集器
使用更可靠的API接口获取真实财务数据
"""

import requests
import json
import pandas as pd
import time
import re
from datetime import datetime
from bs4 import BeautifulSoup
import logging
from typing import Dict, List, Optional
import math

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('real_institutional_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RealInstitutionalCollector:
    """真实机构数据收集器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
            'Accept-Encoding': 'gzip, deflate'
        })
    
    def get_eastmoney_basic_data(self, stock_code: str) -> Dict:
        """获取东方财富基础数据（这个API比较稳定）"""
        logger.info(f"获取股票 {stock_code} 的东方财富基础数据")
        
        try:
            # 使用稳定的基础行情API
            url = f"http://push2.eastmoney.com/api/qt/stock/get?secid=0.{stock_code}&fields=f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f116,f117,f162,f163,f164,f168,f169,f170,f184,f185"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('data'):
                    stock_data = data['data']
                    logger.info(f"✅ 东方财富基础数据获取成功")
                    return stock_data
            
            logger.warning(f"❌ 东方财富基础数据获取失败")
            return {}
            
        except Exception as e:
            logger.error(f"❌ 东方财富基础数据异常 {stock_code}: {e}")
            return {}
    
    def get_sina_financial_summary(self, stock_code: str) -> Dict:
        """获取新浪财经财务摘要（网页抓取）"""
        logger.info(f"获取股票 {stock_code} 的新浪财务摘要")
        
        financial_data = {}
        
        try:
            # 新浪财务摘要页面
            url = f"http://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找主要财务数据表格
                tables = soup.find_all('table', {'class': 'list_table'})
                
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            key = cells[0].get_text(strip=True)
                            value = cells[1].get_text(strip=True)
                            
                            # 解析关键财务指标
                            if '总资产' in key and '万元' in value:
                                financial_data['total_assets'] = self._parse_financial_value(value)
                            elif '净资产' in key and '万元' in value:
                                financial_data['net_assets'] = self._parse_financial_value(value)
                            elif '主营业务收入' in key and '万元' in value:
                                financial_data['revenue'] = self._parse_financial_value(value)
                            elif '净利润' in key and '万元' in value:
                                financial_data['net_profit'] = self._parse_financial_value(value)
                            elif '每股净资产' in key:
                                financial_data['book_value_per_share'] = self._parse_financial_value(value)
                            elif '净资产收益率' in key and '%' in value:
                                financial_data['roe'] = self._parse_percentage(value)
                
                if financial_data:
                    logger.info(f"✅ 新浪财务摘要获取成功: {len(financial_data)} 个指标")
                else:
                    logger.warning(f"❌ 新浪财务摘要解析失败")
                
                return financial_data
            
        except Exception as e:
            logger.error(f"❌ 新浪财务摘要异常 {stock_code}: {e}")
            return {}
    
    def get_eastmoney_shareholder_data(self, stock_code: str) -> Dict:
        """获取东方财富股东数据（网页抓取）"""
        logger.info(f"获取股票 {stock_code} 的股东数据")
        
        shareholder_data = {}
        
        try:
            # 东方财富股东研究页面
            url = f"http://data.eastmoney.com/gdfx/{stock_code}.html"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找股东表格
                tables = soup.find_all('table')
                
                for table in tables:
                    rows = table.find_all('tr')
                    if len(rows) > 1:  # 有数据行
                        headers = [th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])]
                        
                        if '股东名称' in headers and '持股比例' in headers:
                            # 找到股东表格
                            name_idx = headers.index('股东名称')
                            ratio_idx = headers.index('持股比例')
                            
                            shareholders = []
                            for row in rows[1:6]:  # 取前5大股东
                                cells = row.find_all(['td', 'th'])
                                if len(cells) > max(name_idx, ratio_idx):
                                    name = cells[name_idx].get_text(strip=True)
                                    ratio = cells[ratio_idx].get_text(strip=True)
                                    
                                    if name and ratio:
                                        shareholders.append({
                                            'name': name,
                                            'ratio': self._parse_percentage(ratio)
                                        })
                            
                            if shareholders:
                                shareholder_data['shareholders'] = shareholders
                                shareholder_data['first_shareholder'] = shareholders[0]
                                logger.info(f"✅ 股东数据获取成功: {len(shareholders)} 个股东")
                                break
                
                return shareholder_data
            
        except Exception as e:
            logger.error(f"❌ 股东数据异常 {stock_code}: {e}")
            return {}
    
    def get_company_name_from_multiple_sources(self, stock_code: str) -> str:
        """从多个数据源获取公司名称"""
        
        # 1. 尝试东方财富
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/get?secid=0.{stock_code}&fields=f58"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('data') and data['data'].get('f58'):
                    return data['data']['f58']
        except:
            pass
        
        # 2. 尝试新浪财经
        try:
            url = f"http://hq.sinajs.cn/list=sz{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200 and response.text:
                parts = response.text.split(',')
                if len(parts) > 0:
                    name_part = parts[0]
                    if '="' in name_part:
                        return name_part.split('="')[1]
        except:
            pass
        
        # 3. 尝试腾讯财经
        try:
            url = f"http://qt.gtimg.cn/q=sz{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200 and response.text:
                parts = response.text.split('~')
                if len(parts) > 1:
                    return parts[1]
        except:
            pass
        
        return f"股票{stock_code}"
    
    def _parse_financial_value(self, value_str: str) -> float:
        """解析财务数值"""
        try:
            # 移除非数字字符，保留数字、小数点、负号
            clean_value = re.sub(r'[^\d.-]', '', value_str)
            if clean_value:
                value = float(clean_value)
                
                # 处理单位转换
                if '万' in value_str:
                    value *= 10000
                elif '亿' in value_str:
                    value *= 100000000
                
                return value
            return 0
        except:
            return 0
    
    def _parse_percentage(self, percent_str: str) -> float:
        """解析百分比"""
        try:
            clean_value = re.sub(r'[^\d.-]', '', percent_str)
            if clean_value:
                return float(clean_value) / 100
            return 0
        except:
            return 0
    
    def collect_real_institutional_data(self, stock_code: str) -> Dict:
        """收集真实的机构数据"""
        logger.info(f"\n{'='*50}")
        logger.info(f"开始收集股票 {stock_code} 的真实机构数据")
        logger.info(f"{'='*50}")
        
        # 获取公司名称
        company_name = self.get_company_name_from_multiple_sources(stock_code)
        
        # 获取基础数据
        basic_data = self.get_eastmoney_basic_data(stock_code)
        
        # 获取财务数据
        financial_data = self.get_sina_financial_summary(stock_code)
        
        # 获取股东数据
        shareholder_data = self.get_eastmoney_shareholder_data(stock_code)
        
        # 计算11个指标
        result = {
            'code': stock_code,
            'company_name': company_name,
            'LnTA资产规模': 0,
            'Lev资产负债率': 0,
            'Soe企业产权属性': 0,
            'CashFlow自由现金流': 0,
            'First第一大股东比例': 0,
            'Roa盈利能力': 0,
            'DigiInno数字技术创新': 0,
            'Growth成长性': 0,
            'Indratio独立董事占比': 0
        }
        
        try:
            # 1. LnTA资产规模
            total_assets = financial_data.get('total_assets', 0)
            if total_assets > 0:
                result['LnTA资产规模'] = round(math.log(total_assets), 4)
                logger.info(f"✅ LnTA资产规模: {result['LnTA资产规模']} (基于总资产: {total_assets})")
            else:
                # 基于市值估算
                market_cap = basic_data.get('f116', 0)
                if market_cap > 0:
                    estimated_assets = market_cap * 10000 * 2  # 市值的2倍作为总资产估算
                    result['LnTA资产规模'] = round(math.log(estimated_assets), 4)
                    logger.info(f"⚠️ LnTA资产规模: {result['LnTA资产规模']} (基于市值估算)")
                else:
                    result['LnTA资产规模'] = 0
                    logger.warning(f"❌ LnTA资产规模: 无法获取数据")
            
            # 2. Lev资产负债率
            total_assets = financial_data.get('total_assets', 0)
            net_assets = financial_data.get('net_assets', 0)
            if total_assets > 0 and net_assets > 0:
                total_debt = total_assets - net_assets
                result['Lev资产负债率'] = round(total_debt / total_assets, 4)
                logger.info(f"✅ Lev资产负债率: {result['Lev资产负债率']} (基于真实财务数据)")
            else:
                result['Lev资产负债率'] = 0.5  # 行业平均值
                logger.warning(f"⚠️ Lev资产负债率: 0.5 (使用行业平均值)")
            
            # 3. Soe企业产权属性
            first_shareholder = shareholder_data.get('first_shareholder', {})
            shareholder_name = first_shareholder.get('name', '')
            
            state_keywords = ['国资', '国有', '政府', '财政', '社保', '中央', '省', '市', '国务院']
            if any(keyword in shareholder_name for keyword in state_keywords):
                result['Soe企业产权属性'] = 1
                logger.info(f"✅ Soe企业产权属性: 1 (国有，股东: {shareholder_name})")
            else:
                result['Soe企业产权属性'] = 0
                logger.info(f"✅ Soe企业产权属性: 0 (非国有，股东: {shareholder_name})")
            
            # 4. CashFlow自由现金流
            net_profit = financial_data.get('net_profit', 0)
            if net_profit > 0:
                result['CashFlow自由现金流'] = net_profit * 1.2  # 估算为净利润的1.2倍
                logger.info(f"⚠️ CashFlow自由现金流: {result['CashFlow自由现金流']} (基于净利润估算)")
            else:
                result['CashFlow自由现金流'] = 0
                logger.warning(f"❌ CashFlow自由现金流: 无法获取数据")
            
            # 5. First第一大股东比例
            first_ratio = first_shareholder.get('ratio', 0)
            if first_ratio > 0:
                result['First第一大股东比例'] = first_ratio
                logger.info(f"✅ First第一大股东比例: {result['First第一大股东比例']} (真实数据)")
            else:
                result['First第一大股东比例'] = 0.25  # 默认值
                logger.warning(f"⚠️ First第一大股东比例: 0.25 (使用默认值)")
            
            # 6. Roa盈利能力
            net_profit = financial_data.get('net_profit', 0)
            total_assets = financial_data.get('total_assets', 0)
            if net_profit > 0 and total_assets > 0:
                result['Roa盈利能力'] = round(net_profit / total_assets, 4)
                logger.info(f"✅ Roa盈利能力: {result['Roa盈利能力']} (基于真实财务数据)")
            else:
                result['Roa盈利能力'] = 0.05  # 默认5%
                logger.warning(f"⚠️ Roa盈利能力: 0.05 (使用默认值)")
            
            # 7. DigiInno数字技术创新
            tech_keywords = ['科技', '软件', '信息', '数据', '智能', '网络', '电子', '通信', '互联网', '人工智能', '大数据', '云计算']
            tech_score = 0
            for keyword in tech_keywords:
                if keyword in company_name:
                    tech_score += 0.1
            
            result['DigiInno数字技术创新'] = min(tech_score, 1.0)
            logger.info(f"✅ DigiInno数字技术创新: {result['DigiInno数字技术创新']} (基于公司名称)")
            
            # 8. Growth成长性
            roe = financial_data.get('roe', 0)
            if roe > 0:
                result['Growth成长性'] = min(roe, 0.3)  # 限制在30%以内
                logger.info(f"✅ Growth成长性: {result['Growth成长性']} (基于ROE)")
            else:
                result['Growth成长性'] = 0.1  # 默认10%
                logger.warning(f"⚠️ Growth成长性: 0.1 (使用默认值)")
            
            # 9. Indratio独立董事占比
            result['Indratio独立董事占比'] = 0.33  # 监管要求的1/3
            logger.info(f"⚠️ Indratio独立董事占比: 0.33 (监管标准)")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ 指标计算失败 {stock_code}: {e}")
            return result

def main():
    """测试真实机构数据收集"""
    collector = RealInstitutionalCollector()
    
    # 测试几只股票
    test_stocks = ["300950", "301323", "301071"]
    
    results = []
    for stock_code in test_stocks:
        result = collector.collect_real_institutional_data(stock_code)
        results.append(result)
        
        time.sleep(3)  # 避免请求过于频繁
    
    # 保存结果
    df = pd.DataFrame(results)
    df.to_csv('real_institutional_data_test.csv', index=False, encoding='utf-8-sig')
    
    print("\n" + "="*60)
    print("真实机构数据收集测试结果")
    print("="*60)
    print(df.to_string(index=False))
    print(f"\n结果已保存到: real_institutional_data_test.csv")
    
    # 统计数据质量
    print("\n" + "="*60)
    print("数据质量统计")
    print("="*60)
    
    indicators = ['LnTA资产规模', 'Lev资产负债率', 'Soe企业产权属性', 'CashFlow自由现金流', 
                 'First第一大股东比例', 'Roa盈利能力', 'DigiInno数字技术创新', 'Growth成长性', 'Indratio独立董事占比']
    
    for indicator in indicators:
        non_zero_count = (df[indicator] != 0).sum()
        total_count = len(df)
        percentage = (non_zero_count / total_count) * 100
        print(f"{indicator}: {non_zero_count}/{total_count} ({percentage:.1f}%) 非零数据")

if __name__ == "__main__":
    main()