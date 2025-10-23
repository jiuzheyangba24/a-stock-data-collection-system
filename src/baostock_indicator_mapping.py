#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
BaoStock指标映射测试
测试当前估算的指标能否直接在BaoStock中找到
"""

import baostock as bs
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import json

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BaoStockIndicatorMapper:
    """BaoStock指标映射器"""
    
    def __init__(self):
        self.current_indicators = {
            'Age企业年龄': '企业上市年龄',
            'LnTA资产规模': '总资产的自然对数',
            'LnTI收入规模': '营业收入的自然对数', 
            'Lev资产负债率': '资产负债率',
            'Soe企业产权属性': '国有企业属性',
            'CashFlow自由现金流': '自由现金流',
            'First第一大股东比例': '第一大股东持股比例',
            'Roa盈利能力': '资产收益率',
            'DigiInno数字技术创新': '数字技术创新指标',
            'Growth成长性': '成长性指标',
            'Indratio独立董事占比': '独立董事占比'
        }
        
        # BaoStock可用的数据接口
        self.baostock_apis = {
            'basic_info': 'query_stock_basic',  # 基本信息
            'profit': 'query_profit_data',      # 利润表
            'balance': 'query_balance_data',    # 资产负债表
            'cash_flow': 'query_cash_flow_data', # 现金流量表
            'dupont': 'query_dupont_data',      # 杜邦指数
            'performance': 'query_performance_express_report', # 业绩快报
            'forecast': 'query_forecast_report', # 业绩预告
            'dividend': 'query_dividend_data',   # 分红送股
            'history': 'query_history_k_data_plus' # 历史K线
        }
    
    def connect_baostock(self):
        """连接BaoStock"""
        logger.info("连接BaoStock...")
        lg = bs.login()
        if lg.error_code != '0':
            logger.error(f"❌ BaoStock登录失败: {lg.error_msg}")
            return False
        logger.info("✅ BaoStock连接成功")
        return True
    
    def disconnect_baostock(self):
        """断开BaoStock连接"""
        bs.logout()
        logger.info("🔌 BaoStock连接已断开")
    
    def test_basic_info_fields(self, stock_code='sz.000001'):
        """测试基本信息字段"""
        logger.info(f"📊 测试基本信息字段 - {stock_code}")
        
        try:
            rs = bs.query_stock_basic(code=stock_code)
            if rs.error_code != '0':
                logger.error(f"❌ 基本信息查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 基本信息字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                if 'ipoDate' in df.columns:
                    relevant_fields['Age企业年龄'] = f"可通过ipoDate计算: {df['ipoDate'].iloc[0] if not df.empty else 'N/A'}"
                if 'type' in df.columns:
                    relevant_fields['Soe企业产权属性'] = f"可能通过type判断: {df['type'].iloc[0] if not df.empty else 'N/A'}"
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 基本信息测试异常: {str(e)}")
        
        return {}
    
    def test_profit_fields(self, stock_code='sz.000001', year='2022', quarter='4'):
        """测试利润表字段"""
        logger.info(f"📈 测试利润表字段 - {stock_code} {year}Q{quarter}")
        
        try:
            rs = bs.query_profit_data(code=stock_code, year=year, quarter=quarter)
            if rs.error_code != '0':
                logger.error(f"❌ 利润表查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 利润表字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                
                # 收入相关
                revenue_fields = ['totalOperatingRevenue', 'operatingRevenue', 'revenue']
                for field in revenue_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['LnTI收入规模'] = f"可通过{field}计算: {value}"
                        break
                
                # 净利润相关
                profit_fields = ['netProfit', 'netProfitAfterTax']
                for field in profit_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['Roa盈利能力'] = f"可通过{field}计算ROA: {value}"
                        break
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 利润表测试异常: {str(e)}")
        
        return {}
    
    def test_balance_fields(self, stock_code='sz.000001', year='2022', quarter='4'):
        """测试资产负债表字段"""
        logger.info(f"🏦 测试资产负债表字段 - {stock_code} {year}Q{quarter}")
        
        try:
            rs = bs.query_balance_data(code=stock_code, year=year, quarter=quarter)
            if rs.error_code != '0':
                logger.error(f"❌ 资产负债表查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 资产负债表字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                
                # 总资产
                asset_fields = ['totalAssets', 'totalCurrentAssets', 'assets']
                for field in asset_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['LnTA资产规模'] = f"可通过{field}计算: {value}"
                        break
                
                # 负债
                liability_fields = ['totalLiabilities', 'totalCurrentLiabilities', 'liabilities']
                for field in liability_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['Lev资产负债率'] = f"可通过{field}计算: {value}"
                        break
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 资产负债表测试异常: {str(e)}")
        
        return {}
    
    def test_cash_flow_fields(self, stock_code='sz.000001', year='2022', quarter='4'):
        """测试现金流量表字段"""
        logger.info(f"💰 测试现金流量表字段 - {stock_code} {year}Q{quarter}")
        
        try:
            rs = bs.query_cash_flow_data(code=stock_code, year=year, quarter=quarter)
            if rs.error_code != '0':
                logger.error(f"❌ 现金流量表查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 现金流量表字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                
                # 现金流相关
                cash_fields = ['operatingCashFlow', 'netOperatingCashFlow', 'freeCashFlow', 'cashFlow']
                for field in cash_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['CashFlow自由现金流'] = f"可通过{field}获取: {value}"
                        break
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 现金流量表测试异常: {str(e)}")
        
        return {}
    
    def test_dupont_fields(self, stock_code='sz.000001', year='2022', quarter='4'):
        """测试杜邦指数字段"""
        logger.info(f"📊 测试杜邦指数字段 - {stock_code} {year}Q{quarter}")
        
        try:
            rs = bs.query_dupont_data(code=stock_code, year=year, quarter=quarter)
            if rs.error_code != '0':
                logger.error(f"❌ 杜邦指数查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 杜邦指数字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                
                # ROA相关
                roa_fields = ['roa', 'returnOnAssets', 'assetTurnover']
                for field in roa_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['Roa盈利能力'] = f"直接获取{field}: {value}"
                        break
                
                # 成长性相关
                growth_fields = ['dupontRoe', 'roe', 'returnOnEquity']
                for field in growth_fields:
                    if field in df.columns:
                        value = df[field].iloc[0] if not df.empty else 'N/A'
                        relevant_fields['Growth成长性'] = f"可通过{field}计算: {value}"
                        break
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 杜邦指数测试异常: {str(e)}")
        
        return {}
    
    def test_history_fields(self, stock_code='sz.000001', start_date='2022-01-01', end_date='2022-12-31'):
        """测试历史K线字段"""
        logger.info(f"📈 测试历史K线字段 - {stock_code}")
        
        try:
            rs = bs.query_history_k_data_plus(
                stock_code, 
                "date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus,pctChg,peTTM,pbMRQ,psTTM,pcfNcfTTM",
                start_date=start_date, 
                end_date=end_date,
                frequency="d", 
                adjustflag="3"
            )
            
            if rs.error_code != '0':
                logger.error(f"❌ 历史K线查询失败: {rs.error_msg}")
                return {}
            
            data = []
            while (rs.error_code == '0') & rs.next():
                data.append(rs.get_row_data())
            
            if data:
                df = pd.DataFrame(data, columns=rs.fields)
                logger.info(f"✅ 历史K线字段: {list(df.columns)}")
                
                # 检查相关字段
                relevant_fields = {}
                
                # PE相关（成长性）
                if 'peTTM' in df.columns:
                    pe_values = df['peTTM'].dropna()
                    if not pe_values.empty:
                        avg_pe = pe_values.astype(float).mean()
                        relevant_fields['Growth成长性'] = f"可通过peTTM计算: 平均PE={avg_pe:.2f}"
                
                # PB相关（资产规模）
                if 'pbMRQ' in df.columns:
                    pb_values = df['pbMRQ'].dropna()
                    if not pb_values.empty:
                        avg_pb = pb_values.astype(float).mean()
                        relevant_fields['LnTA资产规模'] = f"可通过pbMRQ辅助计算: 平均PB={avg_pb:.2f}"
                
                return relevant_fields
            
        except Exception as e:
            logger.error(f"❌ 历史K线测试异常: {str(e)}")
        
        return {}
    
    def generate_mapping_report(self):
        """生成指标映射报告"""
        logger.info("🚀 开始BaoStock指标映射测试")
        
        if not self.connect_baostock():
            return
        
        try:
            # 测试多个股票
            test_stocks = ['sz.000001', 'sz.300950', 'sz.301323']
            all_mappings = {}
            
            for stock in test_stocks:
                logger.info(f"\n📋 测试股票: {stock}")
                stock_mappings = {}
                
                # 测试各个数据源
                stock_mappings.update(self.test_basic_info_fields(stock))
                stock_mappings.update(self.test_profit_fields(stock))
                stock_mappings.update(self.test_balance_fields(stock))
                stock_mappings.update(self.test_cash_flow_fields(stock))
                stock_mappings.update(self.test_dupont_fields(stock))
                stock_mappings.update(self.test_history_fields(stock))
                
                all_mappings[stock] = stock_mappings
            
            # 汇总结果
            self.summarize_mappings(all_mappings)
            
        finally:
            self.disconnect_baostock()
    
    def summarize_mappings(self, all_mappings):
        """汇总映射结果"""
        logger.info("\n📊 BaoStock指标映射汇总报告")
        logger.info("=" * 60)
        
        # 统计每个指标的可获取性
        indicator_availability = {}
        
        for indicator in self.current_indicators:
            available_count = 0
            sources = []
            
            for stock, mappings in all_mappings.items():
                if indicator in mappings:
                    available_count += 1
                    sources.append(mappings[indicator])
            
            indicator_availability[indicator] = {
                'available_stocks': available_count,
                'total_stocks': len(all_mappings),
                'availability_rate': (available_count / len(all_mappings)) * 100,
                'sources': list(set(sources))
            }
        
        # 生成报告
        report_lines = []
        report_lines.append("# BaoStock指标映射报告")
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        logger.info("🎯 指标可获取性分析:")
        report_lines.append("## 指标可获取性分析")
        report_lines.append("")
        
        for indicator, info in indicator_availability.items():
            rate = info['availability_rate']
            status = "✅ 直接可获取" if rate >= 80 else "⚠️ 部分可获取" if rate >= 30 else "❌ 难以获取"
            
            logger.info(f"   {indicator}: {rate:.0f}% {status}")
            
            report_lines.append(f"### {indicator}")
            report_lines.append(f"- **可获取率**: {rate:.0f}%")
            report_lines.append(f"- **状态**: {status}")
            report_lines.append(f"- **描述**: {self.current_indicators[indicator]}")
            
            if info['sources']:
                report_lines.append("- **BaoStock来源**:")
                for source in info['sources']:
                    report_lines.append(f"  - {source}")
            else:
                report_lines.append("- **BaoStock来源**: 暂未找到直接对应字段")
            
            report_lines.append("")
        
        # 详细映射信息
        report_lines.append("## 详细映射信息")
        report_lines.append("")
        
        for stock, mappings in all_mappings.items():
            report_lines.append(f"### 股票 {stock}")
            if mappings:
                for indicator, source in mappings.items():
                    report_lines.append(f"- **{indicator}**: {source}")
            else:
                report_lines.append("- 未找到可映射的指标")
            report_lines.append("")
        
        # 建议
        report_lines.append("## 实施建议")
        report_lines.append("")
        
        high_availability = [k for k, v in indicator_availability.items() if v['availability_rate'] >= 80]
        medium_availability = [k for k, v in indicator_availability.items() if 30 <= v['availability_rate'] < 80]
        low_availability = [k for k, v in indicator_availability.items() if v['availability_rate'] < 30]
        
        if high_availability:
            report_lines.append("### 🎯 优先替换指标（直接可获取）")
            for indicator in high_availability:
                report_lines.append(f"- {indicator}")
            report_lines.append("")
        
        if medium_availability:
            report_lines.append("### ⚠️ 需要计算的指标（部分可获取）")
            for indicator in medium_availability:
                report_lines.append(f"- {indicator}")
            report_lines.append("")
        
        if low_availability:
            report_lines.append("### ❌ 保持估算的指标（难以获取）")
            for indicator in low_availability:
                report_lines.append(f"- {indicator}")
            report_lines.append("")
        
        # 保存报告
        report_file = 'baostock_indicator_mapping_report.md'
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        logger.info(f"\n✅ 详细报告已保存到: {report_file}")
        
        # 保存JSON格式的映射数据
        json_file = 'baostock_indicator_mapping.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump({
                'indicator_availability': indicator_availability,
                'detailed_mappings': all_mappings,
                'generation_time': datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📊 映射数据已保存到: {json_file}")

def main():
    """主函数"""
    mapper = BaoStockIndicatorMapper()
    mapper.generate_mapping_report()

if __name__ == "__main__":
    main()