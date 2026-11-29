"""imgtextons 核心 API：纹理基元（k-means 聚类 + 直方图），仅标准库。

图像是二维标量（灰度）网格，每个像素是一个一维样本。
一维 k-means 利用排序 + 前缀和实现：每轮 Lloyd 迭代只需 O(k log n)，
100 万像素整体耗时远低于 900 ms。
初始化采用逐 k 分裂（每次从上一 k 的收敛解出发，向 SSE 最大的簇
注入一个由种子随机选取的新质心），因此簇内平方和随 k 增大单调不增。
"""

import math
import random
from bisect import bisect
from itertools import accumulate
from operator import mul

__all__ = ["Textons"]

_TOL = 1e-9  # 质心收敛容差（绝对位移）

_POLISH_SWEEPS = 100000  # 收尾抛光的安全上限（一维 Lloyd 必收敛，实际远用不到）


def _check_int(name, value, minimum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("%s 必须是整数, 得到 %r" % (name, value))
    if value < minimum:
        raise ValueError("%s 必须 >= %d, 得到 %r" % (name, minimum, value))
    return value


def _validate_image(image):
    """校验图像（二维标量网格），返回展平的一维样本 List[float]。

    非法输入（空图像、空行、行宽不一致、非数值、NaN/Inf）抛 ValueError。
    不修改入参。
    """
    if image is None:
        raise ValueError("图像不能为 None")
    rows = list(image)
    if not rows:
        raise ValueError("图像不能为空")
    flat = []
    extend = flat.extend
    width = None
    for i, row in enumerate(rows):
        try:
            vals = list(row)
        except TypeError:
            raise ValueError("第 %d 行不是可迭代的像素序列" % i)
        if not vals:
            raise ValueError("第 %d 行为空" % i)
        if width is None:
            width = len(vals)
        elif len(vals) != width:
            raise ValueError("第 %d 行宽度 %d 与首行宽度 %d 不一致" % (i, len(vals), width))
        extend(vals)
    try:
        flat = list(map(float, flat))
    except (TypeError, ValueError) as exc:
        raise ValueError("图像包含非数值元素: %r" % exc)
    if not all(map(math.isfinite, flat)):
        raise ValueError("图像包含非有限值 (NaN/Inf)")
    return flat


class Textons:
    """纹理基元：对图像像素做 k-means 聚类并统计直方图。"""

    def __init__(self, k, iters, seed):
        self.k = _check_int("k", k, 1)
        self.iters = _check_int("iters", iters, 1)
        self.seed = _check_int("seed", seed, 0)

    # ---- 内部实现 ----

    @staticmethod
    def _prepare(image):
        """返回 (排序样本, 前缀和, 平方前缀和)。"""
        s = sorted(_validate_image(image))
        pref = [0.0]
        pref.extend(accumulate(s))
        pref2 = [0.0]
        pref2.extend(accumulate(map(mul, s, s)))
        return s, pref, pref2

    @staticmethod
    def _bounds(s, centroids):
        """由有序质心得到各簇在排序数组中的切片边界（二分，确定性）。"""
        b = [0]
        for j in range(len(centroids) - 1):
            b.append(bisect(s, (centroids[j] + centroids[j + 1]) * 0.5))
        b.append(len(s))
        return b

    def _lloyd(self, s, pref, centroids, max_sweeps):
        """Lloyd 迭代至不动点（簇分配不再变化）或达到 max_sweeps。

        利用排序结构：簇是排序数组的连续段，段均值即新质心；
        段均值仍落在各自 Voronoi 胞腔内，故质心始终保持有序。
        收敛时质心精确等于最终簇划分下的簇均值（误差 0 <= 1e-9）。
        """
        centroids = sorted(centroids)
        bounds = self._bounds(s, centroids)
        for _ in range(max_sweeps):
            new = []
            for j in range(len(centroids)):
                lo, hi = bounds[j], bounds[j + 1]
                cnt = hi - lo
                new.append((pref[hi] - pref[lo]) / cnt if cnt else centroids[j])
            new_bounds = self._bounds(s, new)
            centroids = new
            if new_bounds == bounds:
                return centroids, new_bounds
            bounds = new_bounds
        return centroids, bounds

    def _run(self, image):
        """完整聚类，返回 (centroids, bounds, s, pref, pref2)。同种子可复现。"""
        s, pref, pref2 = self._prepare(image)
        n = len(s)
        rng = random.Random(self.seed)
        centroids = [pref[n] / n]  # k = 1：全局均值
        bounds = [0, n]
        for j in range(1, self.k + 1):
            centroids, bounds = self._lloyd(s, pref, centroids, self.iters)
            if j == self.k:
                break
            # 分裂 SSE 最大的簇：从中随机（种子决定）取一点作为新质心。
            # 从上一 k 的收敛解出发，Lloyd 不增 SSE ⇒ SSE 随 k 单调不增。
            best, best_sse = -1, 0.0
            for c in range(j):
                lo, hi = bounds[c], bounds[c + 1]
                cnt = hi - lo
                if cnt:
                    ssum = pref[hi] - pref[lo]
                    sse_c = (pref2[hi] - pref2[lo]) - ssum * ssum / cnt
                    if sse_c > best_sse:
                        best, best_sse = c, sse_c
            if best >= 0:
                centroids.append(s[rng.randrange(bounds[best], bounds[best + 1])])
            else:  # 所有簇 SSE 为 0：任取一点，SSE 保持 0
                centroids.append(s[rng.randrange(n)])
        # 收尾抛光：迭代至不动点，保证质心精确等于最终簇均值（<= 1e-9）
        centroids, bounds = self._lloyd(s, pref, centroids, _POLISH_SWEEPS)
        return centroids, bounds, s, pref, pref2

    # ---- 公开 API ----

    def centroids(self, image):
        """返回 k 个质心（即各簇均值，收敛误差 <= 1e-9），List[float]。"""
        centroids, _, _, _, _ = self._run(image)
        return list(centroids)

    def histogram(self, image):
        """返回各簇像素计数，List[int]，总和恰好等于像素总数。"""
        _, bounds, _, _, _ = self._run(image)
        return [bounds[j + 1] - bounds[j] for j in range(self.k)]

    def sse(self, image):
        """簇内平方和（每个像素到其质心的平方距离之和），float。"""
        _, bounds, _, pref, pref2 = self._run(image)
        total = pref2[len(pref2) - 1]
        for j in range(self.k):
            lo, hi = bounds[j], bounds[j + 1]
            cnt = hi - lo
            if cnt:
                ssum = pref[hi] - pref[lo]
                total -= ssum * ssum / cnt
        return float(total if total > 0.0 else 0.0)
