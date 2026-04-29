# 物理实验数据处理计算器 (PhysicCal)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15-green)](https://www.riverbankcomputing.com/software/pyqt/)
[![Playwright](https://img.shields.io/badge/Playwright-1.50-red)](https://playwright.dev/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

> **PhysicCal** 是一款基于 Python + PyQt5 的物理实验数据处理与不确定度分析工具。  
> 输入测量公式与原始数据，自动进行 A 类/B 类不确定度评定、合成不确定度传递，并生成专业的 PDF 分析报告。

---

## 🚀 功能特性

- ✅ **智能解析函数**：自动识别函数中的变量，支持 `pi`（π）、指数、三角函数等
- ✅ **自动数据验证**：校验输入数据的有效性与格式
- ✅ **A 类不确定度**：基于 t 分布因子法计算 A 类不确定度
- ✅ **B 类不确定度**：用户手动输入 B 类不确定度分量
- ✅ **合成不确定度**：自动按误差传递公式计算合成不确定度
- ✅ **有效数字修约**：实现「四舍六入五凑偶」修约规则，2 位有效数字显示
- ✅ **PDF 报告输出**：通过 Playwright + Microsoft Edge 引擎，生成包含 MathJax 渲染公式的高质量矢量 PDF 报告
- ✅ **多语言支持**：软件界面中文，"关于"页面支持中英文切换

---

## 📸 界面预览

![主界面截图](screenshots/main_window.png)
*（应用主界面 — 左侧输入数据，右侧实时显示计算结果与 PDF 生成状态）*

---

## 📦 安装与使用

### 方式一：下载预编译可执行文件（推荐）

1. 前往 [Releases](https://github.com/yhy20/PhysicCal/releases) 页面
2. 下载 `PhysicCal_v3.exe`
3. 双击运行（需保证系统已安装 **Microsoft Edge** 浏览器）

> ⚠️ **系统要求**：Windows 10/11，Edge 浏览器（Windows 默认自带）

### 方式二：从源码运行

```bash
# 1. 克隆仓库
git clone https://github.com/yhy20/PhysicCal.git
cd PhysicCal

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 安装 Playwright 浏览器引擎（可选）
# 程序默认使用系统已安装的 Microsoft Edge，无需额外下载浏览器
# 如需手动安装 Chromium，可执行：
# playwright install chromium

# 4. 运行程序
python PhysicCal_main.py
```

### 方式三：自行打包为 EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --add-data "Mathjax;Mathjax" --distpath dist --name PhysicCal_v3 PhysicCal_main.py
```

---

## 🧑‍🔬 使用指南

### 1. 数据设置

点击菜单栏 **「菜单 → 数据设置」**，输入：
- **函数表达式**：如 `(pi/4)*(D2**2-D1**2)*H`
- 系统将自动解析变量名与数量
- **各变量数据量**：用逗号分隔，如 `6,6,6`

### 2. 数据输入

系统自动生成数据输入表格，依次填写：
- 每个变量的测量值（多组数据）
- 每个变量的 **ΔB（B 类不确定度）**

### 3. 计算结果

点击 **「计算」** 按钮，系统将：
- 计算各变量均值与 A 类不确定度
- 合成各变量的总不确定度
- 按误差传递公式计算最终结果
- 生成 `Report.pdf` 格式分析报告（含公式推导全过程）

---

## 📂 项目结构

```
PhysicCal/
├── PhysicCal_main.py          # 主程序入口
├── render_latex.py            # LaTeX 渲染工具（辅助）
├── check_fonts.py             # 字体检测工具（辅助）
├── debug_test.py              # 调试测试脚本
├── Mathjax/es5/               # MathJax 数学公式渲染引擎 (v5)
├── dist/
│   ├── PhysicCal_v2.exe       # 旧版（使用 wkhtmltopdf）
│   └── PhysicCal_v3.exe       # 新版（使用 Playwright + Edge）
├── README.md                  # 项目说明文档（本文件）
├── LICENSE                    # 开源许可证
├── .gitignore                 # Git 忽略规则
├── requirements.txt           # Python 依赖清单
└── screenshots/               # 截图（待补充）
```

---

## ⚙️ 技术栈

| 技术 | 用途 |
|------|------|
| **Python 3.10** | 编程语言 |
| **PyQt5** | GUI 图形界面 |
| **SymPy** | 符号数学计算（公式推导、求偏导） |
| **MathJax v5** | 浏览器端 LaTeX 公式渲染 |
| **Playwright** | 浏览器自动化 → PDF 矢量报告生成 |
| **Microsoft Edge** | 网页渲染引擎（无需下载额外浏览器） |
| **PyInstaller** | 打包为 Windows 可执行文件 |

---

## 📜 许可协议

本项目采用 **MIT License** 开源许可。详见 [LICENSE](LICENSE) 文件。

---

## 📬 联系我们

- **开发者**：杨怀远（北京工业大学 应用物理学 2023 级）
- **邮箱**：[chasingstars2027@163.com](mailto:chasingstars2027@163.com)
- **GitHub Issues**：[提交问题或建议](https://github.com/yhy20/PhysicCal/issues)

---

> ⭐ 如果这个项目对你有帮助，欢迎点个 Star 支持！
