import unittest

from error import Error
from lexer import Lexer
from parser import Parser
from token_type import TokenType


class LexerTests(unittest.TestCase):
    def test_comments_blank_lines_and_case_sensitive_identifiers(self):
        statements = Lexer.parse_string(
            'int value2 = 1 # trailing comment\n'
            '\n'
            'int Value = 2\n'
        ).tokenize()

        self.assertEqual(len(statements), 2)
        self.assertEqual(
            [(token.type, token.value) for token in statements[0].tokens],
            [
                (TokenType.TYPE, "int"),
                (TokenType.IDENTIFIER, "value2"),
                (TokenType.ASSIGN, ""),
                (TokenType.INTEGER, "1"),
            ],
        )
        self.assertEqual(statements[1].tokens[1].value, "Value")

    def test_boolean_literals_and_removed_function_keywords_are_identifiers(self):
        keywords = Lexer.parse_string(
            "true false null def return str int bool if else elif for from to "
            "while down step continue break"
        ).tokenize()[0].tokens
        self.assertEqual(
            [token.type.name for token in keywords],
            [
                "IDENTIFIER", "IDENTIFIER", "IDENTIFIER", "IDENTIFIER", "IDENTIFIER", "TYPE", "TYPE", "TYPE",
                "IF", "ELSE", "ELIF", "FOR", "FROM", "TO", "WHILE", "IDENTIFIER", "IDENTIFIER",
                "CONTINUE", "BREAK",
            ],
        )

    def test_string_literals_preserve_hash_and_decode_supported_escapes(self):
        statements = Lexer.parse_string(r'print("# \"quoted\" \\ \n")').tokenize()
        self.assertEqual(statements[0].tokens[2].value, '# "quoted" \\ \n')

    def test_all_documented_operators_are_tokenized(self):
        tokens = Lexer.parse_string("= + - * // % > < >= <= == != ! && ||").tokenize()[0].tokens
        self.assertEqual(
            [token.type for token in tokens],
            [
                TokenType.ASSIGN,
                TokenType.PLUS,
                TokenType.MINUS,
                TokenType.STAR,
                TokenType.DOUBLESLASH,
                TokenType.PERCENT,
                TokenType.GREATER,
                TokenType.LESS,
                TokenType.GREATEREQUAL,
                TokenType.LESSEQUAL,
                TokenType.EQUAL,
                TokenType.NOT_EQUAL,
                TokenType.NOT,
                TokenType.AND,
                TokenType.OR,
            ],
        )

    def test_unterminated_strings_and_unknown_escapes_are_errors(self):
        for source in ['print("unfinished)', r'print("\q")', 'print("line\nbreak")']:
            with self.subTest(source=source):
                with self.assertRaises(Error):
                    Lexer.parse_string(source).tokenize()

    def test_unknown_characters_and_single_character_logical_operators_are_errors(self):
        for source in ["print(@)", "print(1 & 2)", "print(1 | 2)", "print(4 / 2)"]:
            with self.subTest(source=source):
                with self.assertRaises(Error):
                    Lexer.parse_string(source).tokenize()

    def test_odd_space_indentation_is_rejected(self):
        with self.assertRaises(Error):
            Lexer.parse_string("if true:\n print(1)").tokenize()

    def test_blocks_use_two_spaces_and_reject_tabs(self):
        statements = Lexer.parse_string("if true:\n  print(1)").tokenize()
        self.assertEqual(statements[1].indent, 1)

        with self.assertRaises(Error):
            Parser.parse(Lexer.parse_string("if true:\n    print(1)").tokenize())
        with self.assertRaises(Error):
            Lexer.parse_string("if true:\n\tprint(1)").tokenize()

    def test_integer_at_end_of_input_terminates_tokenization(self):
        statements = Lexer.parse_string("123").tokenize()
        self.assertEqual(statements[0].tokens[0].value, "123")


class ParserTests(unittest.TestCase):
    def test_empty_input_and_comments_parse_to_no_statements(self):
        tokens = Lexer.parse_string("\n# comment only\n").tokenize()
        self.assertEqual(Parser.parse(tokens), [])

    def test_nested_blocks_parse_and_execute(self):
        from interpreter import Interpreter

        interpreter = Interpreter()
        self.assertTrue(
            interpreter.start(
                "if true:\n"
                "  if false:\n"
                '    print("wrong")\n'
                "  else:\n"
                '    print("nested")'
            )
        )
        while interpreter.step():
            pass
        self.assertEqual(interpreter.drain_output(), [("nested", "black")])

    def test_missing_block_and_unbalanced_call_are_rejected(self):
        for source in ["if true:", "print(1"]:
            with self.subTest(source=source):
                with self.assertRaises(Exception):
                    Parser.parse(Lexer.parse_string(source).tokenize())

    def test_inconsistent_block_indentation_is_rejected(self):
        with self.assertRaises(Error):
            Parser.parse(
                Lexer.parse_string(
                    "if true:\n"
                    "  print(1)\n"
                    "    print(2)"
                ).tokenize()
            )


if __name__ == "__main__":
    unittest.main()
