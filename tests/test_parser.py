"""Testing simple parsing examples"""

import unittest
from sca2d import ScadParser


class ParserTestCase(unittest.TestCase):
    """Simple parsing example. Not real-world scripts"""

    def setUp(self):
        """On setup a ScadParser is setup up for all unit tests"""
        self.parser = ScadParser()

    def test_empty(self):
        """Tests an empty file"""
        self.parser.parse("")

    def test_assignment(self):
        """Tests simple assignment, currently only fails if there is a
        parse error"""
        self.parser.parse("a = 1 + 1 / 2;")

    def test_empty_scope(self):
        """Tests simple assignment, currently only fails if there is a
        parse error"""
        self.parser.parse("a = 1 + 1 / 2;\n{}")

    def test_module_chain(self):
        """Parse modules chained together in different ways."""
        tree = self.parser.parse("foo(a,b)bar();")
        tree2 = self.parser.parse("foo(a,b){bar();}")
        self.assertEqual(tree, tree2)

    def test_module_definition(self):
        """Check different ways of defining a module parse
        and incorrect ones don't"""
        tree = self.parser.parse("module bar(){cube([1,2,3]);}")
        self.assertIn("module_def", tree.pretty())

        tree = self.parser.parse("modulebar(){cube([1,2,3]);}")
        self.assertNotIn("module_def", tree.pretty())

    def test_digit_starting_identifier(self):
        """Identifiers may start with digits in OpenSCAD (e.g. 6led_camera_dict).
        The lexer must not split them as NUMBER + VARIABLE."""
        self.parser.parse("x = 6led_camera_dict();")
        self.parser.parse('x = ["6led", 6led_camera_dict()];')
        self.parser.parse("y = 2led + 3px;")

    def test_echo_as_module_call(self):
        """echo() must parse as a regular module call in every statement context."""
        self.parser.parse("echo(1);")
        self.parser.parse('echo("hello");')
        self.parser.parse('if (true) echo("hello");')
        self.parser.parse("for (i=[1,2]) echo(i);")
        self.parser.parse("module foo(x){ echo(x); }")

    def test_echo_func_expr(self):
        """echo(msg) expr -- the pass-through form -- must parse in all positions
        where an expression is valid: function body, let assignment, let body."""
        # function body
        self.parser.parse('function foo() = echo("msg") 5;')
        # let assignment value
        self.parser.parse('x = let(i = echo("i") 1) i + 1;')
        # let body expression
        self.parser.parse(
            'function bar() = let(i=echo("i")1, j=echo("j")2) echo("result") i+j;'
        )
        # echo with no following expression (standalone, like assert)
        self.parser.parse('x = true ? echo("warn") : 1;')

    def test_assert_as_module_call(self):
        """assert() must parse as a regular module call as well as inline."""
        self.parser.parse('assert(x > 0, "error");')
        self.parser.parse("module foo(x){ assert(x > 0); }")
        # inline assert_func_expr: assert(cond, msg) following_expr
        self.parser.parse('y = assert(x > 0, "err") x + 1;')

    def test_assert_func_expr_without_following_expr(self):
        """assert(cond, msg) used as a standalone expression with no following
        expression -- the common pattern for assertion-in-ternary-arm:
            cond ? assert(false, "err") : value
        The grammar must not require an expression after assert()."""
        self.parser.parse('x = true ? assert(false, "err") : 1;')
        self.parser.parse('x = c ? assert(false, str("Unknown: ", name)) : name;')
        self.parser.parse('function f(x) = (x < 0) ? assert(false, "negative") : x;')

    def test_ternary_operator(self):
        """Ternary a ? b : c with various nesting and operator combinations."""
        self.parser.parse("x = a > b ? 1 : 2;")
        self.parser.parse("x = a ? b ? 1 : 2 : 3;")  # right-associative nesting
        self.parser.parse("x = a && b ? 1 : 0;")  # logical in condition
        self.parser.parse("x = a ? b + 1 : c * 2;")  # arithmetic in arms
        self.parser.parse("x = a == b ? true : false;")  # relational condition

    def test_operator_combinations_parse(self):
        """Arithmetic combinations all parse without error.
        This is a parse-acceptance test only: the old Earley grammar uses a flat
        N-ary arithmetic_operation (no precedence between + and *), while LALR
        uses a nested binary tree.  Structural precedence assertions for arithmetic
        live in test_arithmetic_before_relational and related tests below."""
        self.parser.parse("x = 1 + 2 * 3;")
        self.parser.parse("x = 2 ^ 3 * 4;")
        self.parser.parse("x = 2 ^ 3 ^ 4;")
        self.parser.parse("x = -2 ^ 3;")
        self.parser.parse("x = a && b || c && d;")

    def _expr_of(self, snippet):
        """Return the expression tree from a 'x = <expr>;' snippet."""
        return self.parser.parse(snippet).children[0].children[1]

    def test_ternary_has_lowest_precedence(self):
        """Ternary must be the outer node when combined with relational or logical."""
        # a > b ? 1 : 2  →  ternary( <relational>, 1, 2 )
        e = self._expr_of("x = a > b ? 1 : 2;")
        self.assertEqual(
            e.data, "ternary", "relational_operation must not be the outer node"
        )
        self.assertIn("relational_operation", e.pretty())

        # a && b ? 1 : 2  →  ternary( <logical>, 1, 2 )
        e = self._expr_of("x = a && b ? 1 : 2;")
        self.assertEqual(
            e.data, "ternary", "logical_operation must not be the outer node"
        )

    def test_ternary_right_associativity(self):
        """a ? b ? 1 : 2 : 3 must parse right-associatively as a ? (b?1:2) : 3."""
        e = self._expr_of("x = a ? b ? 1 : 2 : 3;")
        self.assertEqual(e.data, "ternary")
        # True-arm (children[1]) must itself be a ternary, not a plain value.
        self.assertEqual(
            e.children[1].data, "ternary", "ternary is not right-associative"
        )
        # False-arm (children[2]) must be the plain number 3.
        self.assertEqual(e.children[2].data, "number")

    def test_not_before_logical_and(self):
        """!a && b  →  logical_operation( not_expr(a), &&, b ): not binds tighter."""
        e = self._expr_of("x = !a && b;")
        self.assertEqual(
            e.data, "logical_operation", "not_expr must not be the outer node"
        )
        self.assertEqual(e.children[0].data, "not_expr")

    def test_relational_before_logical(self):
        """a > b && c > d  →  logical_operation( relational, &&, relational )."""
        e = self._expr_of("x = a > b && c > d;")
        self.assertEqual(
            e.data,
            "logical_operation",
            "relational_operation must not be the outer node",
        )
        self.assertEqual(e.children[0].data, "relational_operation")

    def test_arithmetic_before_relational(self):
        """a + b == c  →  relational_operation( arithmetic_operation, ==, c )."""
        e = self._expr_of("x = a + b == c;")
        self.assertEqual(
            e.data,
            "relational_operation",
            "arithmetic_operation must not be the outer node",
        )
        self.assertEqual(e.children[0].data, "arithmetic_operation")

    def test_arithmetic_before_logical(self):
        """a + b && c  →  logical_operation( arithmetic_operation, &&, c )."""
        e = self._expr_of("x = a + b && c;")
        self.assertEqual(
            e.data,
            "logical_operation",
            "arithmetic_operation must not be the outer node",
        )
        self.assertEqual(e.children[0].data, "arithmetic_operation")

    def test_use_include_filename(self):
        """use and include with typical real-world filename patterns."""
        self.parser.parse("use <MCAD/involute_gears.scad>")
        self.parser.parse("include <../libs/utilities.scad>")
        self.parser.parse("use <./cameras/camera.scad>")
        self.parser.parse("use <lib.scad>")

    def test_lc_each(self):
        """List comprehension each keyword (no trailing space in 'each')."""
        self.parser.parse("x = [each [1,2,3]];")
        self.parser.parse("x = [each v];")
        self.parser.parse("x = [for (i=[1,2]) each i];")

    def test_lc_let_vs_let_expr(self):
        """let inside a list comprehension must bind correctly as lc_let_expr,
        allowing list-comprehension expressions (e.g. nested if) in its body."""
        self.parser.parse("x = [for (i=[1,2]) let(j=i*2) j];")
        self.parser.parse("x = [for (i=[1,2,3]) let(a=i, b=a+1) if (b>2) b];")
        self.parser.parse("x = [if (true) let(a=1) a else 0];")

    def test_lc_if_empty_else(self):
        """List comprehension if with an empty else should parse;
        the analyser is responsible for flagging it (E3004)."""
        self.parser.parse("x = [if (true) 1 else];")
        self.parser.parse("x = [for (i=[0:5]) if (i%2==0) i else];")

    def test_empty_list_items(self):
        """Empty items inside a list and trailing commas must parse."""
        self.parser.parse("x = [1,,2];")
        self.parser.parse("x = [1,2,];")
        self.parser.parse("x = [,];")
