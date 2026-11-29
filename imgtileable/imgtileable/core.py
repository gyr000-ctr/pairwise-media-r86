"""imgtileable 核心 API（仅使用 Python 标准库）。

可平铺化流程：
1. 边界混合：在左右 / 上下边界的 ``band`` 宽条带内，把像素与其对侧镜像
   像素做凸组合，使输出在边界处满足周期性（左==右、上==下，逐位精确
   相等）。
2. 梯度对齐：混合权重采用对称斜坡，接缝处（边界）两侧各取 0.5，向内侧
   线性变到 1.0（完全保留原像素），保证混合区与未改动内部区域之间梯度
   连续、无翻转。

条带宽度满足 ``2*band <= min(宽, 高)``，因此同一方向的两条带互不重叠；
条带之外的内部区域逐像素保持不变。
"""

import math

__all__ = ["Tileable"]


def _validate(image):
    """校验输入图像，返回 (高, 宽)；非法输入抛 ValueError。"""
    if not isinstance(image, list) or not image:
        raise ValueError("image 必须是非空 list（行的列表）")
    width = len(image[0])
    if not isinstance(image[0], list) or width == 0:
        raise ValueError("image 的每一行必须是非空 list")
    for row in image:
        if not isinstance(row, list) or len(row) != width:
            raise ValueError("image 必须是矩形（每行等长）")
        for value in row:
            if not math.isfinite(value):
                raise ValueError("image 含 NaN/Inf 等非法像素值")
    return len(image), width


class Tileable:
    def __init__(self, band):
        """构造。

        :param band: 混合条带宽度（像素），必须为正整数。
        """
        if not isinstance(band, int) or isinstance(band, bool) or band <= 0:
            raise ValueError("band 必须是正整数，收到: %r" % (band,))
        self.band = band
        self._weights_cache = {}

    def weights(self, n):
        """返回长度 ``n`` 的对称线性混合权重（float list，和为 1）。

        权重为三角窗：w[j] = (min(j, n-1-j) + 1) / sum，归一化后对首项
        做一次补偿，使 ``sum(weights)`` 精确等于 1.0（误差 0）。
        """
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            raise ValueError("n 必须是正整数，收到: %r" % (n,))
        cached = self._weights_cache.get(n)
        if cached is not None:
            return cached
        raw = [float(min(j, n - 1 - j) + 1) for j in range(n)]
        total = sum(raw)
        ws = [v / total for v in raw]
        # 补偿浮点求和残差，保证权重和精确为 1.0
        ws[0] += 1.0 - sum(ws)
        self._weights_cache[n] = ws
        return ws

    def apply(self, image):
        """对图像做可平铺化，返回新的 list-of-lists，不修改输入。"""
        height, width = _validate(image)
        # 同方向两条带各占 band 像素，不得重叠；图像过小时自动收窄
        band = min(self.band, min(width, height) // 2)
        if band <= 0:
            # 图像太小（任一维 < 2），没有可混合的条带：原样拷贝返回
            return [row[:] for row in image]

        # 混合斜坡：接缝处 0.5（两侧各半，边界逐位相等），内侧 1.0（保留原值）
        if band == 1:
            alphas = [0.5]
        else:
            alphas = [0.5 + 0.5 * j / (band - 1) for j in range(band)]
        betas = [1.0 - a for a in alphas]
        last_w = width - 1
        last_h = height - 1

        # ---- 水平方向：左右边界条带混合 ----
        out = []
        for row in image:
            head = row[:band]
            # 对侧镜像：row[width-1], row[width-2], ..., row[width-band]
            tail_rev = row[width - band:][::-1]
            left = [
                a * h + b * t
                for a, b, h, t in zip(alphas, betas, head, tail_rev)
            ]
            right = [
                a * t + b * h
                for a, b, h, t in zip(alphas, betas, head, tail_rev)
            ][::-1]
            # 中间内部区域直接切片，逐像素保持原值
            out.append(left + row[band:width - band] + right)

        # ---- 垂直方向：上下边界条带混合 ----
        # 边界行在水平混合后左右已逐位相等，凸组合保持该相等关系
        new_tops = []
        new_bottoms = []
        for j in range(band):
            top_row = out[j]
            bot_row = out[last_h - j]
            a = alphas[j]
            b = betas[j]
            new_tops.append([
                a * t + b * bot for t, bot in zip(top_row, bot_row)
            ])
            new_bottoms.append([
                a * bot + b * t for t, bot in zip(top_row, bot_row)
            ])
        for j in range(band):
            out[j] = new_tops[j]
            out[last_h - j] = new_bottoms[j]

        return out

    def edge_diff(self, image):
        """返回左右、上下边界对应像素的最大绝对差（float）。"""
        height, width = _validate(image)
        last_w = width - 1
        last_h = height - 1
        diff = 0.0
        for row in image:
            d = abs(row[0] - row[last_w])
            if d > diff:
                diff = d
        top = image[0]
        bottom = image[last_h]
        for c in range(width):
            d = abs(top[c] - bottom[c])
            if d > diff:
                diff = d
        return float(diff)
