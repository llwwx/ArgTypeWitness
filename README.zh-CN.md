<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ArgTypeWitness · 同一订座字段从布尔值变成整数" width="100%">

**识别传输途中改变 JSON 类型的工具参数，支持对序列化响应解开一层后比较。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ArgTypeWitness/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

JSON 的布尔值 `true` 在 Python 中解析为 `True`，和 `1` 比较相等。订座接口却可能把开关误作数量。请核对**具体字段的类型**。

## 一分钟上手 · 比较工具参数和传输文本

客户端发送 `{"seat":5,"extra/bag":true}`，日志里回传的 JSON 字符串却包含 `"extra/bag":1`。在本次调用上设置 `"json_text":["after"]` 即可看到发生变化的字段。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python argtypewitness.py examples/wire_arguments.json --json
```

[完整输入](examples/wire_arguments.json) · [完整报告](examples/wire_arguments.report.json) · 退出码 `1` · `details.roundtrips[0].changes`

```json
[{"path": "/extra~1bag", "reason": "type", "before_type": "boolean", "after_type": "integer"}]
```

在每条记录中列出 `before`、`after` 或两者，各限一次。指定侧必须是严格的 JSON 文本，计算摘要和比较前只解析一层。未指定侧的字符串按原文比较。重复键、非有限数或超过 80 层的结构均报输入错误，新增和删除的分支也会检查。路径中 `/` 转义为 `~1`，`~` 转义为 `~0`。

<img src="assets/demo.zh-CN.svg" alt="wire_arguments.json 的终端结果及退出码 1" width="100%">

## 为什么用 ArgTypeWitness

- 布尔值变成整数。
- 字段缺失被误作空值。
- 数组顺序在传输中改变。

<img src="assets/concept.zh-CN.svg" alt="同一订座字段从布尔值变成整数" width="100%">

路径 `/extra~1bag` 指向同一个属性。`~1` 表示键名 `extra/bag` 中的斜线。座位号没有改变。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python argtypewitness.py examples/clean.json
python -m pip install .
argtypewitness examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
argtypewitness examples/flagged.json
```

## 工作原理

递归比较解码后的值，按数组下标和对象键定位差异。`true`、`1`、`1.0` 和 `"1"` 的类型各不相同，字段缺失也与 `null` 有区别。每条记录给出差异路径、类型和规范化摘要，不回显参数正文。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from argtypewitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["roundtrips"][0]["after"]["qty"] = "1"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "roundtrips": 1,
  "changed_paths": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
argtypewitness examples/clean.json --json > report.json
```

## 输入与输出

`roundtrips` 为非空列表，每项含唯一非空字符串 `id` 及 JSON 值 `before` 和 `after`。深度上限为 80，未匹配的分支也须通过检查。JSON 解码后可能无法还原数字的原始写法。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `roundtrips` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `roundtrips` | `1` | `1` |
| `changed_paths` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
argtypewitness [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

比较前请去掉敏感参数。取值范围很小时，可以通过比对摘要猜出原值。哪些类型转换可以接受，需由调用方判断。

## 相关规范

路径按 [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901.html) 转义。键名中的 `~` 写作 `~0`，`/` 写作 `~1`。工具报告往返过程中的类型和值差异，不执行 JSON Patch 操作。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
