# 为Word文档批量添加自动目录

## 概述

本 Skill 用于为Word文档批量添加自动目录。

- 批量处理文件夹内所有 .docx 文档
- 自动检测文档中的标题样式
- 在文档开头生成目录（含页码）
- 支持多级标题层级
- 自定义目录标题

## 使用规范

### 适用场景

- 与「为Word文档批量添加自动目录」相关的自动化处理场景

### 不适用场景

- 如需处理非标准格式，请先转换后再使用本 Skill

## 使用步骤

### Step 1: 准备输入数据

确保待处理文件放置在指定目录下，文件格式符合要求。

### Step 2: 配置参数

根据需求配置以下参数：

- `input_dir`: 输入文档目录路径
- `output_dir`: 输出文档目录路径
- `title`: 目录标题
- `max_level`: 最大标题层级

### Step 3: 执行处理

```python
from word_toc_skill import *

# 创建处理器
processor = ...
# 执行操作
result = processor.process()

print(processor.get_summary())
```

### Step 4: 检查输出

处理后的文件保存在输出目录中，请验证结果是否符合预期。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | `-` | 输入文档目录路径 |
| `output_dir` | string | 是 | `-` | 输出文档目录路径 |
| `title` | string | 否 | `目录` | 目录标题 |
| `max_level` | integer | 否 | `3` | 最大标题层级 |

## 输出

```json
{
  "results": {
    "type": "array",
    "description": "每个文件的处理结果"
  },
  "summary": {
    "type": "object",
    "description": "处理摘要统计"
  }
}
```

## 约束与限制

1. **文件格式**：请确保输入文件格式正确，格式不正确可能导致处理失败
2. **文件覆盖**：输出目录中同名文件会被覆盖，请使用独立的输出目录
3. **并发安全**：不支持并发处理同一文件，请勿在多线程中同时处理同一文件
4. **内存限制**：大文件处理可能消耗较多内存，建议分批处理
5. **备份建议**：处理前请备份原始文件，以防意外覆盖

## 依赖

- Python >= 3.9
- python-docx>=0.8.11

安装依赖：
```bash
pip install python-docx>=0.8.11
```

## 使用示例

### 示例1: 基本用法

```python
from word_toc_skill import *

# 基本使用
processor = ...
result = processor.process()
```

### 示例2: 自定义参数

```python
# 自定义参数使用
processor = ...
result = processor.process(custom_param='value')
```

### 示例3: 批量处理

```python
# 批量处理多个文件
import os
for file in os.listdir('input_dir'):
    result = processor.process(file)
```
