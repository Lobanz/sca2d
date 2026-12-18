"""Testing simple parsing examples"""

import unittest
from sca2d import Analyser

DOCS_IGNORE_LIST = ["I4001", "I4002", "I4003"]


class AnalyserTestCase(unittest.TestCase):
    """Test analyser on simple scripts"""

    def setUp(self):
        """On setup a ScadParser is setup up for all unit tests"""
        self.analyser = Analyser()

    def test_warn_empty(self):
        """Check that a file with no scad code warns"""
        snippets = ["", "    ", "/*This is only a comment*/"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I0006"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "W1003")

    def test_assignment(self):
        """Check assignment works as expected"""
        snippet = "a = 1 + 1 / 2;"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_if_else_parsing_differences(self):
        """Check that if and if-else statements are correctly parsed with Lark optional groups"""
        snippets = [
            "if (true) echo(1);",
            "if (true) echo(1); else echo(2);",
            "if (true) echo(1); else if (true) echo(2); else echo(3);",
            "if (true) ; else ;",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST
                )
                self.assertEqual(success, 1)
                self.assertEqual(len(messages), 0)

    def test_scientific_notation(self):
        """Check assignment works as expected"""
        snippet = "cube([1e-2, 1, 1]);"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_extra_semicolon(self):
        """Check assignment works as expected"""
        snippet = "a = 1 + 1 / 2;;"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "I0001")

    def test_pointless_scope(self):
        """Check assignment works as expected"""
        snippet = "{a = 1 + 1 / 2;}"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "I0002")

    def test_trailing_whitespace(self):
        """Check that for warnings from trailing white space"""
        snippets = [" \na=1;", "\n\na=1; ", "\na=1;\n "]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "I0006")

    def test_recursive_let_module_pass(self):
        """Check that you can use one let definition in the
        next one"""
        snippets = [
            "let (x = 1, y = x + 1)cube([x,y,y]);",
            "let (x = 1, y = x + 1)cube([y,y,y]);",
        ]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_recursive_let_module_fail(self):
        """Check let fails if the second definition is unknown"""
        success, messages = self.analyser.analyse_code(
            "let (x = 1, y = z + 1)cube([x,y,y]);", ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "E2001")

    def test_recursive_let_module_warn(self):
        """Check let warns if internal scope doesn't use all assigned vars"""
        success, messages = self.analyser.analyse_code(
            "let (x = 1, y = x + 1)cube([x,x,x]);", ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "W2007")

    def test_sequential_assignment_for(self):
        """Check that you can use one for definition in the next one"""
        code = "for (d = [1,2],c = [d,1])echo(c);"
        success, messages = self.analyser.analyse_code(
            code, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_recursive_let_expression_pass(self):
        """This is a let expression which not a let module as they are
        parse differently"""
        snippets = ["echo(let (x = 1, y = x + 1) y+3);"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_list_comp_variable_usage(self):
        """Check variable usage is recognised inside a list comprehension"""
        snippets = [
            "a=3; dims = [for (d = [1,2,3]) d*a]; for (dim = dims) cube([10/dim,dim,dim]);",
            "echo([for (d = [1,2],c = [d,1]) c]);",
            "echo([for (d = [1,2,3]) d*d]);",
            "echo([each [1,2,5]]);",
            "echo([if (1==2) 4]);",
            "echo([if (1==2) 3 else 5]);",
            "echo([for (a = 0, b = a+1;b < 1000;x = a + b, a = b, b = x) a]);",
            "echo([for (i = [1,2]) let(j = i*2) j*i ]);",
            'echo([for (i = [0:20]) if (i%3==1) "a" else "b"]);',
        ]

        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I1002", "I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_list_comp_else_without_expr(self):
        """Check an error is thrown if a list comprehension else has no expression"""
        snippets = [
            "echo([if (1==2) 3 else]);",
            'echo([for (i = [0:20]) if (i%3==1) "a" else]);',
        ]

        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I1002", "I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "E3004")

    def test_function_definition(self):
        """Test function definitions work correctly"""
        snippets = ["function A() = let(a = [1,1],b = [for (i=a) i]) b;echo(A());"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I1002"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_inline_assert_with_complex_expr(self):
        """Test assert statements within complex expressions"""
        snippets = [
            'a=[1,2];echo(assert(is_list(a), "msg")let(b = a+[1,1], c = [for (i = b) if (i>2) 0 else a]) c+1);',
            'a=[1,2,3];z=let(b = [for (i = a) assert(i<4, "msg") i+1 ])b;echo(z);',
        ]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_assert_standalone_in_ternary_arm(self):
        """assert(cond, msg) used as the sole expression in a ternary arm
        (no following expression) must parse and be analysed correctly.
        This is the pattern: condition ? assert(false, msg) : fallback"""
        # Basic case -- no analysis errors expected
        snippets = [
            'x = true ? assert(false, "err") : 1;',
            'function f(x) = (x < 0) ? assert(false, "negative") : x;',
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(
                    success, 1, f"Failed for {snippet!r}: {[m.code for m in messages]}"
                )
                fatal = [m for m in messages if m.code.startswith("F")]
                self.assertEqual(fatal, [])

    def test_assert_standalone_in_ternary_arm_tracks_variables(self):
        """Variables referenced inside a standalone assert() arm must be
        recognised as used (no spurious W2007) and must be checked for
        definition (E2001 if actually undefined)."""
        # Defined variable used inside assert -- no errors
        ok_snippet = 'name="x"; x = true ? assert(false, str("bad: ", name)) : name;'
        success, messages = self.analyser.analyse_code(
            ok_snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        error_codes = [m.code for m in messages if m.code.startswith("E")]
        self.assertEqual(error_codes, [], f"Unexpected errors: {error_codes}")

        # Undefined variable inside assert -- must raise E2001
        bad_snippet = 'x = true ? assert(false, str("bad: ", undefined_var)) : 1;'
        success, messages = self.analyser.analyse_code(
            bad_snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertIn("E2001", [m.code for m in messages])

    def test_inline_assert_with_complex_expr_and_undefined_var(self):
        """Test assert statement in a complex expression does not affect undefined variables"""
        snippets = [
            'a=[1,2];echo(assert(is_list(a), "msg")let(b = a+[1,1], c = [for (i = b) if (i>2) 0 else a]) c+z);',
            'a=[1,2,3];z=let(b = [for (i = a) assert(i<4, "msg") i+k ])b;echo(z);',
        ]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "E2001")

    def test_functions_with_named_args(self):
        """Check that named arguments in functions are not recognised as used variables"""
        snippets = ["echo(sin(degrees=90));", "echo(sin(degrees=90)+2);"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_empty_arg_function_module(self):
        """Check that warning is generated if there is an empty argument in a function call"""
        snippets = [
            "cylinder(1,,2);",
            "cylinder(1,2,);",
            "echo(concat(1,2,,4));",
            "echo(concat(1,2,4,));",
        ]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "E0004")

    def test_empty_function_module(self):
        """Check that no argument in a function call is valid"""
        snippets = ["cube();"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_empty_item_list(self):
        """Check that an error us generated if a list has a missing item"""
        snippets = ["a = [1,,2];"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "E0005")

    def test_empty_list_and_trailing_comma(self):
        """Check that the missing item error is not generated for an empty list or trailing comma"""
        snippets = ["a = [];", "a = [1,2,];"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_attributes(self):
        """Check that using .x, .y or .z attributed do not cause errors to be thrown"""
        snippets = ["a = [1,2,3];b=a.x;"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_object_attributes(self):
        """Check any attribute name is accepted: objects allow member access by key"""
        snippets = ["function f(c) = c.eps;", "function g() = 1;\nb = g().d;"]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_call_on_expression(self):
        """Check calling the value of an expression, not just a named function"""
        snippets = [
            "s = [1, function (v) v * 2];\necho(s[1](3));",
            "function f(a) = function (b) a + b;\necho(f(1)(2));",
            "echo((function (x) x)(3));",
            "g = [[function (x) x]];\necho(g[0][0](1));",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_call_on_expression_tracks_variables(self):
        """Check variables in the callee and arguments of an expression call are tracked"""
        snippet = "s = [function (v) v];\necho(s[0](undefined_arg));"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages], ["E2001"])

    def test_parenthesised_list_comp_element(self):
        """Check a list comprehension element can be wrapped in parentheses"""
        snippets = [
            "l = [[1], 2];\nx = [for (a = l) if (is_list(a)) (each a) else a];",
            "x = [for (i = [0:2]) (for (j = [0:1]) i + j)];",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_c_style_for_empty_lists(self):
        """Check a c-style list comprehension for may omit its init or update list"""
        snippets = [
            "function f(l) = [for (; is_list(l) && len(l) > 0; l = l[0]) len(l)];",
            "x = [for (i = 0; i < 3;) i];",
            "x = [for (i = 0; i < 3; i = i + 1) i];",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_module_let_then_assert_or_echo(self):
        """Check a module-level let can be followed by assert or echo module calls"""
        snippets = [
            "module m() let(a = 1) assert(a > 0) cube(a);",
            'module m() let(a = 1) let(b = 2) assert(a < b, "x") cube(a);',
            "module m() let(a = 1) echo(a) cube(a);",
            'x = let(a = 1) assert(a > 0, "x") a;',
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001", "I0004"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_multiline_string(self):
        """Check a string literal may contain a raw newline"""
        snippets = ['echo(str("a\nb"));', 'echo("q\\"x\nz");']
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_invalid_attribute_on_list_literal(self):
        """Check E2004 is raised for an attribute other than .x .y or .z on a list literal"""
        snippet = "b = [1, 2, 3].d;"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages], ["E2004"])
        self.assertEqual((messages[0].line, messages[0].column), (1, 15))

    def test_valid_attribute_on_list_literal(self):
        """Check .x .y and .z on a list literal raise nothing"""
        snippet = "b = [1, 2, 3].y;"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_modified_call_in_for_and_let(self):
        """Check a modified call or bare block in a for or let body is analysed"""
        # The bare block is reported as pointless, which shows it was reached.
        cases = [
            ("for (i = [1:2]) %cube(i);", []),
            ("for (i = [1:2]) #cube(i);", []),
            ("intersection_for (i = [1:2]) !cube(i);", []),
            ("let (a = 1) *cube(a);", []),
            ("for (i = [1:2]) { cube(i); %sphere(i); }", []),
            ("for (i = [1:2]) { cube(i); { sphere(i); } }", ["I0002"]),
        ]
        for snippet, expected in cases:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I0003"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], expected)

    def test_modified_call_in_for_tracks_variables(self):
        """Check variables used in a modified call in a for body are still checked"""
        snippet = "for (i = [1:2]) %cube(j);"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I0003"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(sorted(m.code for m in messages), ["E2001", "W2007"])

    def test_call_arguments_checked_whatever_the_count(self):
        """Check misspelled and repeated arguments are reported even if the count is wrong"""
        definition = "module m(a, b, c = 1) cube(a + b + c);\n"
        cases = [
            # Count passes: unchanged behaviour.
            ("m(1, 2, cc = 5);", ["W3003"]),
            ("m(1, bb = 2);", ["W3003", "W3004"]),
            ("m(1, 2, a = 3);", ["W3005"]),
            # Too few: the misspelling is still reported; W3004 is not added.
            ("m(cc = 5);", ["W3002", "W3003"]),
            # Too many, with a positional past the last parameter.
            ("m(1, 2, 3, cc = 5);", ["W3001", "W3003"]),
            ("m(1, 2, 3, a = 5);", ["W3001", "W3005"]),
        ]
        for call, expected in cases:
            with self.subTest(call=call):
                success, messages = self.analyser.analyse_code(
                    definition + call, ignore_list=DOCS_IGNORE_LIST
                )
                self.assertEqual(success, 1)
                self.assertEqual(sorted(m.code for m in messages), expected)

    def test_function_literal(self):
        """Check that a function literal can be declared and used"""
        snippet = "double = function(x) x*2;echo(double(3));"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_caret_power(self):
        """Check that a ^ symbol can be used for power"""
        snippet = "echo(3^3);"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_redefine_variable_within_scope(self):
        """Check that a warning if thrown if variable is redefined within scope"""
        snippet = "a=1;a=2;"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "W2001")

    def test_redefine_outer_variable_in_module_def(self):
        """Check that a warning if thrown if variable is redefined by a module definition"""
        snippets = [
            "foo=1;\nmodule bar(){foo=2;cube(foo);}",
            "foo=1;\nmodule bar(foo=2){cube(foo);}",
        ]
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].code, "W2002")

    def test_redefine_module_inputs_within_scope(self):
        """
        Check that a warning is thrown if redefining inputs within a module definition
        unless is keyword that defaults to undef
        """
        snippets_with_code = [
            ["module bar(foo){cube(foo);}", None],
            ["module bar(foo){foo=2;cube(foo);}", "W2013"],
            ["module bar(foo=4){foo=2;cube(foo);}", "W2014"],
            ["module bar(foo=undef){foo=2;cube(foo);}", None],
        ]
        for snippet, code in snippets_with_code:
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            if code is None:
                self.assertEqual(len(messages), 0)
            else:
                self.assertEqual(len(messages), 1)
                self.assertEqual(messages[0].code, code)

    def _base_test_module_call_arguments(self, module_def_code, calls_with_codes):
        for call, codes in calls_with_codes:
            snippet = module_def_code + call
            success, messages = self.analyser.analyse_code(
                snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), len(codes))
            message_codes = [msg.code for msg in messages]
            for code in codes:
                self.assertIn(code, message_codes)

    def test_module_call_arguments1(self):
        """
        Check that a warning is thrown if redefining inputs within a module definition
        unless is keyword that defaults to undef
        """
        module_def_code = "module bar(foo=2){cube(foo);}"

        calls_with_codes = [
            ["bar();", []],
            ["bar(22);", []],
            ["bar(foo=22);", []],
            ["bar(22, 44);", ["W3001"]],
            ["bar(boo=22);", ["W3003"]],
        ]

        self._base_test_module_call_arguments(module_def_code, calls_with_codes)

    def test_module_call_arguments2(self):
        """
        Check that a warning is thrown if redefining inputs within a module definition
        unless is keyword that defaults to undef
        """
        module_def_code = "module bar(foo){cube(foo);}"

        calls_with_codes = [
            ["bar();", ["W3002"]],
            ["bar(22);", []],
            ["bar(foo=22);", []],
            ["bar(22, 44);", ["W3001"]],
            ["bar(boo=22);", ["W3003", "W3004"]],
        ]

        self._base_test_module_call_arguments(module_def_code, calls_with_codes)

    def test_module_call_arguments3(self):
        """
        Check that a warning is thrown if redefining inputs within a module definition
        unless is keyword that defaults to undef
        """
        module_def_code = "module bar(foo, foo2=1){cube([foo, foo, foo2]);}"

        calls_with_codes = [
            ["bar();", ["W3002"]],
            ["bar(22);", []],
            ["bar(foo=22);", []],
            ["bar(22, 44);", []],
            ["bar(boo=22);", ["W3003", "W3004"]],
            ["bar(foo2=22);", ["W3004"]],
            ["bar(17, foo=22);", ["W3005"]],
        ]

        self._base_test_module_call_arguments(module_def_code, calls_with_codes)

    def test_leading_whitespace(self):
        """Check for leading whitespace on module and function definitions.

        Applies to top level definitions not scoped ones.
        """

        snippet_with_codes = [
            ["function a() = 3;", []],
            [" function a() = 3;", ["I0007"]],
            ["module a(){cube([1,1,1]);}", []],
            [" module a(){cube([1,1,1]);}", ["I0007"]],
            ["module a(){module b(){cube([1,1,1]);}b();}", []],
        ]

        for snippet, codes in snippet_with_codes:
            with self.subTest(msg=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I1002", "I3001"]
                )
                message_codes = [msg.code for msg in messages]
                self.assertEqual(success, 1)
                self.assertEqual(set(message_codes), set(codes))

    def test_debug_modifier(self):
        """Check for leading whitespace on module and function definitions.

        Applies to top level definitions not scoped ones.
        """

        snippet_with_codes = [
            ["cube([1,1,3]);cube([3,3,1]);", []],
            ["!cube([1,1,3]);cube([3,3,1]);", ["I0003"]],
            ["cube([1,1,3]);!cube([3,3,1]);", ["I0003"]],
            ["cube([1,1,3]);*cube([3,3,1]);", ["I0003"]],
            ["*cube([1,1,3]);cube([3,3,1]);", ["I0003"]],
            ["#cube([1,1,3]);cube([3,3,1]);", ["I0003"]],
            ["cube([1,1,3]);#cube([3,3,1]);", ["I0003"]],
            [r"cube([1,1,3]);%cube([3,3,1]);", ["I0003"]],
            [r"%cube([1,1,3]);cube([3,3,1]);", ["I0003"]],
        ]

        for snippet, codes in snippet_with_codes:
            with self.subTest(msg=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I1001", "I1002", "I3001"]
                )
                message_codes = [msg.code for msg in messages]
                self.assertEqual(success, 1)
                self.assertEqual(
                    set(message_codes), set(codes), f"Actual codes {message_codes}"
                )

    def test_digit_starting_identifier(self):
        """Identifiers that start with a digit (e.g. 6led_camera_dict) must parse and
        be treated as a single token, not split into NUMBER + VARIABLE."""
        # A function with a digit-starting name defined and called in the same snippet.
        snippet = "function 6pack(n) = n * 6; x = 6pack(3);"
        success, messages = self.analyser.analyse_code(
            snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        # 6pack is defined and used, so no undefined-variable/function errors expected.
        error_codes = [m.code for m in messages if m.code.startswith("E")]
        self.assertEqual(error_codes, [])

    def test_snapshot_builtins(self):
        """Check builtins added in OpenSCAD development snapshots are known"""
        snippets = [
            'o = object(a = 1); echo(has_key(o, "a"), is_object(o));',
            "echo(is_function(function (x) x));",
            "echo(fragments(r = 5));",
            'echo(fontmetrics(size = 10), textmetrics("a", size = 10));',
            "fill() { square(1); }",
            "echo($vpf, $parent_modules);",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(success, 1)
                self.assertEqual([m.code for m in messages], [])

    def test_echo_and_assert_as_builtin_module_calls(self):
        """echo() and assert() are built-in modules and must parse as ordinary module
        calls in any statement context without producing spurious analysis errors."""
        snippets = [
            'echo("hello");',
            "echo(x, y);",
            "x=1; echo(x);",
            "if (true) echo(42);",
            "for (i=[1,2,3]) echo(i);",
            'module foo(){ echo("inside"); }',
            "assert(true);",
            'assert(x > 0, "msg"); x=1;',
            'module bar(x){ assert(x > 0, "x must be positive"); }',
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(
                    success,
                    1,
                    f"Parse/analysis failed for {snippet!r}: "
                    f"{[m.code for m in messages]}",
                )

    def test_echo_func_expr(self):
        """echo(msg) expr -- the pass-through form where echo wraps a value and
        returns it -- must analyse without errors in all valid positions."""
        snippets = [
            # function body: echo wraps the return value
            ('function foo() = echo("result") 5;', []),
            # let assignment value: echo wraps an integer
            ('x = let(i = echo("i") 1) i + 1;', []),
            # let body expression: echo wraps the result
            ('function bar() = let(i=echo("a")1, j=echo("b")2) echo("sum") i+j;', []),
        ]
        for snippet, expected_codes in snippets:
            with self.subTest(snippet=snippet):
                success, messages = self.analyser.analyse_code(
                    snippet, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
                )
                self.assertEqual(
                    success, 1, f"Failed for {snippet!r}: {[m.code for m in messages]}"
                )
                self.assertEqual(
                    [m.code for m in messages],
                    expected_codes,
                    f"Unexpected messages for {snippet!r}",
                )

    def test_echo_func_expr_tracks_variables(self):
        """Variables used inside echo(args) and in the following expression
        must be recognised; undefined ones must produce E2001."""
        # All variables defined -- no errors
        ok = 'msg="hi"; x=1; y = echo(msg) x + 1;'
        success, messages = self.analyser.analyse_code(
            ok, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages if m.code.startswith("E")], [])

        # Undefined variable in the echo argument
        bad_arg = "y = echo(undefined_msg) 1;"
        success, messages = self.analyser.analyse_code(
            bad_arg, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertIn("E2001", [m.code for m in messages])

        # Undefined variable in the following expression
        bad_expr = 'y = echo("ok") undefined_val + 1;'
        success, messages = self.analyser.analyse_code(
            bad_expr, ignore_list=DOCS_IGNORE_LIST + ["I3001"]
        )
        self.assertEqual(success, 1)
        self.assertIn("E2001", [m.code for m in messages])
