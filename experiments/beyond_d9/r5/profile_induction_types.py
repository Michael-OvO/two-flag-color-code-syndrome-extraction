def expected_type(mirror, d, pos):
    L = (d - 3) // 2
    l = -(pos[0] + pos[1])
    even = (l % 2 == 0)
    last = (l == L - 1)
    g_like = even != mirror
    return (0 if last else 1) if g_like else (2 if last else 3)
