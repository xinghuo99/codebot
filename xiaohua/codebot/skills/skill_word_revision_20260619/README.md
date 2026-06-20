# Word 文档批量添加修订记录 Skill

## 概述

本 Skill 用于为 Word 文档（`.docx`）批量添加修订记录表，在文档末尾自动插入格式化的修订历史表格，支持多版本修订记录。

## 使用规范

### 适用场景

- 为技术文档添加版本修订记录
- 为项目文档添加变更历史
- 为正式报告添加审核修订记录
- 批量维护多个文档的版本历史

### 不适用场景

- 不支持 `.doc` 格式的旧版 Word 文件
- 不支持 Word 内置的"修订模式"（Track Changes）
- 不支持从 Git 历史自动提取修订记录

## 使用步骤

### Step 1: 准备输入文件

将所有待处理的 Word 文档（`.docx`）放置在同一个目录下。

### Step 2: 准备修订记录

修订记录格式为字典列表，每条记录包含：

```python
revisions = [
    {
        "version": "v1.0",
        "date": "2026-06-01",
        "author": "张三",
        "description": "初始版本"
    },
    {
        "version": "v1.1",
        "date": "2026-06-15",
        "author": "李四",
        "description": "修复第3章数据错误"
    }
]
```

### Step 3: 执行添加

```python
from word_revision_skill import WordRevisionProcessor

processor = WordRevisionProcessor(
    input_dir="./input",
    output_dir="./output"
)

result = processor.add_revision_table(
    revisions=revisions,
    title="修订记录",
    page_break=True
)

print(processor.get_summary())
```

### Step 4: 检查输出

修订记录表会添加到文档末尾，表格前可选择性插入分页符。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | - | 输入文档目录路径 |
| `output_dir` | string | 是 | - | 输出文档目录路径 |
| `revisions` | array | 否 | `[]` | 修订记录列表 |
| `title` | string | 否 | `修订记录` | 表格标题 |
| `page_break` | boolean | 否 | `true` | 是否在表格前插入分页符 |

**修订记录项格式：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `version` | string | 是 | 版本号 |
| `date` | string | 是 | 修订日期 |
| `author` | string | 是 | 修订人 |
| `description` | string | 是 | 修订内容描述 |

## 输出

```json
{
  "results": [
    {
      "file": "spec.docx",
      "status": "success",
      "revisions_added": 3
    }
  ],
  "summary": {
    "total_files": 5,
    "success_count": 5,
    "fail_count": 0
  }
}
```

## 约束与限制

1. **文件格式**：仅支持 `.docx` 格式，不支持 `.doc` 格式
2. **重复添加**：如果文档已有修订记录表，会在末尾追加新的表格
3. **表格位置**：表格始终添加在文档的最后一个段落之后
4. **表格样式**：使用 Word 内置表格样式，自动设置列宽
5. **分页符**：如果 `page_break` 为 `true`，会在表格前插入分页符
6. **文件覆盖**：输出目录中同名文件会被覆盖
7. **修订记录为空**：如果 `revisions` 为空列表，仍会添加表格框架（仅表头）

## 依赖

- Python >= 3.9
- python-docx >= 0.8.11

安装依赖：
```bash
pip install python-docx>=0.8.11
```

## 使用示例

### 示例1: 添加单版本修订记录

```python
processor = WordRevisionProcessor("./docs", "./output")
result = processor.add_revision_table(
    revisions=[
        {"version": "v1.0", "date": "2026-06-01", "author": "张三", "description": "初始版本"}
    ],
    title="修订记录",
    page_break=True
)
```

### 示例2: 添加多版本修订记录

```python
revisions = [
    {"version": "v1.0", "date": "2026-01-01", "author": "张三", "description": "初始创建"},
    {"version": "v1.1", "date": "2026-03-15", "author": "李四", "description": "新增第5章"},
    {"version": "v2.0", "date": "2026-06-01", "author": "王五", "description": "全面修订"}
]

processor = WordRevisionProcessor("./docs", "./output")
result = processor.add_revision_table(revisions=revisions, title="变更历史")
```

### 示例3: 使用自定义标题

```python
processor = WordRevisionProcessor("./docs", "./output")
result = processor.add_revision_table(
    revisions=revisions,
    title="文档变更记录",
    page_break=False
)
```