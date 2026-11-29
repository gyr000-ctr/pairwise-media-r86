# imgsymfill

## 题面（可直接粘贴）

对称填充（镜像 + 冲突消解）。约束：镜像索引映射与解析式 ≤1e-12；多轴对称时冲突按最近轴优先（可测）；填充区与源区梯度连续（差值有上界）；常量图填充后不变（≤1e-12）；100 万像素不超过 600 ms；非法轴可区分报错。 工作目录为仓库内的 imgsymfill/。 验收：cd imgsymfill && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd imgsymfill && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
