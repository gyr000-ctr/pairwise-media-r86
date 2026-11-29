"""imgquilting 核心 API（仅标准库）。

实现经典的纹理拼接（image quilting，Efros & Freeman, 2001）：

* 输出由若干取自 ``patch`` 的方块拼成，方块之间保留 ``overlap`` 像素的重叠；
* 重叠区域用最小误差边界切割（动态规划求最小代价接缝），接缝之外的像素
  直接取自被放置的方块，因此非重叠区域逐像素保持不变，也不存在插值；
* 方块来源由 ``seed`` 驱动的伪随机数决定，同一个 seed 的结果完全可复现；
* 输出尺寸严格为 ``h`` 行、``w`` 列。
"""

from __future__ import annotations

import math
import random

__all__ = ["Quilting"]


def _is_int(value):
    """严格判断整数（排除 bool，因为 bool 是 int 的子类）。"""
    return isinstance(value, int) and not isinstance(value, bool)


def _as_image(image, name):
    """校验并复制一幅二维图像，返回 ``list[list[float]]``。

    要求非空、矩形、元素为有限实数；NaN/Inf 以及非法尺寸都会抛出
    ``ValueError``。复制保证调用者的数据不会被修改。
    """
    if not isinstance(image, (list, tuple)):
        raise ValueError("%s must be a 2D sequence" % name)
    if len(image) == 0:
        raise ValueError("%s must not be empty" % name)
    rows = []
    width = -1
    for i, row in enumerate(image):
        if not isinstance(row, (list, tuple)):
            raise ValueError("%s row %d must be a sequence" % (name, i))
        if len(row) == 0:
            raise ValueError("%s row %d must not be empty" % (name, i))
        if width < 0:
            width = len(row)
        elif len(row) != width:
            raise ValueError("%s must be rectangular" % name)
        converted = []
        append = converted.append
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("%s must contain real numbers" % name)
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("%s contains non-finite values" % name)
            append(number)
        rows.append(converted)
    return rows


def _min_error_path(cost):
    """在代价矩阵上求一条自顶向下的最小代价路径。

    ``cost[i][j]`` 是第 ``i`` 行第 ``j`` 列的代价。路径第 ``i`` 行取一列，
    相邻两行的列号相差不超过 1。返回长度为 ``len(cost)`` 的列号列表。

    代价为沿路径的 sum，动态规划保证全局最小；平局规则确定（优先正上方，
    其次左侧，再次右侧），因此同一输入总是得到同一条路径。
    """
    nrows = len(cost)
    if nrows == 0:
        raise ValueError("cost must not be empty")
    ncols = len(cost[0])
    if ncols == 0:
        raise ValueError("cost must not be empty")

    if ncols == 1:
        return [0] * nrows
    if nrows == 1:
        row = cost[0]
        best = 0
        best_cost = row[0]
        for j in range(1, ncols):
            value = row[j]
            if value < best_cost:
                best_cost = value
                best = j
        return [best]

    prev = cost[0]
    back = []
    last = ncols - 1
    for i in range(1, nrows):
        row = cost[i]
        cur = [0.0] * ncols
        par = [0] * ncols

        # 第一列只有“正上”和“右上”两个前驱。
        up = prev[0]
        right = prev[1]
        if right < up:
            cur[0] = row[0] + right
            par[0] = 1
        else:
            cur[0] = row[0] + up

        for j in range(1, last):
            left = prev[j - 1]
            up = prev[j]
            right = prev[j + 1]
            best = up
            best_j = j
            if left < best:
                best = left
                best_j = j - 1
            if right < best:
                best = right
                best_j = j + 1
            cur[j] = row[j] + best
            par[j] = best_j

        # 最后一列只有“左上”和“正上”两个前驱。
        left = prev[last - 1]
        up = prev[last]
        if left < up:
            cur[last] = row[last] + left
            par[last] = last - 1
        else:
            cur[last] = row[last] + up
            par[last] = last

        back.append(par)
        prev = cur

    end = 0
    best = prev[0]
    for j in range(1, ncols):
        value = prev[j]
        if value < best:
            best = value
            end = j

    path = [0] * nrows
    path[-1] = end
    for i in range(nrows - 1, 0, -1):
        path[i - 1] = back[i - 1][path[i]]
    return path


class Quilting:
    """纹理拼接器。

    参数
    ----
    block : int
        方块边长，必须为不小于 1 的整数。
    overlap : int
        相邻方块的重叠宽度，必须满足 ``1 <= overlap < block``。
    seed : int
        随机种子，必须为不小于 0 的整数；同样的 seed 结果可复现。
    """

    def __init__(self, block, overlap, seed):
        if not _is_int(block) or block < 1:
            raise ValueError(
                "invalid block size: %r (expected an integer >= 1)" % (block,)
            )
        if not _is_int(overlap) or overlap < 1 or overlap >= block:
            raise ValueError(
                "invalid overlap: %r (expected an integer with 1 <= overlap < block)"
                % (overlap,)
            )
        if not _is_int(seed) or seed < 0:
            raise ValueError(
                "invalid seed: %r (expected an integer >= 0)" % (seed,)
            )
        self.block = block
        self.overlap = overlap
        self.seed = seed

    def seam(self, a, b):
        """返回两块重叠区域 ``a``、``b`` 之间的最小误差接缝。

        返回值是长度为 ``len(a)`` 的列表，第 ``i`` 个元素是第 ``i`` 行的
        接缝列号。接缝代价为沿路径的平方差之和，由动态规划取到全局
        最小；相邻行的列号相差不超过 1。
        """
        first = _as_image(a, "a")
        second = _as_image(b, "b")
        if len(first) != len(second) or len(first[0]) != len(second[0]):
            raise ValueError("a and b must have the same shape")

        nrows = len(first)
        ncols = len(first[0])
        cost = [
            [(first[i][j] - second[i][j]) ** 2 for j in range(ncols)]
            for i in range(nrows)
        ]
        return _min_error_path(cost)

    def apply(self, patch, w, h):
        """用 ``patch`` 拼出一幅 ``h`` 行、``w`` 列的新图像。

        方块以 ``block - overlap`` 为步长铺满整个画布，每个方块的来源
        位置由 seed 随机决定；重叠区域按最小误差接缝切割，非重叠区域
        逐像素取自 patch（不做任何混合或插值）。
        """
        source = _as_image(patch, "patch")
        if not _is_int(w) or w <= 0:
            raise ValueError(
                "invalid width: %r (expected an integer >= 1)" % (w,)
            )
        if not _is_int(h) or h <= 0:
            raise ValueError(
                "invalid height: %r (expected an integer >= 1)" % (h,)
            )

        patch_h = len(source)
        patch_w = len(source[0])
        block = self.block
        overlap = self.overlap
        if block > patch_w or block > patch_h:
            raise ValueError(
                "invalid block size: %d exceeds patch dimensions %dx%d"
                % (block, patch_w, patch_h)
            )

        stride = block - overlap
        out = [[0.0] * w for _ in range(h)]
        rng = random.Random(self.seed)
        randrange = rng.randrange

        y = 0
        while y < h:
            block_h = block if y + block <= h else h - y
            x = 0
            while x < w:
                block_w = block if x + block <= w else w - x
                sx = randrange(patch_w - block_w + 1)
                sy = randrange(patch_h - block_h + 1)
                self._paste(out, source, x, y, block_w, block_h, sx, sy)
                x += stride
            y += stride

        return out

    def _paste(self, out, source, x, y, block_w, block_h, sx, sy):
        """把源方块贴到 ``(x, y)``，重叠区按最小误差接缝取舍。"""
        overlap = self.overlap
        x1 = x + block_w

        # 与已输出区域的实际重叠宽度（画布右/下边缘的残缺方块可能更窄）。
        left = overlap if x > 0 else 0
        if left > block_w:
            left = block_w
        top = overlap if y > 0 else 0
        if top > block_h:
            top = block_h

        if left < 2 and top < 2:
            # 重叠宽度不足 2 时接缝没有可选位置，等价于直接复制。
            for r in range(block_h):
                out[y + r][x:x1] = source[sy + r][sx : sx + block_w]
            return

        # 左侧接缝：逐行在 [0, left) 列上求最小误差路径。
        # left_cut[r] 之前的列保留旧值，其余列换成新方块。
        left_cut = None
        if left >= 2 and block_h >= 2:
            left_cut = _min_error_path(
                [
                    [
                        (out[y + r][x + c] - source[sy + r][sx + c]) ** 2
                        for c in range(left)
                    ]
                    for r in range(block_h)
                ]
            )

        # 上方接缝：逐列在 [0, top) 行上求最小误差路径（左侧重叠列除外，
        # 它们已由竖直接缝决定）。top_cut[c] 之前的行保留旧值。
        span = block_w - left
        top_cut = None
        if top >= 2 and span >= 2:
            base_x = x + left
            top_cut = _min_error_path(
                [
                    [
                        (out[y + r][base_x + c] - source[sy + r][sx + left + c]) ** 2
                        for r in range(top)
                    ]
                    for c in range(span)
                ]
            )

        # 上方重叠的旧像素先保存：整块覆盖后再按列恢复接缝以上的部分。
        if top_cut is not None:
            saved_top = [out[y + r][x + left : x1] for r in range(top)]

        # 逐行写入：左侧接缝之前的旧列直接跳过，不拷贝、不回写。
        if left_cut is not None:
            for r in range(block_h):
                cut = left_cut[r]
                row = out[y + r]
                src = source[sy + r]
                row[x + cut : x1] = src[sx + cut : sx + block_w]
        else:
            for r in range(block_h):
                out[y + r][x:x1] = source[sy + r][sx : sx + block_w]

        if top_cut is not None:
            for c, cut in enumerate(top_cut):
                column = x + left + c
                for r in range(cut):
                    out[y + r][column] = saved_top[r][c]
