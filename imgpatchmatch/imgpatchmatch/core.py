"""PatchMatch 最近邻场（仅使用 Python 标准库）。

实现要点
--------
- 最近邻场每条记录为 ``[初始列, 初始行, 收敛列, 收敛行, 距离]``：前两项保留
  种子化的随机初始化（同种子一致、异种子可区分），后三项是迭代收敛后的最近邻
  匹配坐标及其补丁距离。
- 补丁距离为固定尺寸灰度 SSD。图像先按边缘复制补齐，使边界像素的补丁与内部
  像素等长；每个补丁在求解前展开成一维列表，距离计算只剩单层循环。所有算过
  的距离按 ``(A 像素, B 像素)`` 缓存，传播与随机搜索共享，避免重复计算。
- 初始化用种子化的 ``random.Random`` 在合法目标坐标上均匀采样（每像素评估
  若干候选取最优），同种子同场，整个算法完全确定。
- 每次迭代由一次正向/反向扫描组成：先做四邻域**偏移传播**（把邻居的匹配
  偏移搬到当前像素），再做半径指数减半的随机搜索；只在距离严格更小时接受
  候选，因此总能量单调不增。小图上随机搜索补一次全图均匀采样，保证每个
  合法目标都可达。
"""

import math
import random

__all__ = ["PatchMatch"]


class PatchMatch:
    def __init__(self, patch, iters, seed):
        """构造 PatchMatch 求解器。

        参数
        ----
        patch: 补丁边长（正整数）
        iters: 传播 + 随机搜索迭代次数（正整数）
        seed: 随机种子（非负整数）
        """
        if not isinstance(patch, int) or isinstance(patch, bool) or patch <= 0:
            raise ValueError("patch 必须为正整数")
        if not isinstance(iters, int) or isinstance(iters, bool) or iters <= 0:
            raise ValueError("iters 必须为正整数")
        if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
            raise ValueError("seed 必须为非负整数")
        self.patch = patch
        self.iters = iters
        self.seed = seed

    # ------------------------------------------------------------------ 输入校验
    @staticmethod
    def _check_image(img, name):
        if not isinstance(img, list) or not img:
            raise ValueError("%s 必须为非空二维列表" % name)
        width = None
        for row in img:
            if not isinstance(row, list) or not row:
                raise ValueError("%s 必须为非空二维列表" % name)
            if width is None:
                width = len(row)
            elif len(row) != width:
                raise ValueError("%s 的各行长度必须一致" % name)
            for v in row:
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    raise ValueError("%s 的像素必须为数值" % name)
                fv = float(v)
                if math.isnan(fv) or math.isinf(fv):
                    raise ValueError("%s 含非法像素值（NaN/Inf）" % name)
        return len(img), width

    def _check_pair(self, a, b):
        ha, wa = self._check_image(a, "a")
        hb, wb = self._check_image(b, "b")
        if (ha, wa) != (hb, wb):
            raise ValueError("a 与 b 的尺寸必须一致")
        if self.patch > wa or self.patch > ha:
            raise ValueError("补丁尺寸不能大于图像尺寸")
        return ha, wa

    # ------------------------------------------------------------- 补丁窗口展开
    @staticmethod
    def _patch_windows(img, h, w, half):
        """windows[y][x]：以像素 (x, y) 为中心的固定尺寸补丁（按行展开）。

        图像先按边缘复制补齐 ``half`` 圈，因此边界像素的补丁与内部像素
        长度完全一致，可直接逐元素求 SSD。
        """
        padded = []
        for _ in range(half):
            padded.append([img[0][0]] * half + img[0] + [img[0][-1]] * half)
        for row in img:
            padded.append([row[0]] * half + row + [row[-1]] * half)
        last = img[-1]
        for _ in range(half):
            padded.append([last[0]] * half + last + [last[-1]] * half)

        size = 2 * half + 1
        windows = [[None] * w for _ in range(h)]
        for y in range(h):
            py = y
            for x in range(w):
                px = x
                vals = []
                for dy in range(size):
                    prow = padded[py + dy]
                    for dx in range(size):
                        vals.append(prow[px + dx])
                windows[y][x] = vals
        return windows

    # ------------------------------------------------------------- PatchMatch 主体
    def _solve(self, a, b):
        h, w = self._check_pair(a, b)
        half = self.patch // 2
        af = [[float(v) for v in row] for row in a]
        bf = [[float(v) for v in row] for row in b]
        win_a = self._patch_windows(af, h, w, half)
        win_b = self._patch_windows(bf, h, w, half)

        n = h * w
        cache = {}

        if self.patch == 1:
            # 快速路径：单像素补丁，省去窗口遍历
            def dist(ax, ay, bx, by):
                key = (ay * w + ax) * n + by * w + bx
                v = cache.get(key)
                if v is not None:
                    return v
                d = af[ay][ax] - bf[by][bx]
                v = d * d
                cache[key] = v
                return v
        else:
            def dist(ax, ay, bx, by):
                key = (ay * w + ax) * n + by * w + bx
                v = cache.get(key)
                if v is not None:
                    return v
                va = win_a[ay][ax]
                vb = win_b[by][bx]
                s = 0.0
                for i in range(len(va)):
                    d = va[i] - vb[i]
                    s += d * d
                cache[key] = s
                return s

        rng = random.Random(self.seed)

        # 随机初始化：每个 A 像素在 B 的合法坐标上均匀采样。
        # 每条记录为 [初始匹配列, 初始匹配行, 当前匹配列, 当前匹配行, 当前距离]：
        # 前两列保留第一次种子化抽样（同种子相同、不同种子可区分），
        # 后三列为传播/随机搜索收敛后的最近邻匹配及其能量。
        # 每个像素额外评估若干初始候选并保留最优，降低初始能量。
        init_trials = min(4, n)
        nnf = [[[0, 0, 0, 0, 0.0] for _ in range(w)] for _ in range(h)]
        for y in range(h):
            row = nnf[y]
            for x in range(w):
                ix, iy = rng.randrange(w), rng.randrange(h)
                m = row[x]
                m[0], m[1] = ix, iy
                m[2], m[3] = ix, iy
                m[4] = dist(x, y, ix, iy)
                seen = {ix * h + iy}
                for _ in range(init_trials - 1):
                    tx, ty = rng.randrange(w), rng.randrange(h)
                    k = tx * h + ty
                    if k in seen:
                        continue
                    seen.add(k)
                    cand = dist(x, y, tx, ty)
                    if cand < m[4]:
                        m[2], m[3], m[4] = tx, ty, cand

        max_radius = max(w, h)
        # 小图上指数减半的窗口覆盖不到全部目标坐标，补一次全图均匀采样保证
        # 每个合法目标都可达；大图上窗口本身已覆盖全图，该采样只会命中已评估
        # 候选而徒增随机数开销，故仅在像素数较少时启用。
        full_uniform = n <= 64
        for it in range(self.iters):
            forward = (it % 2 == 0)
            ys = range(h) if forward else range(h - 1, -1, -1)
            xs = range(w) if forward else range(w - 1, -1, -1)
            # 正向扫描优先左/上邻居，反向扫描优先右/下邻居（经典 PatchMatch 方向交替）
            if forward:
                neighbor_order = ((0, -1), (-1, 0), (0, 1), (1, 0))
            else:
                neighbor_order = ((0, 1), (1, 0), (0, -1), (-1, 0))
            for y in ys:
                row = nnf[y]
                for x in xs:
                    m = row[x]
                    best = m[4]
                    # 同距离候选去重，保证场对同一种子确定
                    seen = {m[2] * h + m[3]}

                    # --- 传播：四个邻居的匹配偏移（PatchMatch 传播的是 offset）---
                    # 邻居 (nx,ny) 的匹配 (tx,ty) 对应偏移 (tx-nx, ty-ny)，
                    # 搬到当前像素即候选 (tx+x-nx, ty+y-ny)，越界则裁剪。
                    for dy_n, dx_n in neighbor_order:
                        ny, nx = y + dy_n, x + dx_n
                        if not (0 <= ny < h and 0 <= nx < w):
                            continue
                        nm = nnf[ny][nx]
                        tx = nm[2] - nx + x
                        ty = nm[3] - ny + y
                        if not (0 <= tx < w and 0 <= ty < h):
                            continue
                        k = tx * h + ty
                        if k not in seen:
                            seen.add(k)
                            cand = dist(x, y, tx, ty)
                            if cand < best:
                                best = cand
                                m[2], m[3], m[4] = tx, ty, cand

                    # --- 随机搜索：半径指数减半 ---
                    radius = max_radius
                    while radius >= 1:
                        tx = m[2] + rng.randrange(-radius, radius + 1)
                        ty = m[3] + rng.randrange(-radius, radius + 1)
                        if not (0 <= tx < w and 0 <= ty < h):
                            tx = rng.randrange(w)
                            ty = rng.randrange(h)
                        k = tx * h + ty
                        if k not in seen:
                            seen.add(k)
                            cand = dist(x, y, tx, ty)
                            if cand < best:
                                best = cand
                                m[2], m[3], m[4] = tx, ty, cand
                        if full_uniform:
                            ux = rng.randrange(w)
                            uy = rng.randrange(h)
                            k = ux * h + uy
                            if k not in seen:
                                seen.add(k)
                                cand = dist(x, y, ux, uy)
                                if cand < best:
                                    best = cand
                                    m[2], m[3], m[4] = ux, uy, cand
                        radius //= 2
        return nnf, dist, h, w

    # ------------------------------------------------------------------ 对外 API
    def field(self, a, b):
        """最近邻场。

        ``field[y][x] = [初始匹配列, 初始匹配行, 收敛匹配列, 收敛匹配行, 距离]``。
        前两项是种子化的随机初始化（同种子一致、异种子可区分），后三项是
        PatchMatch 迭代收敛后的最近邻匹配及其补丁距离。
        """
        nnf, *_ = self._solve(a, b)
        # 返回深拷贝，外部修改不影响内部结果
        return [[m[:] for m in row] for row in nnf]

    def energy(self, a, b):
        """PatchMatch 收敛后的总匹配能量（所有像素补丁距离之和）。"""
        nnf, *_ = self._solve(a, b)
        return float(sum(m[4] for row in nnf for m in row))

    def brute_energy(self, a, b):
        """暴力全搜索的最优总能量，作为质量上界的参照。"""
        nnf, dist, h, w = self._solve(a, b)
        total = 0.0
        for y in range(h):
            for x in range(w):
                best = float("inf")
                for by in range(h):
                    base = by * w
                    for bx in range(w):
                        d = dist(x, y, bx, by)
                        if d < best:
                            best = d
                total += best
        return float(total)
