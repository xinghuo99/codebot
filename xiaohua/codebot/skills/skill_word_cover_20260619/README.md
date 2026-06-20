# Word 文档批量添加封面 Skill

## 概述

本 Skill 用于为 Word 文档（`.docx`）批量添加封面页，在文档开头自动插入包含标题、副标题、作者、日期、公司名称等信息的专业封面。

## 使用规范

### 适用场景

- 为项目文档添加统一的封面
- 为报告添加标题页
- 为投标文件添加公司封面
- 批量处理文档集的封面统一

### 不适用场景

- 不支持 `.doc` 格式的旧版 Word 文件
- 不支持插入图片封面
- 不支持封面页背景颜色设置

## 使用步骤

### Step 1: 准备输入文件

将所有待处理的 Word 文档（`.docx`）放置在同一个目录下。

### Step 2: 配置封面参数

```python
from word_cover_skill import WordCoverProcessor

processor = WordCoverProcessor(
    input_dir="./input",
    output_dir="./output"
)
```

### Step 3: 执行添加封面

```python
result = processor.add_cover(
    title="XX项目需求规格说明书",
    subtitle="Version 2.0",
    author="张三",
    date="2026年6月",
    company="XX科技有限公司",
    title_font_size=28,
    title_color=[0, 51, 102]
)

print(processor.get_summary())
```

### Step 4: 检查输出

封面页会插入到文档的最开头，作为文档的第一页。原有内容从第二页开始。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | - | 输入文档目录路径 |
| `output_dir` | string | 是 | - | 输出文档目录路径 |
| `title` | string | 否 | `文档标题` | 封面标题 |
| `subtitle` | string | 否 | `""` | 副标题 |
| `author` | string | 否 | `""` | 作者 |
| `date` | string | 否 | `""` | 日期 |
| `company` | string | 否 | `""` | 公司名称 |
| `title_font_size` | integer | 否 | `28` | 标题字号（pt） |
| `title_color` | array | 否 | `[0, 51, 102]` | 标题颜色 RGB |

## 输出

```json
{
  "results": [
    {
      "file": "report.docx",
      "status": "success",
      "cover_added": true,
      "original_pages": 10,
      "new_pages": 11
    }
  ],
  "summary": {
    "total_files": 5,
    "success_count": 5,
    "fail_count": 0
  }
}
```

## 封面布局

封面页包含以下元素（从上到下）：

```
┌──────────────────────────────┐
│                              │
│          [公司名称]           │
│                              │
│     ────────分隔线────────    │
│                              │
│          [标题]              │
│          (大号字体)           │
│                              │
│          [副标题]             │
│                              │
│          [作者]              │
│          [日期]              │
│                              │
└──────────────────────────────┘
```

## 约束与限制

1. **文件格式**：仅支持 `.docx` 格式，不支持 `.doc` 格式
2. **重复添加**：如果文档已有封面，会在最前面再插入一个封面
3. **页码重置**：封面页不包含页码，正文从第2页开始编号
4. **字体要求**：美观效果依赖系统字体，建议使用微软雅黑或宋体
5. **颜色格式**：颜色为 RGB 三元素数组，如 `[0, 51, 102]` 表示深蓝色
6. **文件覆盖**：输出目录中同名文件会被覆盖
7. **中文支持**：封面文字支持中文，但需要系统支持中文渲染

## 依赖

- Python >= 3.9
- python-docx >= 0.8.11

安装依赖：
```bash
pip install python-docx>=0.8.11
```

## 使用示例

### 示例1: 商务封面

```python
processor = WordCoverProcessor("./docs", "./output")
result = processor.add_cover(
    title="2026年度工作总结报告",
    subtitle="深圳分公司",
    author="张三",
    date="2026年6月",
    company="XX集团",
    title_font_size=32,
    title_color=[0, 51, 102]
)
```

### 示例2: 简洁封面

```python
processor = WordCoverProcessor("./docs", "./output")
result = processor.add_cover(
    title="技术方案",
    author="技术部",
    date="2026-06-19"
)
```

### 示例3: 自定义颜色

```python
processor = WordCoverProcessor("./docs", "./output")
result = processor.add_cover(
    title="项目建议书",
    subtitle="可行性分析",
    title_font_size=26,
    title_color=[139, 0, 0]  # 深红色
)
```