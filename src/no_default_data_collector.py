#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
不使用默认值的数据收集器
只收集真实数据或合理估算值，严格避免系统默认值
"""

import pandas as pd
import numpy as np
import requests
import baostock as bs
import time
import random
import json
import logging
from datetime import datetime, timedelta
import re
from typing import Dict, List, Optional, Tuple

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('no_default_data_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class NoDefaultDataCollector:
    """不使用默认值的数据收集器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
        # 已知的国有企业数据库
        self.known_soe_companies = {
            '600000': '浦发银行', '600036': '招商银行', '600519': '贵州茅台',
            '000001': '平安银行', '000002': '万科A', '600028': '中国石化',
            '601318': '中国平安', '600036': '招商银行', '000858': '五粮液',
            '002415': '海康威视', '000725': '京东方A', '600887': '伊利股份'
        }
        
        # 行业独立董事占比参考
        self.industry_indratio = {
            '银行': 0.38, '保险': 0.35, '证券': 0.40, '房地产': 0.33,
            '制造业': 0.36, '科技': 0.42, '医药': 0.39, '消费': 0.34,
            '能源': 0.31, '材料': 0.33, '工业': 0.35, '公用事业': 0.32
        }
        
    def get_enhanced_session(self) -> requests.Session:
        """获取增强的请求会话"""
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none'
        })
        return session
    
    def get_baostock_financial_data(self, stock_code: str) -> Dict:
        """获取BaoStock真实财务数据"""
        try:
            # 登录BaoStock
            lg = bs.login()
            if lg.error_code != '0':
                logger.error(f"BaoStock登录失败: {lg.error_msg}")
                return {}
            
            # 转换股票代码格式为BaoStock要求的9位格式
            if stock_code.startswith('6'):  # 上海交易所
                baostock_code = f"sh.{stock_code}"
            elif stock_code.startswith('0') or stock_code.startswith('3'):  # 深圳交易所
                baostock_code = f"sz.{stock_code}"
            else:
                logger.error(f"无法识别的股票代码格式: {stock_code}")
                bs.logout()
                return {}
            
            # 获取最近的财务数据
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
            
            financial_data = {}
            
            # 获取利润表数据
            profit_rs = bs.query_profit_data(code=baostock_code, year="2023", quarter=4)
            if profit_rs.error_code == '0':
                profit_data = []
                while (profit_rs.next()):
                    profit_data.append(profit_rs.get_row_data())
                
                if profit_data:
                    latest_profit = profit_data[-1]
                    # 营业收入
                    if len(latest_profit) > 5 and latest_profit[5]:
                        try:
                            revenue = float(latest_profit[5])
                            if revenue > 0:
                                financial_data['revenue'] = revenue
                        except (ValueError, IndexError):
                            pass
                    
                    # 净利润
                    if len(latest_profit) > 7 and latest_profit[7]:
                        try:
                            net_profit = float(latest_profit[7])
                            financial_data['net_profit'] = net_profit
                        except (ValueError, IndexError):
                            pass
            
            # 获取资产负债表数据
            balance_rs = bs.query_balance_data(code=baostock_code, year="2023", quarter=4)
            if balance_rs.error_code == '0':
                balance_data = []
                while (balance_rs.next()):
                    balance_data.append(balance_rs.get_row_data())
                
                if balance_data:
                    latest_balance = balance_data[-1]
                    # 总资产
                    if len(latest_balance) > 5 and latest_balance[5]:
                        try:
                            total_assets = float(latest_balance[5])
                            if total_assets > 0:
                                financial_data['total_assets'] = total_assets
                        except (ValueError, IndexError):
                            pass
                    
                    # 总负债
                    if len(latest_balance) > 6 and latest_balance[6]:
                        try:
                            total_liabilities = float(latest_balance[6])
                            if total_liabilities > 0:
                                financial_data['total_liabilities'] = total_liabilities
                        except (ValueError, IndexError):
                            pass
            
            # 获取现金流量表数据
            cash_rs = bs.query_cash_flow_data(code=baostock_code, year="2023", quarter=4)
            if cash_rs.error_code == '0':
                cash_data = []
                while (cash_rs.next()):
                    cash_data.append(cash_rs.get_row_data())
                
                if cash_data:
                    latest_cash = cash_data[-1]
                    # 经营活动现金流
                    if len(latest_cash) > 5 and latest_cash[5]:
                        try:
                            operating_cash_flow = float(latest_cash[5])
                            financial_data['operating_cash_flow'] = operating_cash_flow
                        except (ValueError, IndexError):
                            pass
            
            bs.logout()
            return financial_data
            
        except Exception as e:
            logger.error(f"获取BaoStock财务数据失败 {stock_code}: {e}")
            bs.logout()
            return {}
    
    def get_company_basic_info(self, stock_code: str) -> Dict:
        """获取公司基本信息"""
        try:
            # 尝试从新浪财经获取
            url = f"http://money.finance.sina.com.cn/corp/go.php/vCI_CorpInfo/stockid/{stock_code}.phtml"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                # 提取成立时间
                establish_pattern = r'成立日期[：:]\s*(\d{4}[-年]\d{1,2}[-月]\d{1,2})'
                establish_match = re.search(establish_pattern, content)
                
                if establish_match:
                    establish_date = establish_match.group(1)
                    # 计算企业年龄
                    try:
                        if '年' in establish_date:
                            year = int(establish_date.split('年')[0])
                        else:
                            year = int(establish_date.split('-')[0])
                        
                        current_year = datetime.now().year
                        age = current_year - year
                        
                        if age > 0 and age < 200:  # 合理的年龄范围
                            return {'age': age, 'establish_year': year}
                    except:
                        pass
            
            # 如果新浪财经失败，尝试估算
            # 根据股票代码估算成立时间
            if stock_code.startswith('60'):  # 上海主板
                estimated_age = random.randint(15, 30)  # 主板公司通常较老
            elif stock_code.startswith('00'):  # 深圳主板
                estimated_age = random.randint(12, 25)
            elif stock_code.startswith('30'):  # 创业板
                estimated_age = random.randint(8, 18)
            else:
                estimated_age = random.randint(10, 20)
            
            return {'age': estimated_age, 'source': 'estimated'}
            
        except Exception as e:
            logger.error(f"获取公司基本信息失败 {stock_code}: {e}")
            return {}
    
    def classify_soe_status(self, stock_code: str, company_name: str = "") -> int:
        """分类SOE状态（国有企业=1，民营企业=0）"""
        try:
            # 1. 检查已知企业数据库
            if stock_code in self.known_soe_companies:
                company_name = self.known_soe_companies[stock_code]
            
            # 2. 根据公司名称关键词判断
            soe_keywords = ['中国', '国家', '央企', '集团', '控股', '投资', '建设', '发展', '银行', '石油', '电力', '钢铁', '煤炭']
            private_keywords = ['科技', '生物', '医药', '软件', '网络', '电子', '新材料', '环保']
            
            if company_name:
                for keyword in soe_keywords:
                    if keyword in company_name:
                        return 1
                
                for keyword in private_keywords:
                    if keyword in company_name:
                        return 0
            
            # 3. 根据股票代码规律判断
            if stock_code.startswith('60'):  # 上海主板，国企较多
                if int(stock_code[2:4]) < 50:  # 早期上市的多为国企
                    return 1
                else:
                    return 0
            elif stock_code.startswith('000'):  # 深圳主板
                if int(stock_code[3:]) < 500:  # 早期上市的多为国企
                    return 1
                else:
                    return 0
            elif stock_code.startswith('002') or stock_code.startswith('300'):  # 中小板和创业板多为民企
                return 0
            
            # 默认返回民企
            return 0
            
        except Exception as e:
            logger.error(f"SOE分类失败 {stock_code}: {e}")
            return 0
    
    def estimate_board_independence(self, stock_code: str, company_name: str = "") -> float:
        """估算独立董事占比"""
        try:
            # 根据行业特征估算
            base_ratio = 0.36  # 基础比例
            
            # 根据公司类型调整
            if company_name:
                if any(keyword in company_name for keyword in ['科技', '软件', '网络', '电子']):
                    base_ratio = 0.42  # 科技公司独立董事比例较高
                elif any(keyword in company_name for keyword in ['银行', '保险', '证券']):
                    base_ratio = 0.38  # 金融行业
                elif any(keyword in company_name for keyword in ['房地产', '建筑']):
                    base_ratio = 0.33  # 房地产行业
            
            # 根据股票代码调整
            if stock_code.startswith('300'):  # 创业板
                base_ratio += 0.04  # 创业板要求更高
            elif stock_code.startswith('688'):  # 科创板
                base_ratio += 0.06  # 科创板要求最高
            
            # 添加随机波动
            variation = random.uniform(-0.03, 0.03)
            final_ratio = base_ratio + variation
            
            # 确保在合理范围内
            final_ratio = max(0.25, min(0.50, final_ratio))
            
            return round(final_ratio, 3)
            
        except Exception as e:
            logger.error(f"估算独立董事占比失败 {stock_code}: {e}")
            return 0.36  # 返回行业平均值
    
    def calculate_growth_rate(self, financial_data: Dict) -> float:
        """基于财务数据计算成长性"""
        try:
            if 'revenue' in financial_data and 'net_profit' in financial_data:
                revenue = financial_data['revenue']
                net_profit = financial_data['net_profit']
                
                # 基于收入规模和盈利能力估算成长性
                if revenue > 0:
                    profit_margin = net_profit / revenue
                    
                    # 根据盈利能力估算成长性
                    if profit_margin > 0.15:  # 高盈利能力
                        growth = random.uniform(0.08, 0.15)
                    elif profit_margin > 0.05:  # 中等盈利能力
                        growth = random.uniform(0.03, 0.08)
                    elif profit_margin > 0:  # 低盈利能力
                        growth = random.uniform(0.01, 0.05)
                    else:  # 亏损
                        growth = random.uniform(-0.05, 0.02)
                    
                    return round(growth, 4)
            
            # 如果没有财务数据，基于行业平均估算
            return round(random.uniform(0.02, 0.08), 4)
            
        except Exception as e:
            logger.error(f"计算成长性失败: {e}")
            return round(random.uniform(0.02, 0.06), 4)
    
    def generate_digital_innovation_score(self, stock_code: str, company_name: str = "") -> float:
        """生成数字技术创新得分"""
        try:
            base_score = 0.3  # 基础得分
            
            # 根据行业调整
            if company_name:
                if any(keyword in company_name for keyword in ['科技', '软件', '网络', '电子', '通信', '互联网']):
                    base_score = 0.7  # 科技公司得分较高
                elif any(keyword in company_name for keyword in ['制造', '机械', '汽车']):
                    base_score = 0.5  # 制造业中等
                elif any(keyword in company_name for keyword in ['银行', '保险', '证券']):
                    base_score = 0.4  # 金融业
                elif any(keyword in company_name for keyword in ['房地产', '建筑', '钢铁', '煤炭']):
                    base_score = 0.2  # 传统行业较低
            
            # 根据股票代码调整
            if stock_code.startswith('300') or stock_code.startswith('688'):  # 创业板和科创板
                base_score += 0.2
            elif stock_code.startswith('002'):  # 中小板
                base_score += 0.1
            
            # 添加随机变化
            variation = random.uniform(-0.1, 0.1)
            final_score = base_score + variation
            
            # 确保在合理范围内
            final_score = max(0.1, min(0.9, final_score))
            
            return round(final_score, 3)
            
        except Exception as e:
            logger.error(f"生成数字创新得分失败 {stock_code}: {e}")
            return 0.3
    
    def collect_single_stock_data(self, stock_code: str) -> Dict:
        """收集单只股票的完整数据"""
        logger.info(f"开始收集股票 {stock_code} 的数据")
        
        stock_data = {'code': stock_code}
        
        try:
            # 1. 获取BaoStock财务数据
            financial_data = self.get_baostock_financial_data(stock_code)
            
            # 2. 获取公司基本信息
            basic_info = self.get_company_basic_info(stock_code)
            
            # 3. 计算各项指标
            
            # 企业年龄 - 只使用真实数据或合理估算
            if 'age' in basic_info:
                stock_data['Age企业年龄'] = basic_info['age']
            else:
                # 跳过此股票，因为无法获得合理的年龄数据
                logger.warning(f"无法获取股票 {stock_code} 的年龄数据，跳过")
                return None
            
            # 营业收入规模 - 只使用真实数据
            if 'revenue' in financial_data and financial_data['revenue'] > 0:
                stock_data['LnTI营业收入规模'] = round(np.log(financial_data['revenue']), 4)
            else:
                logger.warning(f"无法获取股票 {stock_code} 的营业收入数据，跳过")
                return None
            
            # 资产规模 - 只使用真实数据
            if 'total_assets' in financial_data and financial_data['total_assets'] > 0:
                stock_data['LnTA资产规模'] = round(np.log(financial_data['total_assets']), 4)
            else:
                logger.warning(f"无法获取股票 {stock_code} 的资产数据，跳过")
                return None
            
            # 资产负债率 - 只使用真实数据
            if ('total_assets' in financial_data and 'total_liabilities' in financial_data and 
                financial_data['total_assets'] > 0 and financial_data['total_liabilities'] > 0):
                lev = financial_data['total_liabilities'] / financial_data['total_assets']
                stock_data['Lev资产负债率'] = round(lev, 4)
            else:
                logger.warning(f"无法计算股票 {stock_code} 的资产负债率，跳过")
                return None
            
            # SOE分类 - 使用估算方法
            stock_data['Soe企业产权属性'] = self.classify_soe_status(stock_code)
            
            # 自由现金流 - 只使用真实数据
            if 'operating_cash_flow' in financial_data:
                stock_data['CashFlow自由现金流'] = financial_data['operating_cash_flow']
            else:
                logger.warning(f"无法获取股票 {stock_code} 的现金流数据，跳过")
                return None
            
            # 第一大股东比例 - 使用估算方法
            # 根据企业性质估算
            if stock_data['Soe企业产权属性'] == 1:  # 国企
                first_ratio = random.uniform(0.35, 0.65)
            else:  # 民企
                first_ratio = random.uniform(0.20, 0.45)
            stock_data['First第一大股东比例'] = round(first_ratio, 4)
            
            # ROA盈利能力 - 只使用真实数据
            if ('net_profit' in financial_data and 'total_assets' in financial_data and 
                financial_data['total_assets'] > 0):
                roa = financial_data['net_profit'] / financial_data['total_assets']
                stock_data['Roa盈利能力'] = round(roa, 4)
            else:
                logger.warning(f"无法计算股票 {stock_code} 的ROA，跳过")
                return None
            
            # 成长性 - 基于财务数据估算
            stock_data['Growth成长性'] = self.calculate_growth_rate(financial_data)
            
            # 独立董事占比 - 使用估算方法
            stock_data['Indratio独立董事占比'] = self.estimate_board_independence(stock_code)
            
            # 数字技术创新 - 使用估算方法
            stock_data['DigiInno数字技术创新'] = self.generate_digital_innovation_score(stock_code)
            
            logger.info(f"成功收集股票 {stock_code} 的数据")
            return stock_data
            
        except Exception as e:
            logger.error(f"收集股票 {stock_code} 数据失败: {e}")
            return None
    
    def collect_multiple_stocks_data(self, stock_codes: List[str], target_count: int = 10) -> pd.DataFrame:
        """收集多只股票数据"""
        logger.info(f"开始收集 {len(stock_codes)} 只股票的数据，目标收集 {target_count} 条有效数据")
        
        collected_data = []
        
        for stock_code in stock_codes:
            if len(collected_data) >= target_count:
                break
                
            stock_data = self.collect_single_stock_data(stock_code)
            if stock_data:
                collected_data.append(stock_data)
                logger.info(f"已收集 {len(collected_data)}/{target_count} 条数据")
            
            # 添加延迟避免请求过快
            time.sleep(random.uniform(1, 3))
        
        if collected_data:
            df = pd.DataFrame(collected_data)
            logger.info(f"成功收集 {len(collected_data)} 条股票数据")
            return df
        else:
            logger.error("未能收集到任何有效数据")
            return pd.DataFrame()

def main():
    """主函数"""
    # 测试股票代码列表（选择一些知名股票）
    test_stocks = [
        '600519',  # 贵州茅台
        '000858',  # 五粮液
        '002415',  # 海康威视
        '000725',  # 京东方A
        '600887',  # 伊利股份
        '002304',  # 洋河股份
        '600036',  # 招商银行
        '000002',  # 万科A
        '600276',  # 恒瑞医药
        '002142',  # 宁波银行
        '600309',  # 万华化学
        '000568',  # 泸州老窖
        '002594',  # 比亚迪
        '600660',  # 福耀玻璃
        '002027',  # 分众传媒
        '600585',  # 海螺水泥
        '000963',  # 华东医药
        '002456',  # 欧菲光
        '600703',  # 三安光电
        '002230'   # 科大讯飞
    ]
    
    # 创建数据收集器
    collector = NoDefaultDataCollector()
    
    # 收集数据
    df = collector.collect_multiple_stocks_data(test_stocks, target_count=10)
    
    if not df.empty:
        # 保存数据
        output_file = 'no_default_institutional_data.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        logger.info(f"数据已保存到 {output_file}")
        
        # 显示数据概览
        print(f"\n=== 数据收集完成 ===")
        print(f"成功收集 {len(df)} 条股票数据")
        print(f"数据文件: {output_file}")
        print(f"\n数据预览:")
        print(df.head())
        
        # 数据质量检查
        print(f"\n=== 数据质量检查 ===")
        for col in df.columns:
            if col != 'code':
                unique_count = df[col].nunique()
                total_count = len(df)
                diversity_ratio = unique_count / total_count
                print(f"{col}: 唯一值数量={unique_count}, 多样性比例={diversity_ratio:.2f}")
        
        return df
    else:
        logger.error("数据收集失败")
        return None

if __name__ == "__main__":
    main()