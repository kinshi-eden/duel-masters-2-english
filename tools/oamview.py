"""oamview.py - a screen-coordinate view over sprite pieces of one 2D-mapped OBJ sheet (pieces from OAM dumps)
OAMView(sheet, pieces): pieces = [(screen x, y, w, h, first sheet tile, hflip, vflip)] in OAM order (first = on
top). get(x, y) = the visible pixel (first piece with a non-zero pixel there); put(x, y, v) writes the first piece
that covers (x, y) and clears the same pixel in the pieces below it (so v shows as written, 0 included)."""
class OAMView:
    def __init__(self, sheet, pieces): self.s = sheet; self.p = pieces
    def _locs(self, x, y):
        for (px, py, w, h, t, hf, vf) in self.p:
            if px <= x < px + w and py <= y < py + h:
                dx, dy = x - px, y - py
                if hf: dx = w - 1 - dx
                if vf: dy = h - 1 - dy
                tt = t + (dy // 8) * 32 + dx // 8
                yield ((tt % 32) * 8 + dx % 8, (tt // 32) * 8 + dy % 8)
    def loc(self, x, y):
        return next(self._locs(x, y), None)
    def get(self, x, y):
        first = None
        for q in self._locs(x, y):
            v = self.s.get(*q)
            if first is None: first = v
            if v: return v
        return first
    def put(self, x, y, v):
        for k, q in enumerate(self._locs(x, y)):
            self.s.put(q[0], q[1], v if k == 0 else 0)
