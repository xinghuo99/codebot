# Word 文档批量添加页眉 Skill

## 概述

本 Skill 用于为 Word 文档（`.docx`）批量添加自定义页眉，支持自定义页眉文本、字体、大小、对齐方式，并可选择添加页码。

## 使用规范

### 适用场景

- 为多个 Word 文档统一添加公司名称页眉
- 为文档添加章节标题页眉
- 为正式文档添加带页码的页眉
- 批量处理项目文档的页眉统一

### 不适用场景

- 不支持 `.doc` 格式的旧版 Word 文件
- 不支持页脚修改（本 Skill 仅处理页眉）
- 不支持奇偶页不同的页眉设置

## 使用步骤

### Step 1: 准备输入文件

将所有待处理的 Word 文档（`.docx`）放置在同一个目录下，支持子文件夹递归处理。

### Step 2: 配置页眉参数

```python
from word_header_skill import WordHeaderProcessor

processor = WordHeaderProcessor(
    input_dir="./input",
    output_dir="./output"
)
```

### Step 3: 执行添加页眉

```python
result = processor.add_header(
    header_text="XX公司 - 内部文档",
    font_name="微软雅黑",
    font_size=10,
    alignment="center",
    include_page_number=True
)

print(processor.get_summary())
```

### Step 4: 检查输出

处理后的文档保存在 `output_dir` 中，目录结构保持与输入目录一致。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | - | 输入文档目录路径 |
| `output_dir` | string | 是 | - | 输出文档目录路径 |
| `header_text` | string | 否 | `""` | 页眉文本内容 |
| `font_name` | string | 否 | `微软雅黑` | 字体名称 |
| `font_size` | integer | 否 | `10` | 字体大小（pt） |
| `alignment` | string | 否 | `center` | 对齐方式：left / center / right |
| `include_page_number` | boolean | 否 | `true` | 是否包含页码 |

## 输出

```json
{
  "results": [
    {
      "file": "report.docx",
      "status": "success",
      "original_header": "旧页眉文本",
      "new_header": "XX公司 - 内部文档"
    }
  ],
  "summary": {
    "total_files": 10,
    "success_count": 10,
    "fail_count": 0,
    "total_pages": 150
  }
}
```

## 约束与限制

1. **文件格式**：仅支持 `.docx` 格式，不支持 `.doc` 格式
2. **字体要求**：指定的字体名必须在系统中已安装，否则使用默认字体
3. **页眉覆盖**：会覆盖文档原有的页眉内容，请提前备份
4. **页码格式**：页码格式为 `第X页`，位于页眉右侧
5. **节概念**：如果文档有多个节（Section），每个节的页眉会独立处理
6. **文件覆盖**：输出目录中同名文件会被覆盖
7. **子目录**：默认递归处理子目录，目录结构保持不变

## 依赖

- Python >= 3.9
- python-docx >= 0.8.11

安装依赖：
```bash
pip install python-docx>=0.8.11
```

## 使用示例

### 示例1: 添加公司页眉

```python
processor = WordHeaderProcessor("./docs", "./output")
result = processor.add_header(
    header_text="XX科技有限公司",
    font_name="微软雅黑",
    font_size=9,
    alignment="right",
    include_page_number=True
)
# 页眉效果：右侧显示"XX科技有限公司"，左侧显示页码
```

### 示例2: 添加居中页眉

```python
processor = WordHeaderProcessor("./docs", "./output")
result = processor.add_header(
    header_text="项目文档 - 需求规格说明书",
    font_name="宋体",
    font_size=10,
    alignment="center",
    include_page_number=False
)
```

### 示例3: 仅添加页码

```python
processor = WordHeaderProcessor("./docs", "./output")
result = processor.add_header(
    header_text="",
    include_page_number=True
)
# 仅添加页码，不添加文本
```