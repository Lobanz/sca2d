from lark.tree import Tree
from sca2d.scadclasses import Variable

def is_empty_arg(tree):
    return len(tree.children) == 0

def is_termination(tree_or_token):
    if isinstance(tree_or_token, Tree):
        return False
    return tree_or_token.type == 'TERMINATION'

def get_vars_in_expr(expr):
    var_tokens = get_all_matching_tokens(expr , 'VARIABLE')
    return [Variable(token) for token in var_tokens]

def parse_assignment(assign_tree):
    assigned_var = Variable(assign_tree.children[0])
    expr = assign_tree.children[1]
    return assigned_var, get_vars_in_expr(expr)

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
