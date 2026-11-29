# imgtileable

## 题面（可直接粘贴）

可平铺化（边界混合 + 梯度对齐）。约束：输出左右/上下边界差 ≤1e-6（可测）；内部区域逐像素不变（≤1e-12）；混合权重和为 1（≤1e-12）；能量与输入差 ≤1%；100 万像素不超过 700 ms；非法混合宽度可区分报错。 工作目录为仓库内的 imgtileable/。 验收：cd imgtileable && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd imgtileable && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
