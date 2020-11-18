from sca2d.scope import ScopeContents
from sca2d import utilities

class OuterScope(ScopeContents):
    def __init__(self, tree, filename):
        super().__init__(tree, None, top_level=True)
        self._filename = filename
        self._analyse_tree()
        self._print_messages()

    def _print_messages(self):
        for message in self.messages:
            line = message.tree.line
            column = message.tree.column
            code = message.code
            message_text = message.message
            print(f'{self._filename}:{line}:{column}: {code}: {message_text}')

    def _analyse_tree(self):
        """
        Perform full tree analysis for some simple things.
        """
        self._check_pointless_termination()
        self._check_pointless_scope()
        self._check_complicated_argument()

    def _check_pointless_termination(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_termination')
        for tree in subtrees:
            self._record_message(tree, "W0001", "Semicolon not required.")

    def _check_pointless_scope(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_scoped_block')
        for tree in subtrees:
            self._record_message(tree, "W0002", "Empty scope.")

    def _check_complicated_argument(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'arg')
        for tree in subtrees:
            tokens = utilities.get_all_tokens(tree)
            n_tokens = len(tokens)
            if n_tokens>=8:
                self._record_message(tree,
                                     "W1001",
                                     f"Overly complicated argument contains {n_tokens} tokens.")
