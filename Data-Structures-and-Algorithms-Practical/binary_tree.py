class TreeNode:
    def __init__(self, business):
        self.business = business
        self.left = None
        self.right = None


class BinaryTree:
    def __init__(self):
        self.root = None
        self.node_count = 0

    def create_tree(self, business_data):
        if not business_data:
            self.root = None
            self.node_count = 0
            return

        nodes = [TreeNode(business) for business in business_data]

        self.root = nodes[0]
        self.node_count = len(nodes)

        for i in range(len(nodes)):
            left_index = 2 * i + 1
            right_index = 2 * i + 2

            if left_index < len(nodes):
                nodes[i].left = nodes[left_index]

            if right_index < len(nodes):
                nodes[i].right = nodes[right_index]

    def inorder(self, node, result=None):
        if result is None:
            result = []

        if node is not None:
            self.inorder(node.left, result)
            result.append(node.business)
            self.inorder(node.right, result)

        return result

    def preorder(self, node, result=None):
        if result is None:
            result = []

        if node is not None:
            result.append(node.business)
            self.preorder(node.left, result)
            self.preorder(node.right, result)

        return result

    def postorder(self, node, result=None):
        if result is None:
            result = []

        if node is not None:
            self.postorder(node.left, result)
            self.postorder(node.right, result)
            result.append(node.business)

        return result
