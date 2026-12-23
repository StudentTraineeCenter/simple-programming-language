from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from interpreter import Interpreter
from lexer import Lexer
from parser import Parser


class InterpreterTests(unittest.TestCase):
    def run_program(self, code: str, interpreter: Interpreter | None = None) -> Interpreter:
        interpreter = interpreter or Interpreter()
        self.assertTrue(interpreter.start(code))
        for _ in range(1000):
            if not interpreter.step():
                break
        else:
            self.fail("Program did not finish within 1000 execution steps")
        return interpreter

    def test_empty_program_and_empty_print(self):
        interpreter = self.run_program("")
        self.assertEqual(interpreter.drain_output(), [])

        interpreter = self.run_program("print()")
        self.assertEqual(interpreter.drain_output(), [("", "black")])

    def test_print_separates_values_and_formats_constants(self):
        interpreter = self.run_program('print("hello", 3, true, false)')
        self.assertEqual(interpreter.drain_output(), [("hello 3 true false", "black")])

    def test_comments_and_hash_inside_string(self):
        interpreter = self.run_program(
            'print("# is text") # trailing comment\n'
            "# comment-only line\n"
            "print(2)"
        )
        self.assertEqual(interpreter.drain_output(), [("# is text", "black"), ("2", "black")])

    def test_variables_have_typed_defaults_and_can_be_reassigned(self):
        interpreter = self.run_program(
            "str text\n"
            "int count\n"
            "bool ready\n"
            'print(text, count, ready)\n'
            'text = "done"\n'
            "count = 4\n"
            "ready = true\n"
            "print(text, count, ready)"
        )
        self.assertEqual(
            interpreter.drain_output(),
            [(" 0 false", "black"), ("done 4 true", "black")],
        )

    def test_arithmetic_concatenation_and_precedence(self):
        interpreter = self.run_program(
            'print(1 + 2 * 3, (1 + 2) * 3, 10 // 3, 10 % 3, "a" + "b", '
            "-2, -(1 + 2), 5 + -2, 5 - -2)"
        )
        self.assertEqual(interpreter.drain_output(), [("7 9 3 1 ab -2 -3 3 7", "black")])

    def test_comparison_and_boolean_operators(self):
        interpreter = self.run_program(
            "print(1 < 2, 1 <= 1, 2 > 1, 2 >= 2, 2 == 2, 1 != 2, "
            "true && false, true || false, !false)"
        )
        self.assertEqual(
            interpreter.drain_output(),
            [("true true true true true true false true true", "black")],
        )

    def test_typed_assignment_and_invalid_arithmetic_report_errors(self):
        for source in [
            "int value = true",
            "int value\nvalue = false",
            'print("text" - 1)',
            "print(true + 1)",
            "print(1 == true)",
            "print(1 / 2)",
            "print(missing)",
        ]:
            with self.subTest(source=source):
                interpreter = Interpreter()
                if interpreter.start(source):
                    for _ in range(10):
                        if not interpreter.step():
                            break
                self.assertTrue(interpreter.drain_output())

    def test_variables_are_case_sensitive_and_builtin_names_are_reserved(self):
        interpreter = self.run_program("int Value = 1\nint value = 2\nprint(Value, value)")
        self.assertEqual(interpreter.drain_output(), [("1 2", "black")])

        interpreter = Interpreter()
        self.assertTrue(interpreter.start("int print"))
        self.assertFalse(interpreter.step())
        self.assertIn("already defined", interpreter.drain_output()[0][0])

    def test_documented_identifier_forms_are_accepted(self):
        interpreter = self.run_program(
            "int _leading = 7\n"
            "int value2 = 42\n"
            "int Value = 1\n"
            "print(_leading, value2, Value)"
        )
        self.assertEqual(interpreter.drain_output(), [("7 42 1", "black")])

    def test_assignment_to_special_underscore_is_ignored(self):
        interpreter = self.run_program("_ = 3\nprint(1)")
        self.assertEqual(interpreter.drain_output(), [("1", "black")])

    def test_if_else_selects_one_branch(self):
        interpreter = self.run_program(
            'if 2 > 1:\n'
            '  print("then")\n'
            'else:\n'
            '  print("else")'
        )
        self.assertEqual(interpreter.drain_output(), [("then", "black")])

    def test_elif_chains_and_falls_through_to_else(self):
        interpreter = self.run_program(
            'if false:\n'
            '  print("if")\n'
            'elif false:\n'
            '  print("first elif")\n'
            'elif true:\n'
            '  print("second elif")\n'
            'else:\n'
            '  print("else")'
        )
        self.assertEqual(interpreter.drain_output(), [("second elif", "black")])

    def test_for_range_is_exclusive_and_counter_is_scoped(self):
        interpreter = self.run_program(
            "for i from 1 to 4:\n"
            "  print(i)"
        )
        self.assertEqual(
            interpreter.drain_output(),
            [("1", "black"), ("2", "black"), ("3", "black")],
        )
        self.assertNotIn("i", interpreter.variables)

    def test_for_range_with_default_start_and_empty_range(self):
        interpreter = self.run_program(
            "for i to 3:\n"
            "  print(i)\n"
            "for j from 2 to 2:\n"
            '  print("unreachable")'
        )
        self.assertEqual(
            interpreter.drain_output(),
            [("0", "black"), ("1", "black"), ("2", "black")],
        )

    def test_down_and_step_are_identifiers_and_ranges_always_advance_by_one(self):
        interpreter = self.run_program(
            "int down = 2\n"
            "int step = 3\n"
            "for i from 0 to 3:\n"
            "  print(i)\n"
            "print(down, step)"
        )
        self.assertEqual(
            interpreter.drain_output(),
            [("0", "black"), ("1", "black"), ("2", "black"), ("2 3", "black")],
        )

        loop = Parser.parse(Lexer.parse_string("for i to 1:\n  print(i)").tokenize())[0]
        self.assertFalse(hasattr(loop, "step"))

        interpreter = Interpreter()
        self.assertFalse(interpreter.start("for i down from 3 to 0:\n  print(i)"))

    def test_while_loop_counter_increments_and_is_scoped(self):
        interpreter = self.run_program(
            "for i while i < 3:\n"
            "  print(i)"
        )
        self.assertEqual(
            interpreter.drain_output(),
            [("0", "black"), ("1", "black"), ("2", "black")],
        )
        self.assertNotIn("i", interpreter.variables)

    def test_while_loop_without_counter_and_underscore_read_error(self):
        interpreter = self.run_program(
            "for _ while !is_wall():\n"
            "  forward()",
            Interpreter(width=2, height=1),
        )
        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (1, 0))

        interpreter = self.run_program(
            "for _ while true:\n"
            "  print(_)"
        )
        self.assertIn("Undefined variable: _", interpreter.drain_output()[0][0])

    def test_continue_and_break_affect_current_loop(self):
        interpreter = self.run_program(
            "for i to 5:\n"
            "  if i == 1:\n"
            "    continue\n"
            "  if i == 3:\n"
            "    break\n"
            "  print(i)"
        )
        self.assertEqual(interpreter.drain_output(), [("0", "black"), ("2", "black")])

    def test_continue_and_break_work_in_while_loops(self):
        interpreter = self.run_program(
            "for i while i < 5:\n"
            "  if i == 1:\n"
            "    continue\n"
            "  if i == 3:\n"
            "    break\n"
            "  print(i)"
        )
        self.assertEqual(interpreter.drain_output(), [("0", "black"), ("2", "black")])

    def test_user_function_definitions_and_return_are_rejected(self):
        for source in [
            "def int double(int value):\n  return value * 2",
            "return 1",
        ]:
            with self.subTest(source=source):
                interpreter = Interpreter()
                self.assertFalse(interpreter.start(source))
                self.assertTrue(interpreter.drain_output())

    def test_user_function_calls_are_rejected_but_builtin_calls_still_work(self):
        for source in ["double(2)", "print(double(2))"]:
            with self.subTest(source=source):
                interpreter = Interpreter()
                self.assertFalse(interpreter.start(source))
                self.assertTrue(interpreter.drain_output())

        interpreter = self.run_program("forward()\nprint(is_wall())")
        self.assertEqual(interpreter.drain_output(), [("false", "black")])
        self.assertEqual(interpreter.robot_x, 1)

    def test_every_builtin_name_is_reserved_for_variables(self):
        for name in ("print", "forward", "turn", "pickup", "place", "is_wall", "is_border", "is_rock"):
            with self.subTest(name=name):
                interpreter = self.run_program(f"int {name}")
                self.assertIn("already defined", interpreter.drain_output()[0][0])

    def test_null_is_not_a_printable_expression(self):
        interpreter = self.run_program("print(null)")
        self.assertIn("Undefined variable: null", interpreter.drain_output()[0][0])

    def test_null_is_not_a_valid_variable_value(self):
        interpreter = self.run_program("int value = null")
        self.assertIn("Undefined variable: null", interpreter.drain_output()[0][0])

    def test_world_actions_and_render_coordinates_are_exposed(self):
        interpreter = self.run_program(
            "place()\n"
            "print(is_rock())\n"
            "turn()\n"
            "forward()"
        )

        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (0, 1))
        self.assertIn(("rock", 0, 0), list(interpreter.objects()))
        self.assertIn(("robot", 0, 1), list(interpreter.objects()))
        self.assertEqual(interpreter.drain_output(), [("true", "black")])

    def test_wall_blocks_motion_and_is_not_reported_as_map_border(self):
        interpreter = Interpreter(width=3, height=1)
        self.assertTrue(interpreter.start("print(is_wall(), is_border())\nforward()"))
        interpreter.grid[1][0] = 1
        while interpreter.step():
            pass

        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (0, 0))
        self.assertIn(("wall", 1, 0), list(interpreter.objects()))
        self.assertEqual(
            interpreter.drain_output(),
            [
                ("true false", "black"),
                ("Cannot move forward, wall in the way!", "orange"),
            ],
        )

    def test_pickup_and_invalid_place_actions_report_warnings(self):
        interpreter = self.run_program("pickup()\nplace()\nplace()\npickup()\npickup()")
        self.assertEqual(
            interpreter.drain_output(),
            [
                ("No rock to pick up here!", "orange"),
                ("A rock is already placed here!", "orange"),
                ("No rock to pick up here!", "orange"),
            ],
        )
        self.assertEqual(interpreter.grid[0][0], 0)

    def test_turning_four_times_restores_original_direction(self):
        interpreter = self.run_program("turn()\nturn()\nturn()\nturn()\nforward()")
        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (1, 0))

    def test_blocked_move_is_reported_without_moving_robot(self):
        interpreter = self.run_program(
            "forward()\n"
            "forward()\n"
            "print(is_wall(), is_border())",
            Interpreter(width=2, height=1),
        )

        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (1, 0))
        self.assertEqual(
            interpreter.drain_output(),
            [
                ("Cannot move forward, wall in the way!", "orange"),
                ("true true", "black"),
            ],
        )

    def test_parse_errors_are_available_without_gui(self):
        interpreter = Interpreter()

        self.assertFalse(interpreter.start("print("))
        self.assertTrue(interpreter.drain_output())

    def test_debug_snapshots_are_replaced_on_each_run(self):
        with TemporaryDirectory() as temp_dir, patch(
            "interpreter.DEBUG_OUTPUT_DIRECTORY",
            Path(temp_dir),
        ):
            interpreter = Interpreter()
            tokens_path = Path(temp_dir) / "tokens.txt"
            ast_path = Path(temp_dir) / "ast.txt"

            self.assertTrue(interpreter.start("int count = 3\nprint(count)"))
            self.assertIn("count", tokens_path.read_text(encoding="utf-8"))
            self.assertIn("VariableDeclaration", ast_path.read_text(encoding="utf-8"))

            self.assertTrue(interpreter.start('print("new run")'))
            self.assertNotIn("count", tokens_path.read_text(encoding="utf-8"))
            self.assertIn("new run", tokens_path.read_text(encoding="utf-8"))
            self.assertNotIn("VariableDeclaration", ast_path.read_text(encoding="utf-8"))

            self.assertFalse(interpreter.start("print("))
            self.assertNotEqual(tokens_path.read_text(encoding="utf-8"), "")
            self.assertEqual(ast_path.read_text(encoding="utf-8"), "")

    def test_runtime_errors_include_source_line_and_stop_execution(self):
        interpreter = self.run_program("int value = 1\nprint(missing)\nprint(2)")
        messages = interpreter.drain_output()
        self.assertEqual(len(messages), 1)
        self.assertIn("(line 2)", messages[0][0])
        self.assertIn("^", messages[0][0])
        self.assertIn("declare it before use", messages[0][0])
        self.assertEqual((interpreter.robot_x, interpreter.robot_y), (0, 0))

    def test_type_errors_explain_the_language_types_and_a_fix(self):
        interpreter = self.run_program("print(true + 1)")
        message = interpreter.drain_output()[0][0]
        self.assertIn("bool (true or false)", message)
        self.assertIn("check that both values", message)

        interpreter = self.run_program("if 1:\n  print(1)")
        message = interpreter.drain_output()[0][0]
        self.assertIn("expected bool", message)
        self.assertIn("use true or false", message)

    def test_errors_while_preparing_control_flow_are_reported(self):
        for source in [
            "if 1:\n  print(1)",
            "for i from missing to 1:\n  print(i)",
        ]:
            with self.subTest(source=source):
                interpreter = Interpreter()
                self.assertTrue(interpreter.start(source))
                self.assertFalse(interpreter.step())
                message = interpreter.drain_output()[0][0]
                self.assertIn("Error:", message)
                self.assertIn("(line 1)", message)


if __name__ == "__main__":
    unittest.main()
