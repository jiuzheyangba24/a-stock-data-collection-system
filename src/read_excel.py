import pandas as pd
import os

# 读取Excel文件
file_path = "data_requirements_10.14.xlsx"

try:
    # 读取Excel文件的所有工作表
    excel_file = pd.ExcelFile(file_path)
    print(f"工作表名称: {excel_file.sheet_names}")
    
    # 读取第一个工作表
    df = pd.read_excel(file_path, sheet_name=0)
    
    print(f"\n数据形状: {df.shape}")
    print(f"列名: {list(df.columns)}")
    print("\n前10行数据:")
    print(df.head(10))
    
    print("\n数据类型:")
    print(df.dtypes)
    
    print("\n数据概览:")
    print(df.describe())
    
    # 检查是否有缺失值
    print("\n缺失值统计:")
    print(df.isnull().sum())
    
except Exception as e:
    print(f"读取文件时出错: {e}")