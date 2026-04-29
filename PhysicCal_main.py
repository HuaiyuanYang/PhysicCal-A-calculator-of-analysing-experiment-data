import sys
import sympy
import math
import os
import traceback

from PyQt5.QtCore import QUrl, Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QDialog, QFormLayout, QVBoxLayout,
    QHBoxLayout, QGridLayout, QLabel, QLineEdit, QPushButton, QGroupBox,
    QScrollArea, QAction, QDialogButtonBox, QWidget, QFrame, QSizePolicy,
    QMessageBox, QTextEdit
)

# PDF 生成 - 使用 Playwright 将 HTML 转为 PDF
PLAYWRIGHT_AVAILABLE = False
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


# 修改后：确保无论在哪里运行命令，都能精准找到同目录下的资源
def get_resource_path(relative_path):
    """获取资源的绝对路径"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 打包后的临时目录
        base_path = sys._MEIPASS
    else:
        # 核心修改：使用代码文件(__file__)所在的目录，而不是当前运行目录
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(base_path, relative_path)


# ========== 有效数字处理工具函数（模块级别，避免重复定义） ==========

def _get_kth_significant_digit(n: float, k: int) -> int:
    """获取浮点数n的第k位有效数字"""
    n_abs = abs(n)
    sci_str = f"{n_abs:.{k + 10}e}"
    sci_parts = sci_str.split('e')
    mantissa = sci_parts[0].replace('.', '')
    if len(mantissa) >= k:
        return int(mantissa[k - 1])
    return 0


def _round_up_to_k_significant_digits(n: float, k: int) -> str:
    """只进位不舍位，保留k位有效数字"""
    if n == 0:
        return f"{0:.{k - 1}f}"

    sign = 1 if n >= 0 else -1
    n_abs = abs(n)
    magnitude = math.floor(math.log10(n_abs))

    factor = 10 ** (k - magnitude - 1)

    # 使用 sign 处理负数：math.ceil 对负数会向0方向取整，不符合"只进位"语义
    # 所以统一用绝对值计算，最后恢复符号
    rounded_abs = math.ceil(n_abs * factor) / factor
    rounded_value = sign * rounded_abs

    if rounded_value >= 10 ** (k - 1):
        return str(int(rounded_value))
    else:
        decimal_places = max(0, k - magnitude - 1)
        return f"{rounded_value:.{decimal_places}f}"


def _custom_round(number: float, decimal_places: int) -> float:
    """四舍六入五凑偶的舍入规则"""
    multiplier = 10 ** decimal_places
    scaled_number = number * multiplier

    integer_part = int(scaled_number)
    fractional_part = scaled_number - integer_part

    round_digit = int(fractional_part * 10)

    if round_digit > 5:
        integer_part += 1
    elif round_digit == 5:
        if integer_part % 2 != 0:
            integer_part += 1

    return integer_part / multiplier


def _get_decimal_places_count(n: float) -> int:
    """获取数字的小数点后位数"""
    n_str = str(n)
    if '.' in n_str:
        return len(n_str.split('.')[1])
    return 0


def _round_to_same_decimal_places(a: float, b: float) -> str:
    """根据a的小数位数，对b进行四舍六入五凑偶舍入"""
    decimal_places = _get_decimal_places_count(a)
    rounded_b = _custom_round(b, decimal_places)
    if decimal_places > 0:
        return f"{rounded_b:.{decimal_places}f}"
    else:
        return str(int(rounded_b))


def getRes(v, n):
    """
    返回 "v±res" 格式的字符串，其中 res 根据有效数字规则修约，
    v 与 res 保留相同的小数位数。
    """
    first_digit = _get_kth_significant_digit(n, 1)
    res_str = _round_up_to_k_significant_digits(n, 1) if first_digit >= 4 else _round_up_to_k_significant_digits(n, 2)
    v_str = _round_to_same_decimal_places(float(res_str), v)
    return f"{v_str}±{res_str}"


def uncertainty_calculation(fx, x, variable_data, B_data):
    """
    不确定度计算函数
    """
    my_listX = []
    Sum = 0
    s = []
    c = []
    init = list(variable_data.keys())
    var_results = []

    # 1. 计算 A 类不确定度
    for var_name, data_list in variable_data.items():
        number_of_data = len(data_list)

        if number_of_data == 1:
            mean_value = float(data_list[0])
            deltaA = 0.0
            s.append(mean_value)
            my_listX.append(deltaA)
            var_results.append((mean_value, deltaA))
            continue

        # t 分布因子表
        tpdn_table = {2: 8.98, 3: 2.48, 4: 1.59, 5: 1.24,
                      6: 1.05, 7: 0.93, 8: 0.84, 9: 0.77, 10: 0.72}
        tpdn = tpdn_table.get(number_of_data, 0.7)

        mean_value = sum(data_list) / len(data_list)
        s.append(mean_value)

        residuals = [(val - mean_value) ** 2 for val in data_list]
        summary = sum(residuals)
        bse = (summary / (number_of_data - 1)) ** 0.5

        deltaA = bse * tpdn
        my_listX.append(deltaA)
        var_results.append((mean_value, deltaA))

    # 2. 合成不确定度
    for j in range(x):
        b_val = float(B_data[init[j]])
        Delta = math.sqrt(my_listX[j] ** 2 + b_val ** 2)
        c.append(float(Delta))

    # 3. 偏导数传递
    symbols = [sympy.symbols(var_name) for var_name in init]
    fx_sympy = sympy.sympify(fx)
    f_lambdified = sympy.lambdify(symbols, fx_sympy)

    finalResult = float(f_lambdified(*s))

    BiasVar = []
    bias_values = []

    for i in range(x):
        BiasVar.append(sympy.diff(fx_sympy, symbols[i]))

    for k in range(x):
        bias_value_func = sympy.lambdify(symbols, BiasVar[k])
        result = float(bias_value_func(*s))
        bias_values.append(result)
        Sum += (result * c[k]) ** 2

    finalUncertainty = float(math.sqrt(Sum))

    return (finalResult, finalUncertainty, var_results, BiasVar, symbols, s, c, bias_values)



class DataSettingDialog(QDialog):
    def __init__(self, parent=None):
        super(DataSettingDialog, self).__init__(parent)

        self.setWindowTitle("数据设置")
        self.setFixedSize(600, 300)

        # 创建表单布局用于数据输入
        layout = QFormLayout(self)

        # 输入函数
        self.function_input = QLineEdit(self)
        self.function_input.textChanged.connect(self.auto_fill_variables)
        layout.addRow("输入函数：", self.function_input)

        # 输入变量数（自动填充）
        self.variable_count_input = QLineEdit(self)
        layout.addRow("输入变量数：", self.variable_count_input)

        # 输入变量名（自动填充）
        self.variable_names_input = QLineEdit(self)
        layout.addRow("输入变量名称：", self.variable_names_input)

        # 输入变量对应的数据量
        self.data_counts_input = QLineEdit(self)
        layout.addRow("依次输入变量的数据量：", self.data_counts_input)

        # 添加按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


    def auto_fill_variables(self):
        """自动填充变量数量和名称"""
        expression = self.function_input.text().strip()

        if not expression:
            return

        try:
            expr = sympy.sympify(expression)
            if hasattr(expr, 'free_symbols'):
                variables = [str(symbol) for symbol in expr.free_symbols if symbol != sympy.pi and symbol != sympy.E]
                self.variable_count_input.setText(str(len(variables)))
                self.variable_names_input.setText(','.join(variables))
        except (sympy.SympifyError, TypeError, AttributeError, ValueError):
            pass
        except Exception:
            pass

    def validate_and_accept(self):
        """校验输入框内容并决定是否接受输入"""
        function_text = self.function_input.text().strip()

        if "=" in function_text:
            self.show_error_message("函数输入无效，不能包含 '=' 号")
            return

        try:
            variable_count = int(self.variable_count_input.text().strip())
            if variable_count <= 0:
                self.show_error_message("变量数量必须是一个正整数")
                return
        except ValueError:
            self.show_error_message("变量数量必须是一个有效的整数")
            return

        variable_names = self.variable_names_input.text().strip()
        if not variable_names:
            self.show_error_message("变量名称不能为空，请输入有效的变量名称")
            return

        data_counts = self.data_counts_input.text().strip()
        try:
            data_count_list = list(map(int, data_counts.split(',')))
            if len(data_count_list) != variable_count:
                self.show_error_message("变量数据量的数量与变量数不匹配")
                return
        except ValueError:
            self.show_error_message("变量数据量必须是用逗号分隔的整数列表")
            return

        self.accept()

    def show_error_message(self, message):
        """显示错误提示框"""
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("输入错误")
        msg.setText(message)
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()

    def get_data(self):
        """返回用户输入的数据"""
        return {
            "function": self.function_input.text(),
            "variable_count": int(self.variable_count_input.text()),
            "variable_names": self.variable_names_input.text().split(','),
            "data_counts": list(map(int, self.data_counts_input.text().split(',')))
        }


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于我们")
        self.setFixedSize(650, 700)

        self.language = "中文"

        layout = QVBoxLayout()

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)

        self.about_text = QTextEdit(self)
        self.about_text.setHtml(self.get_about_text(self.language))
        self.about_text.setReadOnly(True)

        self.content_layout.addWidget(self.about_text)

        scroll_area.setWidget(self.content_widget)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok, self)
        buttons.accepted.connect(self.accept)

        self.switch_language_button = QPushButton("English", self)
        self.switch_language_button.clicked.connect(self.switch_language)

        layout.addWidget(scroll_area)
        layout.addWidget(self.switch_language_button)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def switch_language(self):
        """切换语言"""
        if self.language == "中文":
            self.language = "英文"
            self.about_text.setHtml(self.get_about_text("英文"))
            self.switch_language_button.setText("切换中文")
        else:
            self.language = "中文"
            self.about_text.setHtml(self.get_about_text("中文"))
            self.switch_language_button.setText("English")

    def get_about_text(self, language):
        """获取关于我们的文本，根据语言展示"""
        if language == "中文":
            about_message = """
            <h2 align="center">欢迎使用本物理实验数据处理计算器！</h2>
            <hr>
            <p><b>开发者信息：</b><br>
            • 本计算器由北京工业大学2023级应用物理学本科生杨怀远独立开发。</p>
            <p><b>知识产权保护：</b><br>
            • 本软件及其所有组件受中华人民共和国相应法律法规保护。未经明确授权，不得复制、分发、修改或以其他方式利用本软件的任何部分。</p>
            <p><b>隐私政策：</b><br>
            • 我们重视用户隐私。使用本软件时，我们不会收集或分享您的个人信息。</p>
            <p><b>联系我们：</b><br>
            • 如遇任何问题或有建议，请通过电子邮箱 <a href="mailto:chasingstars2027@163.com">chasingstars2027@163.com</a> 联系我们。我们乐于听取您的反馈！</p>
            <p><b>版权所有：</b><br>
            • © 2023-2024 杨怀远。保留所有权利。</p>
            """
        else:
            about_message = """
            <h2 align="center">Welcome to this physics experiment data processing calculator!</h2>
            <hr>
            <p><b>Developer information:</b><br>
            • This calculator is jointly solely developed by Yang Huaiyuan, undergraduates of Beijing University of Technology (BJUT) in 2023.</p>
            <p><b>Intellectual property protection:</b><br>
            • The software and all its components are protected by the relevant laws and regulations of the People's Republic of China. Without express authorization, you may not reproduce, distribute, modify, or otherwise exploit any portion of the Software.</p>
            <p><b>Privacy policy:</b><br>
            • We value user privacy. When using the software, we will not collect or share your personal information.</p>
            <p><b>Contact us:</b><br>
            • For any questions or comments, please contact us at <a href="mailto:chasingstars2027@163.com">chasingstars2027@163.com</a>. We love to hear your feedback!</p>
            <p><b>All rights reserved:</b><br>
            • © 2023-2024 Yang Huaiyuan. All rights reserved.</p>
            """
        return about_message


class DocumentationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("使用说明")
        self.setFixedSize(650, 700)

        layout = QVBoxLayout()

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)

        documentation_text = QTextEdit(self)
        documentation_text.setHtml(self.get_documentation_text())
        documentation_text.setReadOnly(True)

        content_layout.addWidget(documentation_text)
        scroll_area.setWidget(content_widget)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok, self)
        buttons.accepted.connect(self.accept)

        layout.addWidget(scroll_area)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def get_documentation_text(self):
        """Returns the HTML content for the documentation."""
        return """
        <h2 align="center">物理实验数据计算器使用说明</h2>
        <hr>
        <p><b>公式的改写：</b><br>
        例如，圆环的体积计算公式书面书写形式为
        <span style="font-family: 'Times New Roman', Times, serif; font-size: 12px;">
          V=<span style="border-top: 1px solid #000; padding: 2px 5px;">π(D<sub>2</sub><sup>2</sup>-D<sub>1</sub><sup>2</sup>)*H</span>/4
        </span>
        。改写为计算机处理的形式应为 
        V=(pi/4)*(D2**2-D1**2)*H/4，其中pi为π。
        <p><b>变量声明：</b><br>
        在"输入变量数"栏声明变量个数，然后在"输入变量名称"栏声明各变量名，例如 D2, D1, H。在"依次输入变量的数据量"栏输入数据组数，例如 6,6,6。
        </p>
        <p><b>使用方法：</b><br>
        预设完成后，将原始数据输入文本框，点击"计算"进行计算。计算结果将显示在主页面右侧。</p>
        """


class UncertaintyCalculator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        # 设置全局字体大小
        app_font = QFont("Arial", 12)
        QApplication.setFont(app_font)

        # 设置主窗口
        self.setWindowTitle("物理实验数据处理计算器")
        self.setGeometry(150, 150, 1200, 800)

        # 创建菜单栏
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("菜单")
        about_menu = menu_bar.addMenu("关于")

        # 添加数据设置动作
        data_setting_action = QAction("数据设置", self)
        data_setting_action.triggered.connect(self.open_data_settings)
        file_menu.addAction(data_setting_action)

        # 添加清空数据动作
        clear_data_action = QAction("清空数据", self)
        clear_data_action.triggered.connect(self.clear_data)
        file_menu.addAction(clear_data_action)

        # 添加关于动作
        about_action = QAction("关于我们", self)
        about_action.triggered.connect(self.show_about_dialog)
        about_menu.addAction(about_action)

        documentation_action = QAction("说明文档", self)
        documentation_action.triggered.connect(self.show_documentation_dialog)
        about_menu.addAction(documentation_action)

        # 主布局
        main_layout = QHBoxLayout()

        # 左侧布局
        left_layout = QVBoxLayout()

        # 创建滚动区域，防止输入框溢出
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.data_widget = QWidget()
        self.scroll_layout = QVBoxLayout(self.data_widget)

        self.scroll_area.setWidget(self.data_widget)

        # 表格框架（变量输入）
        self.table_layout = QGridLayout()
        self.table_layout.setContentsMargins(15, 20, 20, 20)
        self.table_layout.setSpacing(10)

        # 添加左侧表格的分组框
        group_box = QGroupBox("变量输入")
        group_box.setLayout(self.table_layout)
        group_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.scroll_layout.addWidget(group_box)
        self.scroll_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        left_layout.addWidget(self.scroll_area)

        # 添加"计算"按钮
        self.calculate_button = QPushButton("计算")
        self.calculate_button.clicked.connect(self.calculate)
        left_layout.addWidget(self.calculate_button)

        # 右侧显示结果
        self.result_frame = QFrame(self)
        self.result_frame.setFrameShape(QFrame.StyledPanel)
        self.result_layout = QVBoxLayout(self.result_frame)

        # 结果板块 1 - 最终结果和总不确定度
        final_result_group_box = QGroupBox("最终结果和总不确定度")
        self.final_result_label = QLabel("", self.result_frame)
        self.final_result_label.setAlignment(Qt.AlignCenter)
        final_result_group_box.setLayout(QVBoxLayout())
        final_result_group_box.layout().addWidget(self.final_result_label)

        # 结果板块 2 - 每个变量的真值和不确定度
        variable_result_group_box = QGroupBox("每个变量的真值和不确定度")
        self.variable_result_scroll = QScrollArea(self)
        self.variable_result_scroll.setWidgetResizable(True)
        self.variable_result_scroll.setStyleSheet("border: none;")
        self.variable_result_widget = QWidget()
        self.variable_result_layout = QVBoxLayout(self.variable_result_widget)
        self.variable_result_scroll.setWidget(self.variable_result_widget)

        variable_result_group_box.setLayout(QVBoxLayout())
        variable_result_group_box.layout().addWidget(self.variable_result_scroll)

        # 结果板块 3 - 计算结果
        formula_group_box = QGroupBox("计算结果")
        self.status_label = QLabel("等待计算...", self)
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("font-size: 24px; font-weight: bold; color: gray;")

        formula_layout = QVBoxLayout()
        formula_layout.addWidget(self.status_label)
        formula_group_box.setLayout(formula_layout)

        self.result_layout.addWidget(final_result_group_box)
        self.result_layout.addWidget(variable_result_group_box)
        self.result_layout.addWidget(formula_group_box)

        main_layout.addLayout(left_layout, 2)
        main_layout.addWidget(self.result_frame, 1)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        # 初始化存储数据
        self.data_entries = []
        self.delta_entries = []
        self.function = None
        self.variable_count = 0
        self.variable_names = []
        self.data_counts = []

    def show_about_dialog(self):
        about_dialog = AboutDialog(self)
        about_dialog.exec_()

    def show_documentation_dialog(self):
        documentation_dialog = DocumentationDialog(self)
        documentation_dialog.exec_()

    def open_data_settings(self):
        dialog = DataSettingDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            self.function = data['function']
            self.variable_count = data['variable_count']
            self.variable_names = data['variable_names']
            self.data_counts = data['data_counts']
            self.setup_table()

    def setup_table(self):
        for i in reversed(range(self.table_layout.count())):
            widget = self.table_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        self.data_entries = []
        self.delta_entries = []

        function_label = QLabel(f"函数：{self.function}", self)
        function_label.setStyleSheet("font-weight: bold; font-size: 20px;")
        self.table_layout.addWidget(function_label, 0, 0, 1, 6)

        empty_row = QLabel("")
        self.table_layout.addWidget(empty_row, 1, 0)

        input_width = 75
        row = 2

        for idx, var_name in enumerate(self.variable_names):
            var_label = QLabel(f"变量 {var_name}", self)
            var_label.setStyleSheet("font-weight: bold; font-size: 18px;")
            self.table_layout.addWidget(var_label, row, 0)

            col = 1
            for i in range(self.data_counts[idx]):
                param_label = QLabel(f"{i + 1}", self)
                param_label.setAlignment(Qt.AlignRight)
                self.table_layout.addWidget(param_label, row, col)
                col += 1
                data_entry = QLineEdit(self)
                data_entry.setFixedWidth(input_width)
                self.table_layout.addWidget(data_entry, row, col)
                self.data_entries.append(data_entry)
                col += 1
                if col == 13:
                    col = 1
                    row += 1

            row += 1
            delta_label = QLabel(f"ΔB", self)
            delta_label.setAlignment(Qt.AlignRight)
            self.table_layout.addWidget(delta_label, row, 1)

            delta_entry = QLineEdit(self)
            delta_entry.setFixedWidth(input_width)
            self.table_layout.addWidget(delta_entry, row, 2)
            self.delta_entries.append(delta_entry)

            row += 1

    def calculate(self):
        try:
            variable_data = {}
            B_data = {}
            entry_index = 0

            for i, var_name in enumerate(self.variable_names):
                data_count = self.data_counts[i]
                data_entries = []
                for j in range(data_count):
                    text_value = self.data_entries[entry_index + j].text().strip()
                    if not self.is_valid_number(text_value):
                        self.show_error_message(f"变量 {var_name} 的第 {j + 1} 个输入无效")
                        return
                    data_entries.append(float(text_value))
                entry_index += data_count
                variable_data[var_name] = data_entries

                delta_b_text = self.delta_entries[i].text().strip()
                if not self.is_valid_number(delta_b_text):
                    self.show_error_message(f"变量 {var_name} 的 ΔB 输入无效")
                    return
                B_data[var_name] = float(delta_b_text)

            (result, uncertainty, var_results, BiasVar, symbols, s_means, c_uncertainties, bias_values) = \
                uncertainty_calculation(self.function, self.variable_count, variable_data, B_data)

            try:
                result = float(result)
                uncertainty = float(uncertainty)
            except Exception as e:
                print(f"[Warning] 类型转换失败: {e}")
                pass

            v_u = getRes(result, uncertainty)

            if result != 0:
                u_percent = format(uncertainty / abs(result) * 100, ".2f")
            else:
                u_percent = "NaN"

            self.final_result_label.setText(f"真值: {result}\n总不确定度: {uncertainty}\n最终结果: {v_u}\n相对不确定度: {u_percent}%")

            self.variable_result_layout.setAlignment(Qt.AlignTop)
            for i in reversed(range(self.variable_result_layout.count())):
                widget = self.variable_result_layout.itemAt(i).widget()
                if widget is not None: widget.deleteLater()

            for i, (mean_value, deltaA_only) in enumerate(var_results):
                combined_uncertainty = float(c_uncertainties[i])
                var_name = self.variable_names[i]
                u_v_value = getRes(mean_value, combined_uncertainty)

                var_label = QLabel(f"<html>变量 <i>{var_name}</i></html>")
                var_label.setStyleSheet("font-weight: bold; font-size: 18px;")

                mean_label = QLabel(f"<html><span style='font-family: Times New Roman; font-size: 14pt'><i>{var_name}&#772;</i> = {mean_value}</span></html>")
                uncertainty_label = QLabel(f"<html><span style='font-family: Times New Roman; font-size: 14pt'>&Delta;<sub><i>{var_name}</i></sub> = {combined_uncertainty}</span></html>")
                u_v_label = QLabel(f"<html><span style='font-family: Times New Roman; font-size: 14pt'><i>{var_name}</i> = {u_v_value}</span></html>")

                self.variable_result_layout.addWidget(var_label)
                self.variable_result_layout.addWidget(mean_label)
                self.variable_result_layout.addWidget(uncertainty_label)
                self.variable_result_layout.addWidget(u_v_label)
                self.variable_result_layout.addWidget(QLabel(""))

            # 生成 HTML 报告（内部临时文件，用于 PDF 转换）
            formula_html = self.build_formula_html(
                self.function, self.variable_names, BiasVar, s_means, c_uncertainties, bias_values, uncertainty
            )

            if getattr(sys, 'frozen', False):
                base_dir = os.path.dirname(sys.executable)
            else:
                base_dir = os.path.dirname(os.path.abspath(__file__))

            # 只输出 PDF 报告，HTML 作为临时文件
            pdf_path = os.path.join(base_dir, "Report.pdf")
            html_file_path = os.path.join(base_dir, "Report.html")

            try:
                # 先保存临时 HTML 文件
                with open(html_file_path, "w", encoding="utf-8") as f:
                    f.write(formula_html)
                
                # 通过 HTML 生成 PDF
                self.build_pdf_report(pdf_path, html_file_path)
                
                # 删除临时 HTML 文件
                if os.path.exists(html_file_path):
                    os.remove(html_file_path)
                
                print(f"[Debug] PDF 报告已保存至: {pdf_path}")
                self.status_label.setText("成功")
                self.status_label.setStyleSheet("font-size: 30px; font-weight: bold; color: green;")
            except Exception as e:
                print(f"[Error] 生成 PDF 报告失败: {e}")
                traceback.print_exc()
                self.status_label.setText("失败")
                self.status_label.setStyleSheet("font-size: 30px; font-weight: bold; color: red;")

        except Exception as e:
            traceback.print_exc()
            self.final_result_label.setText(f"计算失败: {str(e)}")

    def build_formula_html(self, fx, variable_names, BiasVar, s_means, c_uncertainties, bias_values, finalUncertainty):
        js_path = get_resource_path(os.path.join("Mathjax", "es5", "tex-svg.js"))
        script_url = QUrl.fromLocalFile(js_path).toString()

        fx_sympy = sympy.sympify(fx)
        fx_latex = sympy.latex(fx_sympy)

        derivs_parts = []
        for i, var in enumerate(variable_names):
            latex_val = sympy.latex(BiasVar[i])
            derivs_parts.append(f"$$ \\frac{{\\partial f}}{{\\partial {var}}} = {latex_val} $$")
        derivs_html = "".join(derivs_parts)

        values_parts = []
        for i, var in enumerate(variable_names):
            values_parts.append(f"$$ \\left.\\frac{{\\partial f}}{{\\partial {var}}}\\right|_{{\\bar{{x}}}} = {bias_values[i]:.5g} $$")
        values_html = "".join(values_parts)

        uncert_parts = []
        for i, var in enumerate(variable_names):
            uncert_parts.append(f"$$ \\Delta_{{{var}}} = {c_uncertainties[i]:.5g} $$")
        uncert_html = "".join(uncert_parts)

        final_calc_parts = [f"({bias_values[k]:.5g} \\times {c_uncertainties[k]:.5g})^2" for k in range(len(variable_names))]
        final_calculation_str = " + ".join(final_calc_parts)

        specific_formula_parts = []
        for i, var in enumerate(variable_names):
            d_latex = sympy.latex(BiasVar[i])
            part = f"\\left( ({d_latex}) \\cdot \\Delta_{{{var}}} \\right)^2"
            specific_formula_parts.append(part)
        specific_formula_str = " + ".join(specific_formula_parts)
        full_specific_formula = f"\\Delta = \\sqrt{{ {specific_formula_str} }}"

        html_template = r"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8" />
        <script>
        window.MathJax = {
            tex: { inlineMath: [['$', '$'], ['\\(', '\\)']] },
            svg: { fontCache: 'global', scale: 1.0 },
            options: { enableMenu: false }
        };
        </script>
        <script type="text/javascript" id="MathJax-script" async
          src="__SCRIPT_URL__">
        </script>
        <style>
            body { font-family: Arial, sans-serif; padding: 20px; color: #333; }
            h3, h4 { margin-top: 15px; margin-bottom: 10px; border-bottom: 1px solid #eee; padding-bottom: 5px; }
        </style>
        </head>
        <body>
            <h3>不确定度传递公式推导</h3>
            <p><b>原函数：</b></p>
            $$ f = __FX_LATEX__ $$
            <p><b>合成不确定度通式：</b></p>
            $$ \Delta = \sqrt{ \sum_i \left( \frac{\partial f}{\partial x_i} \Delta_{x_i} \right)^2 } $$
            <p><b>具体代入公式：</b></p>
            $$ __SPECIFIC_FORMULA__ $$
            <h4>1. 各变量的偏导数：</h4>
            __DERIVS_HTML__
            <h4>2. 代入均值后的偏导数值：</h4>
            __VALUES_HTML__
            <h4>3. 各变量的合成不确定度：</h4>
            __UNCERT_HTML__
            <h4>4. 最终合成不确定度：</h4>
            $$ \Delta = \sqrt{ __FINAL_CALC_STR__ } = __FINAL_UNCERTAINTY__ $$
        </body>
        </html>
        """

        html = html_template.replace("__SCRIPT_URL__", script_url)
        html = html.replace("__FX_LATEX__", fx_latex)
        html = html.replace("__SPECIFIC_FORMULA__", full_specific_formula)
        html = html.replace("__DERIVS_HTML__", derivs_html)
        html = html.replace("__VALUES_HTML__", values_html)
        html = html.replace("__UNCERT_HTML__", uncert_html)
        html = html.replace("__FINAL_CALC_STR__", final_calculation_str)
        html = html.replace("__FINAL_UNCERTAINTY__", f"{finalUncertainty:.5g}")

        return html

    def build_pdf_report(self, pdf_path, html_file_path):
        """
        使用 Playwright 将 HTML 文件转换为 PDF。
        保留 HTML 中的所有 MathJax 公式渲染效果。
        """
        if not PLAYWRIGHT_AVAILABLE:
            print("[Warning] playwright 未安装，请执行: pip install playwright")
            return

        if not os.path.exists(html_file_path):
            print(f"[Warning] HTML 报告文件不存在: {html_file_path}")
            return

        # 将 HTML 文件路径转换为绝对 file:// URI
        html_uri = QUrl.fromLocalFile(html_file_path).toString()

        try:
            with sync_playwright() as p:
                # 使用系统已安装的 Edge 浏览器，无需下载额外浏览器
                browser = p.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page()
                
                # 打开 HTML 文件
                page.goto(html_uri, wait_until="networkidle")
                
                # 等待 MathJax 渲染完成
                page.wait_for_function(
                    "() => typeof MathJax !== 'undefined' && MathJax.startup && MathJax.startup.pagePromise",
                    timeout=30000
                )
                page.wait_for_function(
                    "() => MathJax.startup.pagePromise.then(() => true)",
                    timeout=30000
                )
                
                # 额外等待确保所有 SVG 渲染完成
                page.wait_for_timeout(2000)
                
                # 生成 PDF
                page.pdf(
                    path=pdf_path,
                    format="A4",
                    print_background=True,
                    margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"}
                )
                
                browser.close()
                print(f"[Debug] PDF 报告已通过 Playwright 生成: {pdf_path}")
                
        except Exception as e:
            print(f"[Error] Playwright PDF 生成失败: {e}")
            traceback.print_exc()

    def is_valid_number(self, value):
        """检查输入是否为有效数字"""
        try:
            float(value)
            return True
        except ValueError:
            return False

    def show_error_message(self, message):
        """显示错误提示框"""
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("输入错误")
        msg.setText(message)
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()

    def clear_data(self):
        """清空数据，恢复到初始状态"""
        for entry in self.data_entries + self.delta_entries:
            entry.clear()

        for i in reversed(range(self.variable_result_layout.count())):
            widget = self.variable_result_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        self.final_result_label.setText("")

        for i in reversed(range(self.table_layout.count())):
            widget = self.table_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        if hasattr(self, "formula_view"):
            self.formula_view.setHtml("")

        self.data_entries = []
        self.delta_entries = []

        if self.function is not None:
            self.setup_table()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = UncertaintyCalculator()
    window.show()
    sys.exit(app.exec_())
