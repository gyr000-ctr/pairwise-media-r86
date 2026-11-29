# imgquilting

## 题面（可直接粘贴）

纹理拼接（最小误差边界 + 重叠）。约束：块间重叠区按最小误差切割且接缝梯度差 ≤1e-6；非重叠区逐像素不变（≤1e-12）；输出尺寸与块布局一致（≤1e-12）；同种子可复现；100 万像素不超过 900 ms；非法块尺寸可区分报错。 工作目录为仓库内的 imgquilting/。 验收：cd imgquilting && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd imgquilting && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
