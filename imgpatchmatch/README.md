# imgpatchmatch

## 题面（可直接粘贴）

PatchMatch 最近邻场。约束：初始化随机但可复现（同种子同场）；传播与随机搜索迭代后能量单调下降；最终匹配能量不高于暴力全搜索的 1.1 倍（≤10%）；场为确定性；1 万像素不超过 900 ms；非法迭代数可区分报错。 工作目录为仓库内的 imgpatchmatch/。 验收：cd imgpatchmatch && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd imgpatchmatch && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
