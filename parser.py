
from error import Error
from lexer import Lexer, Statement, Token
from syntax_tree import *
from token_type import OPERATOR_PRIORITY, TokenType


class Parser:
    def __init__(self, statements: list[Statement]):
        self.statements = statements
        if not statements: return

    @staticmethod
    def expect(tokens: list[Token], index: int, token_type: TokenType, enforce: bool = False) -> bool:
        if index >= len(tokens):
            if enforce: raise Error.from_token("Unexpected end of statement", tokens[-1])
            return False
        elif tokens[index].type != token_type:
            if enforce: raise Error.from_token(f"Expected {token_type.name}, got {tokens[index].type.name}", tokens[index])
            return False
        return True

    @staticmethod
    def parse_block(statements: list[Statement], parent_indent: int, header: Statement) -> list[Statement]:
        body = []
        expected_indent = parent_indent + 1

        if statements and statements[0].indent > parent_indent:
            if statements[0].indent != expected_indent:
                raise Error.from_token(
                    f"Invalid indentation at line {statements[0].ln}",
                    statements[0].tokens[0],
                )
            while statements and statements[0].indent > parent_indent:
                body.append(statements.pop(0))

        if not body:
            raise Error.from_token("Expected indented block after statement", header[-1])

        return body

    @staticmethod
    def parse_if(
        header: Statement,
        statements: list[Statement],
        save: bool = False,
        loop_depth: int = 0,
        inside_function: bool = False,
    ) -> IfStatement:
        if not Parser.expect(header.tokens, -1, TokenType.COLON, enforce=True):
            raise Error.from_token("Expected ':' after condition", header[-1])

        condition = Parser.parse_expression(header.tokens[1:-1])
        then_branch = Parser.parse(
            Parser.parse_block(statements, header.indent, header),
            save=save,
            loop_depth=loop_depth,
            inside_function=inside_function,
        )
        else_branch: list[SyntaxTreeNode] = []

        if statements and Parser.expect(statements[0].tokens, 0, TokenType.ELIF):
            next_header = statements.pop(0)
            else_branch = [Parser.parse_if(next_header, statements, save, loop_depth, inside_function)]
        elif statements and Parser.expect(statements[0].tokens, 0, TokenType.ELSE):
            else_header = statements.pop(0)
            if len(else_header.tokens) != 2 or else_header.tokens[1].type != TokenType.COLON:
                raise Error.from_token("Expected ':' after else", else_header[-1])
            else_branch = Parser.parse(
                Parser.parse_block(statements, else_header.indent, else_header),
                save=save,
                loop_depth=loop_depth,
                inside_function=inside_function,
            )

        return IfStatement(
            condition=condition,
            then_branch=then_branch,
            else_branch=else_branch,
            line_n=header[0].ln,
            column=header[0].cn,
            length=header[-1].cn + header[-1].len - header[0].cn,
        )

    @staticmethod
    def parse(
        statements: list[Statement],
        save: bool = False,
        loop_depth: int = 0,
        inside_function: bool = False,
    ) -> list[SyntaxTreeNode]:
        nodes: list[SyntaxTreeNode] = []
        if not statements:
            return nodes
        base_indent = statements[0].indent

        while statements:
            if not statements: break
            smt = statements.pop(0)

            if not smt: continue
            if smt.indent != base_indent:
                raise Error.from_token(
                    f"Invalid indentation at line {smt.ln}",
                    smt.tokens[0],
                )

            token = 0

            if Parser.expect(smt.tokens, token, TokenType.IF):
                nodes.append(Parser.parse_if(smt, statements, save, loop_depth, inside_function))
                continue

            elif Parser.expect(smt.tokens, token, TokenType.RETURN):
                if not inside_function:
                    raise Error.from_token("'return' is only allowed inside a function", smt[0])
                if len(smt.tokens) == 1:
                    value = None
                else:
                    value = Parser.parse_expression(smt.tokens[token+1:])
                nodes.append(Return(value=value, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))

            elif Parser.expect(smt.tokens, token, TokenType.FOR):
                Parser.expect(smt.tokens, -1, TokenType.COLON, enforce=True)
                token += 1
                if not Parser.expect(smt.tokens, token, TokenType.IDENTIFIER, enforce=True):
                    raise Error.from_token("Expected identifier after 'for'", smt[token])
                var_name = smt[token].value
                token += 1
                from_value = Integer(value=0, line_n=smt[0].ln, column=smt[0].cn, length=0)
                if Parser.expect(smt.tokens, token, TokenType.FROM) or Parser.expect(smt.tokens, token, TokenType.TO):
                    if Parser.expect(smt.tokens, token, TokenType.FROM):
                        token += 1
                        expression = []
                        parens = 0
                        while token < len(smt.tokens) and (parens > 0 or smt.tokens[token].type != TokenType.TO):
                            if smt.tokens[token].type == TokenType.LPAREN:
                                parens += 1
                            elif smt.tokens[token].type == TokenType.RPAREN:
                                parens -= 1
                            expression.append(smt.tokens[token])
                            token += 1
                        if parens != 0:
                            raise Error.from_token("Unbalanced parentheses in 'from' expression", smt[-1])
                        from_value = Parser.parse_expression(expression)
                    if not Parser.expect(smt.tokens, token, TokenType.TO, enforce=True):
                        raise Error.from_token("Expected 'to' in for loop", smt[token])
                    token += 1
                    expression = smt.tokens[token:-1]
                    to_value = Parser.parse_expression(expression)
                    body = Parser.parse_block(statements, smt.indent, smt)
                    inner_nodes = Parser.parse(body, save=save, loop_depth=loop_depth + 1, inside_function=inside_function)
                    nodes.append(ForLoop(variable=var_name, start=from_value, end=to_value, body=inner_nodes, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
                elif Parser.expect(smt.tokens, token, TokenType.WHILE):
                    token += 1
                    expression = smt.tokens[token:-1]
                    condition = Parser.parse_expression(expression)
                    body = Parser.parse_block(statements, smt.indent, smt)
                    inner_nodes = Parser.parse(body, save=save, loop_depth=loop_depth + 1, inside_function=inside_function)
                    nodes.append(WhileLoop(variable=var_name, condition=condition, body=inner_nodes, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
                else:
                    raise Error.from_token("Expected 'from' or 'while' in for loop", smt[token])
            elif Parser.expect(smt.tokens, token, TokenType.DEF):
                if inside_function:
                    raise Error.from_token("Functions cannot be defined inside other functions", smt[0])
                Parser.expect(smt.tokens, -1, TokenType.COLON, enforce=True)
                token += 1
                if Parser.expect(smt.tokens, token, TokenType.TYPE):
                    return_type = smt[token].value
                elif Parser.expect(smt.tokens, token, TokenType.NULL):
                    return_type = "null"
                else:
                    raise Error.from_token("Expected return type after 'def'", smt[token])
                token += 1
                if not Parser.expect(smt.tokens, token, TokenType.IDENTIFIER, enforce=True):
                    raise Error.from_token("Expected function name after 'def'", smt[token])
                function_name = smt[token].value
                token += 1
                if not Parser.expect(smt.tokens, token, TokenType.LPAREN, enforce=True):
                    raise Error.from_token("Expected '(' after function name", smt[token])
                token += 1
                params = []
                while not Parser.expect(smt.tokens, token, TokenType.RPAREN):
                    param = Parameter("", "", None, line_n=smt[token].ln, column=smt[token].cn, length=smt[token].len)
                    if not Parser.expect(smt.tokens, token, TokenType.TYPE, enforce=True):
                        raise Error.from_token("Expected parameter type", smt[token])
                    param.type = smt[token].value
                    token += 1
                    if not Parser.expect(smt.tokens, token, TokenType.IDENTIFIER, enforce=True):
                        raise Error.from_token("Expected parameter name", smt[token])
                    param.name = smt[token].value
                    token += 1
                    if Parser.expect(smt.tokens, token, TokenType.COMMA):
                        token += 1
                    elif Parser.expect(smt.tokens, token, TokenType.EQUAL):
                        token += 1
                        level = 0
                        start_token = token
                        while token < len(smt.tokens) and (level > 0 or smt.tokens[token].type != TokenType.COMMA):
                            if smt.tokens[token].type == TokenType.LPAREN:
                                level += 1
                            elif smt.tokens[token].type == TokenType.RPAREN:
                                level -= 1
                            token += 1
                        if level != 0:
                            raise Error.from_token("Unbalanced parentheses in default parameter value", smt[-1])
                        param.default_value = Parser.parse_expression(smt.tokens[start_token:token])
                        if Parser.expect(smt.tokens, token, TokenType.COMMA):
                            token += 1
                    params.append(param)
                token += 1
                body = Parser.parse(
                    Parser.parse_block(statements, smt.indent, smt),
                    loop_depth=0,
                    inside_function=True,
                )
                nodes.append(FunctionDefinition(return_type=return_type, name=function_name, params=params, body=body, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
            elif Parser.expect(smt.tokens, token, TokenType.IDENTIFIER):
                token += 1
                if Parser.expect(smt.tokens, token, TokenType.LPAREN):
                    # Function call
                    params = Parser.parse_function_call(smt.tokens[token+1:], smt)
                    nodes.append(FunctionCall(name=smt[0].value, params=params, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
                elif Parser.expect(smt.tokens, token, TokenType.ASSIGN):
                    # Variable assignment
                    expression = smt.tokens[token+1:]
                    value = Parser.parse_expression(expression)
                    nodes.append(VariableAssignment(name=smt[0].value, value=value, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
                else:
                    if token < len(smt.tokens):
                        raise Error.from_token(f"Unexpected {smt[token].value}", smt[token])
                    raise Error.from_token(f"Unexpected end of statement", smt[token-1])
            elif Parser.expect(smt.tokens, token, TokenType.CONTINUE):
                if loop_depth == 0:
                    raise Error.from_token("'continue' is only allowed inside a loop", smt[0])
                if len(smt.tokens) != 1:
                    raise Error.from_token("Unexpected tokens after continue", smt[1])
                nodes.append(Continue(line_n=smt[0].ln, column=smt[0].cn, length=smt[0].len))
            elif Parser.expect(smt.tokens, token, TokenType.BREAK):
                if loop_depth == 0:
                    raise Error.from_token("'break' is only allowed inside a loop", smt[0])
                if len(smt.tokens) != 1:
                    raise Error.from_token("Unexpected tokens after break", smt[1])
                nodes.append(Break(line_n=smt[0].ln, column=smt[0].cn, length=smt[0].len))
            elif Parser.expect(smt.tokens, token, TokenType.TYPE):
                if not Parser.expect(smt.tokens, token+1, TokenType.IDENTIFIER, enforce=True):
                    raise Error.from_token(f"Expected variable name after '{smt[token].value}'", smt[token+1])
                var_type = smt[token].value
                var_name = smt[token+1].value
                token += 1
                if len(smt.tokens) == 2:
                    nodes.append(VariableDeclaration(name=var_name, value=None, type=var_type, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
                else:
                    if not Parser.expect(smt.tokens, token+1, TokenType.ASSIGN, enforce=True):
                        raise Error.from_token(f"Expected '=' after variable name", smt[token+1])
                    token += 1
                    expression = smt.tokens[token+1:]
                    value = Parser.parse_expression(expression)
                    nodes.append(VariableDeclaration(name=var_name, value=value, type=var_type, line_n=smt[0].ln, column=smt[0].cn, length=smt[-1].cn + smt[-1].len - smt[0].cn))
            else:
                raise Error.from_token(f"Unexpected {smt[token].value}", smt[token])

        if save:
            with open("examples/ast.txt", "w", encoding="utf-8") as f:
                for node in nodes:
                    f.write(node.__str__() + "\n")
        
        return nodes

    @staticmethod
    def parse_function_call(tokens: list[Token], statement: Statement) -> list[SyntaxTreeNode]:
        params = []
        current_param = []
        paren_count = 1
        token = 0

        while True:
            if token >= len(tokens):
                if not tokens:
                    raise Error("Parentheses never closed", statement.ln, statement.line, 0, len(statement.line))
                raise Error.from_token("Parentheses never closed", tokens[-1])
            
            if Parser.expect(tokens, token, TokenType.LPAREN):
                paren_count += 1
            elif Parser.expect(tokens, token, TokenType.RPAREN):
                paren_count -= 1
                if paren_count == 0:
                    if current_param:
                        params.append(Parser.parse_expression(current_param))

                    if token != len(tokens) - 1:
                        raise Error.from_token("Unexpected tokens after closing parenthesis", tokens[-1])

                    return params
            
            if paren_count == 1 and Parser.expect(tokens, token, TokenType.COMMA):
                if not current_param:
                    raise Error.from_token("Expected parameter before comma", tokens[token])
                params.append(Parser.parse_expression(current_param))
                current_param = []
            else:
                current_param.append(tokens[token])
            
            token += 1

    @staticmethod
    def parse_expression(tokens: list[Token]) -> SyntaxTreeNode:
        if len(tokens) == 0:
            raise ValueError("Cannot parse empty expression")
        
        if len(tokens) == 1:
            token = tokens[0]
            if token.type == TokenType.INTEGER:
                return Integer(value=int(token.value), line_n=token.ln, column=token.cn, length=token.len)
            elif token.type == TokenType.STRING:
                return StringLiteral(value=token.value, line_n=token.ln, column=token.cn, length=token.len)
            elif token.type == TokenType.NULL:
                return Null(line_n=token.ln, column=token.cn, length=token.len)
            elif token.type == TokenType.IDENTIFIER:
                if token.value == "true":
                    return Boolean(value=True, line_n=token.ln, column=token.cn, length=token.len)
                elif token.value == "false":
                    return Boolean(value=False, line_n=token.ln, column=token.cn, length=token.len)
                return VariableReference(name=token.value, line_n=token.ln, column=token.cn, length=token.len)
            else:
                raise Error.from_token(f"Unexpected token: {token.type.name}", token)
        
        # Eliminate enclosing parentheses if they wrap the entire expression
        elif tokens[0].type == TokenType.LPAREN:
            depth = 0
            for i, token in enumerate(tokens):
                if token.type == TokenType.LPAREN:
                    depth += 1
                elif token.type == TokenType.RPAREN:
                    depth -= 1
                    if depth == 0:
                        if i == len(tokens) - 1:
                            return Parser.parse_expression(tokens[1:-1])
                        break

        # Function call
        if len(tokens) >= 3 and tokens[0].type == TokenType.IDENTIFIER and tokens[1].type == TokenType.LPAREN:
            depth = 0
            for i in range(1, len(tokens)):
                if tokens[i].type == TokenType.LPAREN:
                    depth += 1
                elif tokens[i].type == TokenType.RPAREN:
                    depth -= 1
                    if depth == 0:
                        if i != len(tokens) - 1:
                            break
                        statement = Statement(
                            line=tokens[0].line,
                            tokens=tokens,
                            ln=tokens[0].ln,
                        )
                        return FunctionCall(
                            name=tokens[0].value,
                            params=Parser.parse_function_call(tokens[2:], statement),
                            line_n=tokens[0].ln,
                            column=tokens[0].cn,
                            length=tokens[-1].cn + tokens[-1].len - tokens[0].cn,
                        )

        # Operator precedence parsing
        depth = 0
        op_priority = -1
        op_index = -1

        for i, token in enumerate(tokens):
            if token.type == TokenType.LPAREN:
                depth += 1
            elif token.type == TokenType.RPAREN:
                depth -= 1
            elif (
                depth == 0
                and token.type == TokenType.MINUS
                and (i == 0 or tokens[i - 1].type in OPERATOR_PRIORITY or tokens[i - 1].type == TokenType.LPAREN)
            ):
                continue
            elif depth == 0 and token.type in OPERATOR_PRIORITY:
                priority = OPERATOR_PRIORITY[token.type]
                if priority > op_priority:
                    op_priority = priority
                    op_index = i

        if depth != 0:
            raise Error.from_token("Unbalanced parentheses in expression", tokens[-1])

        if op_index == -1:
            if tokens[0].type == TokenType.MINUS:
                operand_node = Parser.parse_expression(tokens[1:])
                return UnaryOperation(operator=TokenType.MINUS, operand=operand_node, line_n=tokens[0].ln, column=tokens[0].cn, length=tokens[0].len)
            raise Error.from_token("No operator found in expression", tokens[-1])

        left_tokens = tokens[:op_index]
        right_tokens = tokens[op_index+1:]
        op_token = tokens[op_index]

        if op_token.type in [TokenType.NOT]:
            if left_tokens:
                raise Error.from_token(f"Unexpected token before unary operator '{op_token.value}'", left_tokens[-1])
            if not right_tokens:
                raise Error.from_token(f"Expected expression after unary operator '{op_token.value}'", op_token)
            operand_node = Parser.parse_expression(right_tokens)
            return UnaryOperation(operator=op_token.type, operand=operand_node, line_n=op_token.ln, column=op_token.cn, length=op_token.len)
        left_node = Parser.parse_expression(left_tokens)
        right_node = Parser.parse_expression(right_tokens)

        return Operation(left=left_node, operator=op_token.type, right=right_node, line_n=op_token.ln, column=op_token.cn, length=op_token.len)
