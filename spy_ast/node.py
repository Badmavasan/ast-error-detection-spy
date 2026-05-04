import collections


class Node:
    """
    Generic labeled tree node compatible with the Zhang-Shasha algorithm.
    Identical contract to the ast_error_detection Node, ported here so this
    library has no external dependency on that package.
    """

    def __init__(self, label, children=None, parent=None, index=None):
        self.label = label
        self.children = []
        self.parent = parent
        self.index = index

        if children is not None:
            for idx, child in enumerate(children):
                child.parent = self
                child.index = idx
                self.children.append(child)

    # ------------------------------------------------------------------
    # Tree navigation
    # ------------------------------------------------------------------

    @staticmethod
    def get_children(node):
        if node is None:
            return []
        if isinstance(node, list):
            return node
        if hasattr(node, "children"):
            return node.children
        if callable(node):
            return node()
        return []

    @staticmethod
    def get_parent(node):
        if node is not None and node.parent is not None:
            return node.parent.label
        return None

    def get_label(self):
        return self.label

    def addkid(self, node, before=False):
        if before:
            self.children.insert(0, node)
        else:
            self.children.append(node)
        node.parent = self
        for idx, child in enumerate(self.children):
            child.index = idx
        return self

    def get(self, label):
        if self.label == label:
            return self
        for c in self.children:
            if label in c:
                return c.get(label)
        return None

    def iter(self):
        queue = collections.deque([self])
        while queue:
            n = queue.popleft()
            for c in n.children:
                queue.append(c)
            yield n

    def get_path(self):
        path = []
        node = self
        while node is not None:
            label = node.label
            if node.parent:
                label = f"{label}[{node.index}]"
            path.insert(0, label)
            node = node.parent
        return path

    # ------------------------------------------------------------------
    # Dunder methods
    # ------------------------------------------------------------------

    def __contains__(self, b):
        if isinstance(b, str) and self.label == b:
            return 1
        if not isinstance(b, str) and self.label == b.label:
            return 1
        if isinstance(b, str) and self.label != b:
            return sum(b in c for c in self.children)
        if not isinstance(b, str) and self.label != b.label:
            return sum(b in c for c in self.children)
        raise TypeError(f"Object {b!r} is not str or Node")

    def __eq__(self, other):
        if other is None or not isinstance(other, Node):
            return False
        return self.label == other.label

    def __ne__(self, other):
        return not self.__eq__(other)

    def __repr__(self):
        return f"<Node {self.label!r}>"

    def __str__(self):
        s = f"{len(self.children)}:{self.label}"
        return "\n".join([s] + [str(c) for c in self.children])
