# Excel 数据分类加工 Skill

## 概述

本 Skill 用于对 Excel 文档数据进行批量分类加工处理，支持按列分类、条件筛选、分组汇总三种操作模式，可处理文件夹内所有 `.xlsx` 文件。

## 使用规范

### 适用场景

- 需要将大量 Excel 数据按某一列进行分组分类
- 需要对 Excel 数据进行条件筛选提取
- 需要对 Excel 数据进行分组汇总统计（求和、计数、平均值等）

### 不适用场景

- 不支持 `.xls` 格式的旧版 Excel 文件
- 不支持加密保护的 Excel 文件
- 不对公式计算结果进行二次处理

## 使用步骤

### Step 1: 准备输入数据

确保所有待处理的 Excel 文件（`.xlsx`）放置在同一个目录下，文件中的表格数据格式统一。

### Step 2: 配置参数

根据需求选择操作类型：

| 操作类型 | 说明 | 必需参数 |
|----------|------|----------|
| `classify` | 按列分类 | `column` |
| `filter` | 按条件筛选 | `column`, `condition`, `value` |
| `summarize` | 按列分组汇总 | `column` |

### Step 3: 执行处理

```python
from excel_process_skill import ExcelProcessor

processor = ExcelProcessor(
    input_dir="./input",
    output_dir="./output"
)

# 按列分类
result = processor.classify_by_column(
    column="部门",
    output_mode="sheets"  # "sheets" 或 "files"
)

# 打印摘要
print(processor.get_summary())
```

### Step 4: 检查输出

- 若 `output_mode` 为 `sheets`，每个分类结果存入同一个文件的多个 Sheet 中
- 若 `output_mode` 为 `files`，每个分类结果生成独立的 `.xlsx` 文件

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `input_dir` | string | 是 | - | 输入 Excel 文件目录 |
| `output_dir` | string | 是 | - | 输出目录 |
| `action` | string | 是 | - | 操作类型：classify / filter / summarize |
| `column` | string | 是 | - | 目标列名 |
| `condition` | string | 否 | - | 筛选条件：equals / contains / greater / less / not_equals |
| `value` | string | 否 | - | 筛选值或汇总列名 |
| `output_mode` | string | 否 | `sheets` | 分类输出模式：sheets / files |

## 输出

```json
{
  "results": [
    {
      "file": "data.xlsx",
      "status": "success",
      "categories": 5,
      "rows_processed": 1000
    }
  ],
  "summary": {
    "total_files": 3,
    "success_count": 3,
    "fail_count": 0,
    "total_rows": 3000
  }
}
```

## 约束与限制

1. **文件格式**：仅支持 `.xlsx` 格式，不支持 `.xls`、`.csv` 等格式
2. **内存限制**：单文件建议不超过 100MB，行数不超过 50,000 行
3. **列名大小写**：列名匹配区分大小写，请确保列名准确
4. **空值处理**：空值行会被自动跳过，不参与分类和统计
5. **文件覆盖**：输出目录中同名文件会被覆盖，请确保输出目录独立
6. **并发安全**：不支持并发处理同一文件，请勿在多线程中同时处理同一文件

## 依赖

- Python >= 3.9
- openpyxl >= 3.1.0

安装依赖：
```bash
pip install openpyxl>=3.1.0
```

## 使用示例

### 示例1: 按部门分类

```python
from excel_process_skill import ExcelProcessor

processor = ExcelProcessor("./data", "./output")
result = processor.classify_by_column(column="部门", output_mode="sheets")
# 结果：每个部门的数据存入独立Sheet
```

### 示例2: 条件筛选

```python
processor = ExcelProcessor("./data", "./output")
result = processor.filter_by_condition(
    column="销售额",
    condition="greater",
    value="10000"
)
# 结果：筛选出销售额大于10000的数据行
```

### 示例3: 分组汇总

```python
processor = ExcelProcessor("./data", "./output")
result = processor.summarize_by_column(
    column="部门",
    agg_column="销售额",
    agg_func="sum"
)
# 结果：按部门汇总销售额
```