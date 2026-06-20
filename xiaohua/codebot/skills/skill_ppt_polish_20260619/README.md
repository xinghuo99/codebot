# PPT 润色 Skill

## 概述

本 Skill 用于对 PowerPoint 演示文稿进行批量润色，支持统一字体、配色方案、标题样式、表格美化、添加页码和结束页等功能。

## 使用规范

### 适用场景

- 批量统一多个 PPT 的字体和样式
- 快速应用预设配色方案
- 为 PPT 添加统一的页码和结束页
- 美化 PPT 中的表格

### 不适用场景

- 不支持 `.ppt` 格式的旧版 PowerPoint 文件
- 不支持对 SmartArt 图形进行润色
- 不支持图表数据内容的修改

## 使用步骤

### Step 1: 准备输入文件

将所有待处理的 PPT 文件（`.pptx`）放置在同一个目录下。

### Step 2: 选择配色方案

本 Skill 内置 4 种预设配色方案：

| 方案 | 风格 | 适用场合 |
|------|------|----------|
| `professional` | 深蓝专业风 | 商务汇报、项目提案 |
| `modern` | 现代简约风 | 产品发布、技术分享 |
| `warm` | 暖色活力风 | 创意展示、团队介绍 |
| `cool` | 冷色科技风 | 数据分析、技术方案 |

### Step 3: 配置并执行

```python
from ppt_polish_skill import PPTPolishProcessor

processor = PPTPolishProcessor(
    input_dir="./input",
    output_dir="./output"
)

result = processor.apply_polish(
    font_name="微软雅黑",
    color_scheme="professional",
    add_slide_numbers=True,
    add_thank_you_slide=True,
    unify_title_style=True
)

print(processor.get_summary())
```

### Step 4: 检查输出

润色后的 PPT 文件保存在 `output_dir` 中，文件名保持不变。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | - | 输入 PPT 文件目录 |
| `output_dir` | string | 是 | - | 输出目录 |
| `font_name` | string | 否 | `微软雅黑` | 统一字体名称 |
| `color_scheme` | string | 否 | `professional` | 配色方案：professional / modern / warm / cool |
| `add_slide_numbers` | boolean | 否 | `true` | 是否添加页码 |
| `add_thank_you_slide` | boolean | 否 | `true` | 是否添加结束页 |
| `unify_title_style` | boolean | 否 | `true` | 是否统一标题样式 |

## 输出

```json
{
  "results": [
    {
      "file": "presentation.pptx",
      "status": "success",
      "slides_processed": 15,
      "changes": ["font_unified", "colors_applied", "page_numbers_added"]
    }
  ],
  "summary": {
    "total_files": 5,
    "success_count": 5,
    "fail_count": 0,
    "total_slides": 75
  }
}
```

## 约束与限制

1. **文件格式**：仅支持 `.pptx` 格式，不支持 `.ppt` 格式
2. **字体要求**：指定的字体名必须在系统中已安装，否则会回退到默认字体
3. **SmartArt**：SmartArt 图形的样式不会自动修改
4. **图表**：图表数据内容不会修改，仅调整外观样式
5. **母版**：不会修改幻灯片母版，仅修改当前幻灯片
6. **文件覆盖**：输出目录中同名文件会被覆盖
7. **图片**：不会修改图片内容，仅调整图片大小和位置

## 依赖

- Python >= 3.9
- python-pptx >= 0.6.21

安装依赖：
```bash
pip install python-pptx>=0.6.21
```

## 使用示例

### 示例1: 商务汇报风格

```python
processor = PPTPolishProcessor("./slides", "./output")
result = processor.apply_polish(
    font_name="微软雅黑",
    color_scheme="professional",
    add_slide_numbers=True,
    add_thank_you_slide=True
)
```

### 示例2: 创意展示风格

```python
processor = PPTPolishProcessor("./slides", "./output")
result = processor.apply_polish(
    font_name="黑体",
    color_scheme="warm",
    add_slide_numbers=True,
    add_thank_you_slide=False
)
```

### 示例3: 仅美化表格

```python
processor = PPTPolishProcessor("./slides", "./output")
result = processor.beautify_tables()
# 仅处理所有幻灯片中的表格样式
```