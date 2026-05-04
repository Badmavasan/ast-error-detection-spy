from numpy import zeros
from .annotated_tree import AnnotatedTree


def _insert_cost(_node):
    return 1


def _remove_cost(_node):
    return 1


def _update_cost(n1, n2):
    return 0 if n1.label == n2.label else 1


def distance(A_root, B_root, get_children):
    """
    Zhang-Shasha tree edit distance.

    Returns (distance, edit_operations) where edit_operations is a list of dicts
    with keys: type ('insert'|'delete'|'update'|'match'), path, current, new.
    """
    A = AnnotatedTree(A_root, get_children)
    B = AnnotatedTree(B_root, get_children)
    sa, sb = len(A.nodes), len(B.nodes)
    treedists = zeros((sa, sb), float)
    operations = [[[] for _ in range(sb)] for _ in range(sa)]

    def treedist(i, j):
        Al, Bl = A.lmds, B.lmds
        An, Bn = A.nodes, B.nodes

        m = i - Al[i] + 2
        n = j - Bl[j] + 2
        fd = zeros((m, n), float)
        partial_ops = [[[] for _ in range(n)] for _ in range(m)]

        ioff = Al[i] - 1
        joff = Bl[j] - 1

        for x in range(1, m):
            node = An[x + ioff]
            fd[x][0] = fd[x - 1][0] + _remove_cost(node)
            partial_ops[x][0] = partial_ops[x - 1][0] + [{
                "type": "delete", "path": node.get_path(),
                "current": node.label, "new": None,
            }]

        for y in range(1, n):
            node = Bn[y + joff]
            fd[0][y] = fd[0][y - 1] + _insert_cost(node)
            partial_ops[0][y] = partial_ops[0][y - 1] + [{
                "type": "insert", "path": node.get_path(),
                "current": None, "new": node.label,
            }]

        for x in range(1, m):
            for y in range(1, n):
                n1 = An[x + ioff]
                n2 = Bn[y + joff]

                if Al[i] == Al[x + ioff] and Bl[j] == Bl[y + joff]:
                    c_del = fd[x - 1][y] + _remove_cost(n1)
                    c_ins = fd[x][y - 1] + _insert_cost(n2)
                    c_upd = fd[x - 1][y - 1] + _update_cost(n1, n2)
                    costs = [c_del, c_ins, c_upd]
                    idx = costs.index(min(costs))
                    fd[x][y] = costs[idx]
                    if idx == 0:
                        op = {"type": "delete", "path": n1.get_path(),
                              "current": n1.label, "new": None}
                        partial_ops[x][y] = partial_ops[x - 1][y] + [op]
                    elif idx == 1:
                        op = {"type": "insert", "path": n2.get_path(),
                              "current": None, "new": n2.label}
                        partial_ops[x][y] = partial_ops[x][y - 1] + [op]
                    else:
                        op_type = "match" if fd[x][y] == fd[x - 1][y - 1] else "update"
                        op = {"type": op_type, "path": n1.get_path(),
                              "current": n1.label, "new": n2.label}
                        partial_ops[x][y] = partial_ops[x - 1][y - 1] + [op]
                    treedists[x + ioff][y + joff] = fd[x][y]
                    operations[x + ioff][y + joff] = partial_ops[x][y]
                else:
                    p = Al[x + ioff] - 1 - ioff
                    q = Bl[y + joff] - 1 - joff
                    c_del = fd[x - 1][y] + _remove_cost(n1)
                    c_ins = fd[x][y - 1] + _insert_cost(n2)
                    c_sub = fd[p][q] + treedists[x + ioff][y + joff]
                    costs = [c_del, c_ins, c_sub]
                    idx = costs.index(min(costs))
                    fd[x][y] = costs[idx]
                    if idx == 0:
                        op = {"type": "delete", "path": n1.get_path(),
                              "current": n1.label, "new": None}
                        partial_ops[x][y] = partial_ops[x - 1][y] + [op]
                    elif idx == 1:
                        op = {"type": "insert", "path": n2.get_path(),
                              "current": None, "new": n2.label}
                        partial_ops[x][y] = partial_ops[x][y - 1] + [op]
                    else:
                        partial_ops[x][y] = (partial_ops[p][q]
                                             + operations[x + ioff][y + joff])

    for i in A.keyroots:
        for j in B.keyroots:
            treedist(i, j)

    return treedists[-1][-1], operations[-1][-1]
