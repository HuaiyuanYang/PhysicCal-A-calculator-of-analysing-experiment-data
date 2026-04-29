"""
使用 MathJax 将 LaTeX 公式渲染为 SVG 图片
"""
import os
import sys
import subprocess
import tempfile
import re

# 获取 MathJax 路径
def get_mathjax_path():
    """获取 MathJax 的 tex-svg.js 路径"""
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "Mathjax", "es5", "tex-svg.js")

def latex_to_svg(latex_code, output_path, mathjax_path=None):
    """
    使用 Node.js + MathJax 将 LaTeX 渲染为 SVG 文件
    
    参数:
        latex_code: LaTeX 公式代码（不含 $$）
        output_path: 输出 SVG 文件路径
        mathjax_path: MathJax 的 tex-svg.js 路径
    """
    if mathjax_path is None:
        mathjax_path = get_mathjax_path()
    
    if not os.path.exists(mathjax_path):
        print(f"[Warning] MathJax 未找到: {mathjax_path}")
        return False
    
    # 创建临时 HTML 文件
    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script>
window.MathJax = {{
    tex: {{ inlineMath: [['$', '$']] }},
    svg: {{ fontCache: 'none', scale: 2.0 }},
    options: {{ enableMenu: false }}
}};
</script>
<script type="text/javascript" id="MathJax-script" async src="{mathjax_path}"></script>
<script>
MathJax.startup.promise.then(function() {{
    var html = MathJax.tex2svg('{latex_code}', {{display: true}});
    var svg = html.querySelector('svg');
    var serializer = new XMLSerializer();
    var svg_str = serializer.serializeToString(svg);
    console.log('SVG_CONTENT_START');
    console.log(svg_str);
    console.log('SVG_CONTENT_END');
}});
</script>
</head>
<body>
$${latex_code}$$
</body>
</html>"""
    
    # 写入临时文件
    tmp_dir = tempfile.mkdtemp()
    html_path = os.path.join(tmp_dir, "render.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    # 使用 Node.js 渲染
    try:
        result = subprocess.run(
            ["node", "-e", f"""
const fs = require('fs');
const path = require('path');
const html = fs.readFileSync('{html_path}', 'utf8');

// 使用 puppeteer 或简单的 jsdom 渲染
// 这里我们使用一个更简单的方法：直接调用 MathJax
const mathjax = require('{mathjax_path}');
"""],
            capture_output=True,
            text=True,
            timeout=30
        )
        print(result.stdout)
        print(result.stderr)
    except Exception as e:
        print(f"[Error] Node.js 渲染失败: {e}")
    
    return False

# 更简单的方法：使用 Python 的 svgmath 或直接生成 SVG
# 由于 MathJax 需要浏览器环境，我们改用另一种方法

def latex_to_svg_simple(latex_code, output_path):
    """
    使用 matplotlib 的 mathtext 渲染 LaTeX 为 SVG
    这是更简单可靠的方法
    """
    try:
        import matplotlib.pyplot as plt
        from matplotlib import mathtext
        
        fig, ax = plt.subplots(figsize=(0.01, 0.01))
        ax.text(0, 0, f"${latex_code}$", fontsize=20, ha='center', va='center')
        ax.set_xlim(-1, 1)
        ax.set_ylim(-1, 1)
        ax.axis('off')
        fig.savefig(output_path, format='svg', bbox_inches='tight', pad_inches=0.1)
        plt.close(fig)
        return True
    except ImportError:
        print("[Warning] matplotlib 未安装，无法渲染 LaTeX")
        return False
    except Exception as e:
        print(f"[Error] LaTeX 渲染失败: {e}")
        return False

if __name__ == "__main__":
    # 测试
    test_latex = r"\frac{4 \pi R^{3}}{3}"
    output = "test_formula.svg"
    success = latex_to_svg_simple(test_latex, output)
    if success:
        print(f"SVG 已生成: {output}")
        print(f"文件大小: {os.path.getsize(output)} bytes")
