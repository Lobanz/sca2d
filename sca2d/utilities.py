from lark.tree import Tree

def is_empty_arg(tree):
    return len(tree.children) == 0

def get_all_matching_subtrees(tree, tree_name):
    subtrees = []
    for child in tree.children:
        if isinstance(child, Tree):
            if child.data == tree_name:
                subtrees.append(child)
            subtrees += get_all_matching_subtrees(child, tree_name)
    return subtrees

def get_all_matching_tokens(tree, token):
    tokens = []
    for child in tree.children:
        if isinstance(child, Tree):
            tokens += get_all_matching_tokens(child, token)
        else:
            if child.type == token:
                tokens.append(child)
    return tokens

def get_all_tokens(tree):
    tokens = []
    for child in tree.children:
        if isinstance(child, Tree):
            tokens += get_all_tokens(child)
        else:
            tokens.append(child)
    return tokens