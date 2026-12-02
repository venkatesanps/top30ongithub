W = 600
X0, R = 40, 560
SRC = '@sdw_online video "How I wish data engineering..." '
def src(ch): return SRC + ch
def section(fig, y, title, tn="teal"):
    fig.heading(X0, y, title, tn, size=15)
    return y + 12
def say(fig, y, lines, size=16, tn="ink", w=None, x=X0, bullet="·"):
    return fig.notes(x, y, lines, w or (R - x), size=size, tn=tn, bullet=bullet) + 2
