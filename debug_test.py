"""
测试脚本：验证 PhysicCal_main.py 的计算和 PDF 生成功能
"""
import sys
import os
import math
import sympy

# 确保能导入当前目录的模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fpdf import FPDF
from fpdf.enums import XPos, YPos

# 导入计算函数
from PhysicCal_main import uncertainty_calculation, getRes

print("=" * 60)
print("测试 1: 计算功能测试")
print("=" * 60)

# 测试数据：球体体积 V = (4/3)*pi*R^3
fx = "4/3*pi*R**3"
variable_names = ["R"]
variable_data = {"R": [2.005, 2.008, 2.003, 2.006, 2.004, 2.007]}
B_data = {"R": 0.002}

result, uncertainty, var_results, BiasVar, symbols, s_means, c_uncertainties, bias_values = \
    uncertainty_calculation(fx, 1, variable_data, B_data)

v_u = getRes(result, uncertainty)
u_percent = format(uncertainty / abs(result) * 100, ".2f")

print(f"函数: f = {fx}")
print(f"变量: {variable_names}")
print(f"测量数据: {variable_data['R']}")
print(f"B类不确定度: {B_data['R']}")
print()
print(f"真值: {result}")
print(f"不确定度: {uncertainty}")
print(f"最终结果: {v_u}")
print(f"相对不确定度: {u_percent}%")
print()

print("=" * 60)
print("测试 2: PDF 报告生成测试")
print("=" * 60)

# 检查中文字体
font_path = "C:/Windows/Fonts/simhei.ttf"
if not os.path.exists(font_path):
    font_path = "C:/Windows/Fonts/STXIHEI.TTF"
if not os.path.exists(font_path):
    print("[警告] 未找到中文字体，PDF 中文可能无法正常显示")
    font_path = None
else:
    print(f"[信息] 使用字体: {font_path}")

# 生成 PDF
pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=20)

# ===== 封面页 =====
pdf.add_page()
if font_path:
    pdf.add_font("zh", "", font_path)
    pdf.set_font("zh", "", 24)
else:
    pdf.set_font("Arial", "B", 24)
pdf.cell(0, 20, "物理实验不确定度分析报告", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
pdf.ln(10)

if font_path:
    pdf.set_font("zh", "", 14)
else:
    pdf.set_font("Arial", "", 14)

import datetime
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
pdf.cell(0, 10, f"函数表达式: f = {fx}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.cell(0, 10, f"变量: {', '.join(variable_names)}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.cell(0, 10, f"生成时间: {now_str}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

# ===== 第2页：原始数据 =====
pdf.add_page()
if font_path:
    pdf.set_font("zh", "", 18)
else:
    pdf.set_font("Arial", "B", 18)
pdf.cell(0, 15, "一、原始数据", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(5)

if font_path:
    pdf.set_font("zh", "", 12)
else:
    pdf.set_font("Arial", "", 12)

for var_name in variable_names:
    pdf.cell(0, 8, f"变量 {var_name}:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    data_str = ", ".join([f"{d:.4f}" for d in variable_data[var_name]])
    pdf.cell(0, 8, f"  测量数据: {data_str}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 8, f"  B类不确定度 ΔB = {B_data[var_name]}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

# ===== 第3页：A类不确定度计算 =====
pdf.add_page()
if font_path:
    pdf.set_font("zh", "", 18)
else:
    pdf.set_font("Arial", "B", 18)
pdf.cell(0, 15, "二、A类不确定度计算", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(5)

if font_path:
    pdf.set_font("zh", "", 12)
else:
    pdf.set_font("Arial", "", 12)

for i, var_name in enumerate(variable_names):
    mean_val, deltaA = var_results[i]
    n = len(variable_data[var_name])
    pdf.cell(0, 8, f"变量 {var_name}:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 8, f"  测量次数 n = {n}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 8, f"  算术平均值 x̄ = {mean_val:.6f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if n > 1:
        residuals = [(v - mean_val) ** 2 for v in variable_data[var_name]]
        std_dev = math.sqrt(sum(residuals) / (n - 1))
        pdf.cell(0, 8, f"  标准偏差 s(x) = {std_dev:.6f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.cell(0, 8, f"  A类不确定度 ΔA = {deltaA:.6f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    else:
        pdf.cell(0, 8, "  仅1次测量，A类不确定度 ΔA = 0", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

# ===== 第4页：最终结果 =====
pdf.add_page()
if font_path:
    pdf.set_font("zh", "", 18)
else:
    pdf.set_font("Arial", "B", 18)
pdf.cell(0, 15, "三、最终结果", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(10)

if font_path:
    pdf.set_font("zh", "", 14)
else:
    pdf.set_font("Arial", "", 14)

pdf.cell(0, 10, f"函数真值: f = {result:.6f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.cell(0, 10, f"合成不确定度: Δ = {uncertainty:.6f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(5)

if font_path:
    pdf.set_font("zh", "", 16)
else:
    pdf.set_font("Arial", "B", 16)
pdf.cell(0, 12, f"最终结果: {v_u}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.cell(0, 12, f"相对不确定度: {u_percent}%", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

# 保存 PDF
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_report.pdf")
pdf.output(output_path)
print(f"\nPDF 报告已生成: {output_path}")
print(f"文件大小: {os.path.getsize(output_path)} 字节")
print()

print("=" * 60)
print("测试 3: 验证 PhysicCal_main.py 中的 build_pdf_report 方法")
print("=" * 60)

# 模拟调用 build_pdf_report
from PhysicCal_main import UncertaintyCalculator

# 创建 QApplication 实例（PyQt5 需要）
from PyQt5.QtWidgets import QApplication
app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

calc = UncertaintyCalculator()
try:
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_report_via_method.pdf")
    calc.build_pdf_report(
        pdf_path, fx, variable_names, variable_data, B_data,
        var_results, BiasVar, symbols, s_means, c_uncertainties, bias_values,
        result, uncertainty, v_u, u_percent
    )
    print(f"通过 build_pdf_report 方法生成的 PDF: {pdf_path}")
    print(f"文件大小: {os.path.getsize(pdf_path)} 字节")
    print("PDF 生成成功！")
except Exception as e:
    print(f"PDF 生成失败: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 60)
print("所有测试完成！")
print("=" * 60)
