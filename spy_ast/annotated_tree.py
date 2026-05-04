class AnnotatedTree:
    """
    Post-order annotated tree for the Zhang-Shasha algorithm.
    Direct port from ast_error_detection — no changes to the algorithm.
    """

    def __init__(self, root, get_children):
        self.get_children = get_children
        self.root = root
        self.nodes = []
        self.ids = []
        self.lmds = []
        self.keyroots = []
        self.nodes_path = []
        self._build(root)

    def _build(self, node):
        self._id_counter = 0
        self._lmd_mapping = {}
        self._compute_post_order(node)
        self.keyroots = self._compute_keyroots()

    def _compute_post_order(self, node):
        children = self.get_children(node)
        lmd = None
        for child in children:
            child_lmd = self._compute_post_order(child)
            if lmd is None:
                lmd = child_lmd

        node_id = self._id_counter
        self._id_counter += 1
        self.nodes.append(node)
        self.nodes_path.append(node.get_path())
        self.ids.append(node_id)

        if lmd is None:
            lmd = node_id
        self.lmds.append(lmd)
        self._lmd_mapping[node_id] = lmd
        return lmd

    def _compute_keyroots(self):
        lmd_to_index = {}
        for index, lmd in enumerate(self.lmds):
            lmd_to_index[lmd] = index
        return sorted(lmd_to_index.values())
