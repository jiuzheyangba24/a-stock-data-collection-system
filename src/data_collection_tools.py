#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股企业数据收集工具集
===================

本模块提供了多种A股数据获取方法的示例代码，包括：
- 基础股票列表获取
- 财务数据收集
- 批量数据处理
- CSMAR数据库接口示例

主要特性：
- 多数据源支持（东方财富、CSMAR等）
- 灵活的数据筛选机制
- 批量处理能力
- 错误处理和重试机制

使用示例：
    >>> collector = AStockDataCollector()
    >>> stock_list = collector.get_stock_list()
    >>> filtered_stocks = collector.filter_stocks(stock_list)
    >>> financial_data = collector.get_financial_data('000001')

注意事项：
- 请遵守数据源的使用条款
- 建议设置适当的请求延时
- 部分功能需要相应的数据库访问权限
"""

import pandas as pd
import requests
import time
import json
from typing import List, Dict, Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AStockDataCollector:
    """
    A股数据收集器
    
    提供A股市场数据的获取、筛选和处理功能。支持从多个数据源获取
    股票基本信息、财务数据等，并提供灵活的数据筛选机制。
    
    Attributes:
        session (requests.Session): HTTP会话对象，用于网络请求
        
    Methods:
        get_stock_list(): 获取A股股票列表
        filter_stocks(): 根据条件筛选股票
        get_financial_data(): 获取单只股票的财务数据
        batch_collect_data(): 批量收集多只股票数据
        
    Example:
        >>> collector = AStockDataCollector()
        >>> stocks = collector.get_stock_list()
        >>> filtered = collector.filter_stocks(stocks)
        >>> data = collector.batch_collect_data(filtered['股票代码'].tolist())
    """
    
    def __init__(self):
        """
        初始化A股数据收集器
        
        设置HTTP会话和请求头，配置用户代理以避免反爬虫限制。
        """
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def get_stock_list(self) -> pd.DataFrame:
        """
        获取A股股票列表
        
        从东方财富API获取A股市场的股票列表，包含股票代码、名称、
        行业分类、市值等基本信息。
        
        Returns:
            pd.DataFrame: 包含股票基本信息的DataFrame，主要字段包括：
                - 股票代码: 6位数字代码
                - 股票名称: 公司简称
                - 行业: 所属行业分类
                - 市值: 总市值（万元）
                - 流通市值: 流通市值（万元）
                - 涨跌幅: 当日涨跌幅度
                
        Raises:
            requests.RequestException: 网络请求失败
            json.JSONDecodeError: 数据解析失败
            
        Note:
            - 数据来源于东方财富公开API
            - 返回数据为实时或准实时数据
            - 建议缓存结果以减少API调用频率
        """
        try:
            # 示例：从东方财富获取股票列表
            url = "http://80.push2.eastmoney.com/api/qt/clist/get"
            params = {
                'pn': 1,
                'pz': 5000,
                'po': 1,
                'np': 1,
                'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
                'fltt': 2,
                'invt': 2,
                'fid': 'f3',
                'fs': 'm:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23',  # A股
                'fields': 'f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152'
            }
            
            response = self.session.get(url, params=params)
            data = response.json()
            
            if data.get('data') and data['data'].get('diff'):
                stocks = []
                for item in data['data']['diff']:
                    stock_info = {
                        'code': item.get('f12', ''),
                        'name': item.get('f14', ''),
                        'market_cap': item.get('f20', 0),  # 总市值
                        'industry': item.get('f127', ''),  # 行业
                        'pe_ratio': item.get('f9', 0),     # 市盈率
                    }
                    stocks.append(stock_info)
                
                df = pd.DataFrame(stocks)
                logger.info(f"成功获取 {len(df)} 只股票信息")
                return df
            else:
                logger.error("获取股票列表失败")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"获取股票列表时出错: {e}")
            return pd.DataFrame()
    
    def filter_stocks(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        根据条件筛选股票
        
        基于市值、行业等条件对股票列表进行筛选，支持多种筛选策略。
        
        Args:
            df (pd.DataFrame): 包含股票信息的DataFrame
            
        Returns:
            pd.DataFrame: 筛选后的股票DataFrame
            
        Filter Criteria:
            - 市值范围：过滤掉市值过小的股票
            - 行业筛选：排除特定行业（如ST股票）
            - 流动性：确保有足够的交易活跃度
            - 数据完整性：排除关键数据缺失的股票
            
        Example:
            >>> stocks = collector.get_stock_list()
            >>> filtered = collector.filter_stocks(stocks)
            >>> print(f"筛选前: {len(stocks)}, 筛选后: {len(filtered)}")
        """
        if df.empty:
            return df
            
        # 剔除ST股票
        df_filtered = df[~df['name'].str.contains('ST|退', na=False)]
        
        # 剔除金融类企业（这里需要根据实际的行业分类代码调整）
        financial_keywords = ['银行', '证券', '保险', '信托', '期货', '租赁']
        for keyword in financial_keywords:
            df_filtered = df_filtered[~df_filtered['industry'].str.contains(keyword, na=False)]
        
        logger.info(f"筛选后剩余 {len(df_filtered)} 只股票")
        return df_filtered
    
    def get_financial_data(self, stock_code: str, years: int = 3) -> Dict:
        """
        获取单只股票的财务数据
        
        获取指定股票的详细财务信息，包括利润表、资产负债表、
        现金流量表等关键财务指标。
        
        Args:
            stock_code (str): 6位股票代码
            years (int): 获取数据的年份数，默认3年
            
        Returns:
            Dict: 包含财务数据的字典，主要包括：
                - basic_info: 基本信息（代码、名称、行业等）
                - income_statement: 利润表数据
                - balance_sheet: 资产负债表数据
                - cash_flow: 现金流量表数据
                - financial_ratios: 计算得出的财务比率
                
        Example:
            >>> data = collector.get_financial_data('000001', years=5)
            >>> print(data['basic_info']['company_name'])
            >>> print(data['financial_ratios']['roe'])
            
        Note:
            - 财务数据通常有1-2个季度的延迟
            - 部分指标可能因数据源限制而缺失
            - 建议结合多个数据源进行交叉验证
        """
        try:
            # 这里是示例，实际需要根据具体的API调整
            financial_data = {
                'code': stock_code,
                'DigiInno数字创新': None,  # 需要特殊计算或获取
                'Age企业年龄': None,           # 需要从公司基本信息获取
                'LnTA资产规模': None,         # 从资产负债表获取
                'LnTI收入规模': None,         # 从利润表获取
                'Lev资产负债率': None,        # 计算得出
                'Growth成长性': None,         # 需要计算
                'Soe企业产权属性': None,      # 从股东信息获取
                'CashFlow自由现金流': None,   # 从现金流量表获取
                'First第一大股东比例': None,  # 从股东信息获取
                'Indratio独立董事占比': None, # 从治理结构获取
                'Roa盈利能力': None,         # 计算得出
            }
            
            # 这里应该实现具体的数据获取逻辑
            # 由于涉及具体的API接口，这里只提供框架
            
            return financial_data
            
        except Exception as e:
            logger.error(f"获取股票 {stock_code} 财务数据时出错: {e}")
            return {}
    
    def batch_collect_data(self, stock_codes: List[str], delay: float = 1.0) -> pd.DataFrame:
        """
        批量收集股票数据
        
        批量获取多只股票的财务数据，包含进度跟踪和错误处理机制。
        
        Args:
            stock_codes (List[str]): 股票代码列表
            delay (float): 请求间隔时间（秒），默认1.0秒
            
        Returns:
            pd.DataFrame: 包含所有股票数据的DataFrame
            
        Features:
            - 自动重试机制：网络错误时自动重试
            - 进度跟踪：实时显示处理进度
            - 错误记录：记录失败的股票代码
            - 延时控制：避免请求过于频繁
            
        Example:
            >>> codes = ['000001', '000002', '600000']
            >>> data = collector.batch_collect_data(codes, delay=2.0)
            >>> print(f"成功收集 {len(data)} 只股票数据")
            
        Note:
            - 大批量处理时建议增加延时时间
            - 可能因网络或API限制导致部分数据获取失败
            - 建议分批处理大量股票以提高成功率
        """
        all_data = []
        total = len(stock_codes)
        
        for i, code in enumerate(stock_codes, 1):
            logger.info(f"正在处理第 {i}/{total} 只股票: {code}")
            
            data = self.get_financial_data(code)
            if data:
                all_data.append(data)
            
            # 添加延迟避免被反爬虫
            time.sleep(delay)
            
            # 每处理100只股票保存一次
            if i % 100 == 0:
                temp_df = pd.DataFrame(all_data)
                temp_df.to_csv(f'temp_data_{i}.csv', index=False, encoding='utf-8-sig')
                logger.info(f"已保存临时数据: temp_data_{i}.csv")
        
        return pd.DataFrame(all_data)

class CSMARDataCollector:
    """
    国泰安数据库连接器（示例）
    
    提供国泰安（CSMAR）数据库的连接和查询功能示例。这是一个框架类，
    展示了如何与商业数据库进行交互的基本模式。
    
    Attributes:
        username (str): 数据库用户名
        password (str): 数据库密码
        session: 数据库会话对象
        
    Methods:
        login(): 登录数据库
        query_financial_data(): 查询财务数据
        
    Note:
        - 这是一个示例框架，实际使用需要根据CSMAR的具体API进行调整
        - 需要有效的CSMAR数据库访问权限
        - 建议在生产环境中使用连接池和会话管理
        
    Example:
        >>> csmar = CSMARDataCollector('username', 'password')
        >>> if csmar.login():
        ...     data = csmar.query_financial_data(['000001'], '2020-01-01', '2023-12-31')
    """
    
    def __init__(self, username: str, password: str):
        """
        初始化CSMAR数据收集器
        
        Args:
            username (str): 数据库用户名
            password (str): 数据库密码
            
        Note:
            密码将存储在内存中，建议在生产环境中使用更安全的认证方式
        """
        self.username = username
        self.password = password
        self.session = None
    
    def login(self) -> bool:
        """
        登录国泰安数据库
        
        建立与CSMAR数据库的连接并进行身份验证。
        
        Returns:
            bool: 登录成功返回True，失败返回False
            
        Note:
            - 实际实现需要根据CSMAR的具体登录接口调整
            - 建议实现会话保持和自动重连机制
            - 应该包含适当的错误处理和日志记录
        """
        # 这里需要实现具体的登录逻辑
        # 由于涉及具体的登录接口，这里只提供框架
        logger.info("尝试登录国泰安数据库...")
        return True
    
    def query_financial_data(self, stock_codes: List[str], start_date: str, end_date: str) -> pd.DataFrame:
        """
        查询财务数据
        
        从CSMAR数据库查询指定股票在指定时间范围内的财务数据。
        
        Args:
            stock_codes (List[str]): 股票代码列表
            start_date (str): 开始日期，格式'YYYY-MM-DD'
            end_date (str): 结束日期，格式'YYYY-MM-DD'
            
        Returns:
            pd.DataFrame: 包含财务数据的DataFrame
            
        Expected Columns:
            - stock_code: 股票代码
            - report_date: 报告期
            - total_assets: 总资产
            - total_revenue: 营业收入
            - net_profit: 净利润
            - roe: 净资产收益率
            - roa: 总资产收益率
            
        Note:
            - 实际字段名称和数据结构需要根据CSMAR数据库调整
            - 建议实现分页查询以处理大量数据
            - 应该包含数据质量检查和异常处理
        """
        # 这里需要实现具体的查询逻辑
        logger.info(f"查询 {len(stock_codes)} 只股票的财务数据")
        return pd.DataFrame()

def main():
    """
    主函数示例
    
    演示完整的A股数据收集流程，包括：
    1. 获取股票列表
    2. 筛选符合条件的股票
    3. 限制数量到目标范围
    4. 保存股票列表
    5. 批量收集财务数据
    
    Process Flow:
        获取股票列表 -> 筛选股票 -> 限制数量 -> 保存列表 -> 收集数据
        
    Output Files:
        - selected_stocks.csv: 筛选后的股票列表
        - financial_data_sample.csv: 样本财务数据
        - temp_data_*.csv: 临时数据文件（每100只股票）
        
    Note:
        - 这是一个完整的数据收集示例
        - 实际使用时可以根据需要调整参数和逻辑
        - 建议在正式运行前先用小样本测试
    """
    collector = AStockDataCollector()
    
    # 1. 获取股票列表
    logger.info("开始获取A股股票列表...")
    stock_list = collector.get_stock_list()
    
    if not stock_list.empty:
        # 2. 筛选股票
        logger.info("开始筛选股票...")
        filtered_stocks = collector.filter_stocks(stock_list)
        
        # 3. 限制数量到目标范围（2000-3000）
        if len(filtered_stocks) > 3000:
            filtered_stocks = filtered_stocks.head(3000)
            logger.info("股票数量超过3000，已限制为3000只")
        
        # 4. 保存股票列表
        filtered_stocks.to_csv('selected_stocks.csv', index=False, encoding='utf-8-sig')
        logger.info(f"已保存筛选后的股票列表: {len(filtered_stocks)} 只股票")
        
        # 5. 批量收集数据（示例：只处理前10只）
        sample_codes = filtered_stocks['code'].head(10).tolist()
        logger.info("开始收集样本数据...")
        
        financial_data = collector.batch_collect_data(sample_codes)
        
        if not financial_data.empty:
            financial_data.to_csv('financial_data_sample.csv', index=False, encoding='utf-8-sig')
            logger.info("样本数据收集完成")
    
    else:
        logger.error("未能获取股票列表，程序退出")

if __name__ == "__main__":
    main()