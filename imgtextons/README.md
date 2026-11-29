# imgtextons

## 题面（可直接粘贴）

纹理基元（聚类 + 直方图）。约束：基元用 k-means 收敛且质心为簇均值（≤1e-9）；直方图计数之和等于样本数（≤1e-12）；同种子可复现；簇内平方和随 k 增大单调下降；100 万像素不超过 900 ms；非法 k 可区分报错。 工作目录为仓库内的 imgtextons/。 验收：cd imgtextons && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd imgtextons && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
