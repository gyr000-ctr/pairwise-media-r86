"""imgsymfill 核心 API（仅标准库）。

对称填充：把 image 中 rect = (x, y, w, h) 区域用镜像（对称反射）方式填充。
- 每个轴（'x' 列向 / 'y' 行向）各自按“最近边缘优先”取镜像源；
- 多轴冲突时各轴独立取最近边缘反射，等价于最近轴优先，结果确定；
- 镜像索引映射 mirror(i, n) = min(i, n - 1 - i)（到最近边缘的距离，解析式一致）；
- 填充不修改输入，返回新的 list[list[float]]。
"""

import math

__all__ = [
    "SymFill",
    "SymFillError",
    "AxesError",
    "RectError",
    "ImageError",
]


class SymFillError(ValueError):
    """imgsymfill 所有参数错误的基类（可区分子类）。"""


class AxesError(SymFillError):
    """axes 参数非法（空、非序列、含非法轴名）。"""


class RectError(SymFillError):
    """rect 参数非法（形状、类型、越界）。"""


class ImageError(SymFillError):
    """image 参数非法（空、非矩形、非数值、含 NaN）。"""


_VALID_AXES = frozenset(("x", "y"))


def _validate_axes(axes):
    if isinstance(axes, str) or not hasattr(axes, "__iter__"):
        raise AxesError("axes 必须是轴名的可迭代序列，如 ['x', 'y']")
    axes = list(axes)
    if not axes:
        raise AxesError("axes 不能为空：至少需要一个对称轴 ('x' 或 'y')")
    for a in axes:
        if a not in _VALID_AXES:
            raise AxesError("非法对称轴 %r：只允许 'x' 或 'y'" % (a,))
    # 去重保持确定性
    return frozenset(axes)


def _validate_image(image):
    if isinstance(image, (str, bytes)) or not hasattr(image, "__iter__"):
        raise ImageError("image 必须是二维序列（list of rows）")
    rows = []
    width = None
    for row in image:
        if isinstance(row, (str, bytes)) or not hasattr(row, "__iter__"):
            raise ImageError("image 的每一行必须是数值序列")
        vals = []
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ImageError("image 含有非数值元素 %r" % (v,))
            f = float(v)
            if math.isnan(f):
                raise ImageError("image 含有 NaN，无法填充")
            vals.append(f)
        if width is None:
            width = len(vals)
            if width == 0:
                raise ImageError("image 的行不能为空")
        elif len(vals) != width:
            raise ImageError("image 不是矩形：行宽不一致")
        rows.append(vals)
    if not rows:
        raise ImageError("image 不能为空")
    return rows


def _validate_rect(rect, width, height):
    if isinstance(rect, (str, bytes)) or not hasattr(rect, "__iter__"):
        raise RectError("rect 必须是 (x, y, w, h) 四元组")
    rect = tuple(rect)
    if len(rect) != 4:
        raise RectError("rect 必须恰好有 4 个分量 (x, y, w, h)，得到 %d 个" % len(rect))
    x, y, w, h = rect
    for name, v in zip("xywh", rect):
        if isinstance(v, bool) or not isinstance(v, int):
            raise RectError("rect 分量 %s 必须是 int，得到 %r" % (name, v))
    if w <= 0 or h <= 0:
        raise RectError("rect 的宽高必须为正，得到 w=%r h=%r" % (w, h))
    if x < 0 or y < 0 or x + w > width or y + h > height:
        raise RectError(
            "rect %r 超出图像范围 (width=%d, height=%d)" % (rect, width, height)
        )
    return x, y, w, h


def _reflect_sources(lo, hi, limit):
    """对 [lo, hi) 内每个索引给出镜像源索引（最近边缘优先）。

    边缘位于 lo-1/lo 之间与 hi-1/hi 之间；源越界时换另一侧，
    两侧都越界时退化为最近的有效源，整段无源时保持自身。
    返回长度为 limit 的列表，[lo, hi) 之外为恒等映射。
    """
    m = list(range(limit))
    if hi - lo >= limit:
        return m  # 整行/列都在填充区内，无源可用
    for c in range(lo, hi):
        dl = c - lo
        dr = (hi - 1) - c
        if dl <= dr:
            s = 2 * lo - 1 - c  # 关于左边缘镜像
            if s < 0:
                s = 2 * hi - 1 - c  # 换右边缘
                if s >= limit:
                    s = hi if hi < limit else c
        else:
            s = 2 * hi - 1 - c  # 关于右边缘镜像
            if s >= limit:
                s = 2 * lo - 1 - c  # 换左边缘
                if s < 0:
                    s = lo - 1 if lo > 0 else c
        m[c] = s
    return m


class SymFill:
    """对称填充器：按给定轴对图像矩形区域做镜像填充。"""

    def __init__(self, axes):
        """axes: 非空可迭代，元素为 'x' 和/或 'y'。非法时抛 AxesError。"""
        self._axes = _validate_axes(axes)

    @property
    def axes(self):
        return self._axes

    def mirror(self, i, n):
        """镜像索引映射：索引 i 在长度 n 的轴上到最近边缘的距离。

        解析式：mirror(i, n) = min(i, n - 1 - i)。
        """
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            raise ValueError("n 必须是正整数，得到 %r" % (n,))
        if isinstance(i, bool) or not isinstance(i, int):
            raise ValueError("i 必须是整数，得到 %r" % (i,))
        if not 0 <= i < n:
            raise ValueError("i=%d 超出范围 [0, %d)" % (i, n))
        d = i if i <= n - 1 - i else n - 1 - i
        return d

    def fill(self, image, rect):
        """用镜像源填充 image 中 rect=(x, y, w, h) 区域，返回新图（不改输入）。"""
        img = _validate_image(image)
        height = len(img)
        width = len(img[0])
        x, y, w, h = _validate_rect(rect, width, height)

        fill_x = "x" in self._axes
        fill_y = "y" in self._axes

        col_map = _reflect_sources(x, x + w, width) if fill_x else None
        row_map = _reflect_sources(y, y + h, height) if fill_y else None

        if fill_x:
            cols = range(x, x + w)
            mapped_cols = [col_map[c] for c in cols]

        out = []
        for r in range(height):
            if fill_y and y <= r < y + h:
                src_row = img[row_map[r]]
            else:
                src_row = img[r]
            new_row = list(src_row)
            if fill_x:
                new_row[x : x + w] = [src_row[mc] for mc in mapped_cols]
            out.append(new_row)
        return out
