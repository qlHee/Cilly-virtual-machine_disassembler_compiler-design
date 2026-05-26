"""
Cilly 编译器
将 Cilly 源代码编译为 Cilly VM 字节码

包含:
- 词法分析器 (Lexer)
- 语法分析器 (Parser)
- AST 定义
- 代码生成器 (Code Generator)
- 字节码优化器 (Optimizer)
"""

from enum import Enum, auto
from typing import List, Any, Optional, Dict, Tuple, Union
from dataclasses import dataclass, field
from cilly_vm import OpCode, Function


# ==================== 词法分析器 ====================

class TokenType(Enum):
    """词法单元类型"""
    # 字面量
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()
    
    # 标识符和关键字
    IDENTIFIER = auto()
    VAR = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    FUNCTION = auto()
    RETURN = auto()
    PRINT = auto()
    INPUT = auto()
    BREAK = auto()
    CONTINUE = auto()
    
    # 运算符
    PLUS = auto()       # +
    MINUS = auto()      # -
    STAR = auto()       # *
    SLASH = auto()      # /
    PERCENT = auto()    # %
    
    # 比较运算符
    EQ = auto()         # ==
    NE = auto()         # !=
    LT = auto()         # <
    LE = auto()         # <=
    GT = auto()         # >
    GE = auto()         # >=
    
    # 逻辑运算符
    AND = auto()        # &&
    OR = auto()         # ||
    NOT = auto()        # !
    
    # 赋值
    ASSIGN = auto()     # =
    
    # 分隔符
    LPAREN = auto()     # (
    RPAREN = auto()     # )
    LBRACE = auto()     # {
    RBRACE = auto()     # }
    LBRACKET = auto()   # [
    RBRACKET = auto()   # ]
    COMMA = auto()      # ,
    SEMICOLON = auto()  # ;
    
    # 特殊
    EOF = auto()
    NEWLINE = auto()


@dataclass
class Token:
    """词法单元"""
    type: TokenType
    value: Any
    line: int
    column: int
    
    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"


# 关键字映射
KEYWORDS = {
    'var': TokenType.VAR,
    'if': TokenType.IF,
    'else': TokenType.ELSE,
    'while': TokenType.WHILE,
    'for': TokenType.FOR,
    'function': TokenType.FUNCTION,
    'return': TokenType.RETURN,
    'print': TokenType.PRINT,
    'input': TokenType.INPUT,
    'true': TokenType.TRUE,
    'false': TokenType.FALSE,
    'null': TokenType.NULL,
    'break': TokenType.BREAK,
    'continue': TokenType.CONTINUE,
}


class Lexer:
    """词法分析器"""
    
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        
    def error(self, msg: str):
        raise SyntaxError(f"Lexer error at {self.line}:{self.column}: {msg}")
        
    def peek(self, offset: int = 0) -> str:
        pos = self.pos + offset
        if pos >= len(self.source):
            return '\0'
        return self.source[pos]
    
    def advance(self) -> str:
        ch = self.peek()
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch
    
    def skip_whitespace(self):
        while self.peek() in ' \t\r':
            self.advance()
            
    def skip_comment(self):
        if self.peek() == '/' and self.peek(1) == '/':
            # 单行注释
            while self.peek() != '\n' and self.peek() != '\0':
                self.advance()
        elif self.peek() == '/' and self.peek(1) == '*':
            # 多行注释
            self.advance()  # /
            self.advance()  # *
            while not (self.peek() == '*' and self.peek(1) == '/'):
                if self.peek() == '\0':
                    self.error("Unterminated comment")
                self.advance()
            self.advance()  # *
            self.advance()  # /
            
    def read_number(self) -> Token:
        start_line, start_col = self.line, self.column
        num_str = ''
        is_float = False
        
        while self.peek().isdigit():
            num_str += self.advance()
            
        if self.peek() == '.' and self.peek(1).isdigit():
            is_float = True
            num_str += self.advance()  # .
            while self.peek().isdigit():
                num_str += self.advance()
                
        if is_float:
            return Token(TokenType.FLOAT, float(num_str), start_line, start_col)
        return Token(TokenType.INTEGER, int(num_str), start_line, start_col)
    
    def read_string(self) -> Token:
        start_line, start_col = self.line, self.column
        quote = self.advance()  # 开始引号
        value = ''
        
        while self.peek() != quote:
            if self.peek() == '\0':
                self.error("Unterminated string")
            if self.peek() == '\\':
                self.advance()
                ch = self.advance()
                escape_map = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', '"': '"', "'": "'"}
                value += escape_map.get(ch, ch)
            else:
                value += self.advance()
                
        self.advance()  # 结束引号
        return Token(TokenType.STRING, value, start_line, start_col)
    
    def read_identifier(self) -> Token:
        start_line, start_col = self.line, self.column
        value = ''
        
        while self.peek().isalnum() or self.peek() == '_':
            value += self.advance()
            
        token_type = KEYWORDS.get(value, TokenType.IDENTIFIER)
        return Token(token_type, value, start_line, start_col)
    
    def tokenize(self) -> List[Token]:
        """执行词法分析"""
        while self.peek() != '\0':
            self.skip_whitespace()
            
            # 跳过注释
            if self.peek() == '/' and self.peek(1) in '/*':
                self.skip_comment()
                continue
                
            ch = self.peek()
            start_line, start_col = self.line, self.column
            
            if ch == '\0':
                break
            elif ch == '\n':
                self.advance()
                continue
            elif ch.isdigit():
                self.tokens.append(self.read_number())
            elif ch in '"\'':
                self.tokens.append(self.read_string())
            elif ch.isalpha() or ch == '_':
                self.tokens.append(self.read_identifier())
            # 运算符
            elif ch == '+':
                self.advance()
                self.tokens.append(Token(TokenType.PLUS, '+', start_line, start_col))
            elif ch == '-':
                self.advance()
                self.tokens.append(Token(TokenType.MINUS, '-', start_line, start_col))
            elif ch == '*':
                self.advance()
                self.tokens.append(Token(TokenType.STAR, '*', start_line, start_col))
            elif ch == '/':
                self.advance()
                self.tokens.append(Token(TokenType.SLASH, '/', start_line, start_col))
            elif ch == '%':
                self.advance()
                self.tokens.append(Token(TokenType.PERCENT, '%', start_line, start_col))
            elif ch == '=':
                self.advance()
                if self.peek() == '=':
                    self.advance()
                    self.tokens.append(Token(TokenType.EQ, '==', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.ASSIGN, '=', start_line, start_col))
            elif ch == '!':
                self.advance()
                if self.peek() == '=':
                    self.advance()
                    self.tokens.append(Token(TokenType.NE, '!=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.NOT, '!', start_line, start_col))
            elif ch == '<':
                self.advance()
                if self.peek() == '=':
                    self.advance()
                    self.tokens.append(Token(TokenType.LE, '<=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.LT, '<', start_line, start_col))
            elif ch == '>':
                self.advance()
                if self.peek() == '=':
                    self.advance()
                    self.tokens.append(Token(TokenType.GE, '>=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.GT, '>', start_line, start_col))
            elif ch == '&':
                self.advance()
                if self.peek() == '&':
                    self.advance()
                    self.tokens.append(Token(TokenType.AND, '&&', start_line, start_col))
                else:
                    self.error("Expected '&'")
            elif ch == '|':
                self.advance()
                if self.peek() == '|':
                    self.advance()
                    self.tokens.append(Token(TokenType.OR, '||', start_line, start_col))
                else:
                    self.error("Expected '|'")
            # 分隔符
            elif ch == '(':
                self.advance()
                self.tokens.append(Token(TokenType.LPAREN, '(', start_line, start_col))
            elif ch == ')':
                self.advance()
                self.tokens.append(Token(TokenType.RPAREN, ')', start_line, start_col))
            elif ch == '{':
                self.advance()
                self.tokens.append(Token(TokenType.LBRACE, '{', start_line, start_col))
            elif ch == '}':
                self.advance()
                self.tokens.append(Token(TokenType.RBRACE, '}', start_line, start_col))
            elif ch == '[':
                self.advance()
                self.tokens.append(Token(TokenType.LBRACKET, '[', start_line, start_col))
            elif ch == ']':
                self.advance()
                self.tokens.append(Token(TokenType.RBRACKET, ']', start_line, start_col))
            elif ch == ',':
                self.advance()
                self.tokens.append(Token(TokenType.COMMA, ',', start_line, start_col))
            elif ch == ';':
                self.advance()
                self.tokens.append(Token(TokenType.SEMICOLON, ';', start_line, start_col))
            else:
                self.error(f"Unexpected character: {ch}")
                
        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens


# ==================== AST 定义 ====================

@dataclass
class ASTNode:
    """AST 基类"""
    line: int = 0
    column: int = 0


# 表达式节点
@dataclass
class NumberLiteral(ASTNode):
    value: Union[int, float] = 0


@dataclass
class StringLiteral(ASTNode):
    value: str = ""


@dataclass
class BoolLiteral(ASTNode):
    value: bool = True


@dataclass
class NullLiteral(ASTNode):
    pass


@dataclass
class Identifier(ASTNode):
    name: str = ""


@dataclass
class BinaryExpr(ASTNode):
    operator: str = ""
    left: ASTNode = None
    right: ASTNode = None


@dataclass
class UnaryExpr(ASTNode):
    operator: str = ""
    operand: ASTNode = None


@dataclass
class CallExpr(ASTNode):
    callee: ASTNode = None
    arguments: List[ASTNode] = field(default_factory=list)


@dataclass
class AssignExpr(ASTNode):
    name: str = ""
    value: ASTNode = None


# 语句节点
@dataclass
class VarDecl(ASTNode):
    name: str = ""
    init: Optional[ASTNode] = None


@dataclass
class ExprStmt(ASTNode):
    expression: ASTNode = None


@dataclass
class PrintStmt(ASTNode):
    expressions: List[ASTNode] = field(default_factory=list)


@dataclass
class InputStmt(ASTNode):
    variable: str = ""


@dataclass
class BlockStmt(ASTNode):
    statements: List[ASTNode] = field(default_factory=list)


@dataclass
class IfStmt(ASTNode):
    condition: ASTNode = None
    then_branch: ASTNode = None
    else_branch: Optional[ASTNode] = None


@dataclass
class WhileStmt(ASTNode):
    condition: ASTNode = None
    body: ASTNode = None


@dataclass
class ForStmt(ASTNode):
    init: Optional[ASTNode] = None
    condition: Optional[ASTNode] = None
    update: Optional[ASTNode] = None
    body: ASTNode = None


@dataclass
class FunctionDecl(ASTNode):
    name: str = ""
    params: List[str] = field(default_factory=list)
    body: ASTNode = None


@dataclass
class ReturnStmt(ASTNode):
    value: Optional[ASTNode] = None


@dataclass
class BreakStmt(ASTNode):
    pass


@dataclass
class ContinueStmt(ASTNode):
    pass


@dataclass
class Program(ASTNode):
    statements: List[ASTNode] = field(default_factory=list)


# ==================== 语法分析器 ====================

class Parser:
    """语法分析器 (递归下降)"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        
    def error(self, msg: str):
        token = self.peek()
        raise SyntaxError(f"Parse error at {token.line}:{token.column}: {msg}")
        
    def peek(self, offset: int = 0) -> Token:
        pos = self.pos + offset
        if pos >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[pos]
    
    def advance(self) -> Token:
        token = self.peek()
        if token.type != TokenType.EOF:
            self.pos += 1
        return token
    
    def check(self, *types: TokenType) -> bool:
        return self.peek().type in types
    
    def match(self, *types: TokenType) -> Optional[Token]:
        if self.check(*types):
            return self.advance()
        return None
    
    def expect(self, type_: TokenType, msg: str = None) -> Token:
        if self.check(type_):
            return self.advance()
        self.error(msg or f"Expected {type_.name}")
        
    def parse(self) -> Program:
        """解析程序"""
        statements = []
        while not self.check(TokenType.EOF):
            stmt = self.parse_declaration()
            if stmt:
                statements.append(stmt)
        return Program(statements=statements)
    
    def parse_declaration(self) -> ASTNode:
        """解析声明"""
        if self.check(TokenType.VAR):
            return self.parse_var_declaration()
        if self.check(TokenType.FUNCTION):
            return self.parse_function_declaration()
        return self.parse_statement()
    
    def parse_var_declaration(self) -> VarDecl:
        """解析变量声明"""
        token = self.expect(TokenType.VAR)
        name_token = self.expect(TokenType.IDENTIFIER, "Expected variable name")
        
        init = None
        if self.match(TokenType.ASSIGN):
            init = self.parse_expression()
            
        self.expect(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return VarDecl(name=name_token.value, init=init, line=token.line, column=token.column)
    
    def parse_function_declaration(self) -> FunctionDecl:
        """解析函数声明"""
        token = self.expect(TokenType.FUNCTION)
        name_token = self.expect(TokenType.IDENTIFIER, "Expected function name")
        
        self.expect(TokenType.LPAREN, "Expected '(' after function name")
        
        params = []
        if not self.check(TokenType.RPAREN):
            params.append(self.expect(TokenType.IDENTIFIER, "Expected parameter name").value)
            while self.match(TokenType.COMMA):
                params.append(self.expect(TokenType.IDENTIFIER, "Expected parameter name").value)
                
        self.expect(TokenType.RPAREN, "Expected ')' after parameters")
        
        body = self.parse_block()
        return FunctionDecl(name=name_token.value, params=params, body=body, 
                           line=token.line, column=token.column)
    
    def parse_statement(self) -> ASTNode:
        """解析语句"""
        if self.check(TokenType.LBRACE):
            return self.parse_block()
        if self.check(TokenType.IF):
            return self.parse_if_statement()
        if self.check(TokenType.WHILE):
            return self.parse_while_statement()
        if self.check(TokenType.FOR):
            return self.parse_for_statement()
        if self.check(TokenType.PRINT):
            return self.parse_print_statement()
        if self.check(TokenType.INPUT):
            return self.parse_input_statement()
        if self.check(TokenType.RETURN):
            return self.parse_return_statement()
        if self.check(TokenType.BREAK):
            token = self.advance()
            self.expect(TokenType.SEMICOLON)
            return BreakStmt(line=token.line, column=token.column)
        if self.check(TokenType.CONTINUE):
            token = self.advance()
            self.expect(TokenType.SEMICOLON)
            return ContinueStmt(line=token.line, column=token.column)
        return self.parse_expression_statement()
    
    def parse_block(self) -> BlockStmt:
        """解析代码块"""
        token = self.expect(TokenType.LBRACE)
        statements = []
        
        while not self.check(TokenType.RBRACE) and not self.check(TokenType.EOF):
            stmt = self.parse_declaration()
            if stmt:
                statements.append(stmt)
                
        self.expect(TokenType.RBRACE, "Expected '}'")
        return BlockStmt(statements=statements, line=token.line, column=token.column)
    
    def parse_if_statement(self) -> IfStmt:
        """解析 if 语句"""
        token = self.expect(TokenType.IF)
        self.expect(TokenType.LPAREN, "Expected '(' after 'if'")
        condition = self.parse_expression()
        self.expect(TokenType.RPAREN, "Expected ')' after condition")
        
        then_branch = self.parse_statement()
        else_branch = None
        
        if self.match(TokenType.ELSE):
            else_branch = self.parse_statement()
            
        return IfStmt(condition=condition, then_branch=then_branch, 
                      else_branch=else_branch, line=token.line, column=token.column)
    
    def parse_while_statement(self) -> WhileStmt:
        """解析 while 语句"""
        token = self.expect(TokenType.WHILE)
        self.expect(TokenType.LPAREN, "Expected '(' after 'while'")
        condition = self.parse_expression()
        self.expect(TokenType.RPAREN, "Expected ')' after condition")
        
        body = self.parse_statement()
        return WhileStmt(condition=condition, body=body, line=token.line, column=token.column)
    
    def parse_for_statement(self) -> ForStmt:
        """解析 for 语句"""
        token = self.expect(TokenType.FOR)
        self.expect(TokenType.LPAREN, "Expected '(' after 'for'")
        
        # 初始化
        init = None
        if self.check(TokenType.VAR):
            init = self.parse_var_declaration()
        elif not self.check(TokenType.SEMICOLON):
            init = self.parse_expression()
            self.expect(TokenType.SEMICOLON)
        else:
            self.expect(TokenType.SEMICOLON)
            
        # 条件
        condition = None
        if not self.check(TokenType.SEMICOLON):
            condition = self.parse_expression()
        self.expect(TokenType.SEMICOLON)
        
        # 更新
        update = None
        if not self.check(TokenType.RPAREN):
            update = self.parse_expression()
            
        self.expect(TokenType.RPAREN)
        body = self.parse_statement()
        
        return ForStmt(init=init, condition=condition, update=update, body=body,
                      line=token.line, column=token.column)
    
    def parse_print_statement(self) -> PrintStmt:
        """解析 print 语句"""
        token = self.expect(TokenType.PRINT)
        self.expect(TokenType.LPAREN, "Expected '(' after 'print'")
        
        expressions = []
        if not self.check(TokenType.RPAREN):
            expressions.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                expressions.append(self.parse_expression())
                
        self.expect(TokenType.RPAREN, "Expected ')' after arguments")
        self.expect(TokenType.SEMICOLON, "Expected ';' after print statement")
        
        return PrintStmt(expressions=expressions, line=token.line, column=token.column)
    
    def parse_input_statement(self) -> InputStmt:
        """解析 input 语句"""
        token = self.expect(TokenType.INPUT)
        self.expect(TokenType.LPAREN)
        var_token = self.expect(TokenType.IDENTIFIER, "Expected variable name")
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.SEMICOLON)
        
        return InputStmt(variable=var_token.value, line=token.line, column=token.column)
    
    def parse_return_statement(self) -> ReturnStmt:
        """解析 return 语句"""
        token = self.expect(TokenType.RETURN)
        
        value = None
        if not self.check(TokenType.SEMICOLON):
            value = self.parse_expression()
            
        self.expect(TokenType.SEMICOLON, "Expected ';' after return statement")
        return ReturnStmt(value=value, line=token.line, column=token.column)
    
    def parse_expression_statement(self) -> ExprStmt:
        """解析表达式语句"""
        expr = self.parse_expression()
        self.expect(TokenType.SEMICOLON, "Expected ';' after expression")
        return ExprStmt(expression=expr, line=expr.line, column=expr.column)
    
    def parse_expression(self) -> ASTNode:
        """解析表达式"""
        return self.parse_assignment()
    
    def parse_assignment(self) -> ASTNode:
        """解析赋值表达式"""
        expr = self.parse_or()
        
        if self.match(TokenType.ASSIGN):
            if isinstance(expr, Identifier):
                value = self.parse_assignment()
                return AssignExpr(name=expr.name, value=value, line=expr.line, column=expr.column)
            self.error("Invalid assignment target")
            
        return expr
    
    def parse_or(self) -> ASTNode:
        """解析逻辑或"""
        expr = self.parse_and()
        
        while self.match(TokenType.OR):
            op = '||'
            right = self.parse_and()
            expr = BinaryExpr(operator=op, left=expr, right=right, line=expr.line, column=expr.column)
            
        return expr
    
    def parse_and(self) -> ASTNode:
        """解析逻辑与"""
        expr = self.parse_equality()
        
        while self.match(TokenType.AND):
            op = '&&'
            right = self.parse_equality()
            expr = BinaryExpr(operator=op, left=expr, right=right, line=expr.line, column=expr.column)
            
        return expr
    
    def parse_equality(self) -> ASTNode:
        """解析相等比较"""
        expr = self.parse_comparison()
        
        while True:
            if self.match(TokenType.EQ):
                right = self.parse_comparison()
                expr = BinaryExpr(operator='==', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.NE):
                right = self.parse_comparison()
                expr = BinaryExpr(operator='!=', left=expr, right=right, line=expr.line, column=expr.column)
            else:
                break
                
        return expr
    
    def parse_comparison(self) -> ASTNode:
        """解析比较"""
        expr = self.parse_term()
        
        while True:
            if self.match(TokenType.LT):
                right = self.parse_term()
                expr = BinaryExpr(operator='<', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.LE):
                right = self.parse_term()
                expr = BinaryExpr(operator='<=', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.GT):
                right = self.parse_term()
                expr = BinaryExpr(operator='>', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.GE):
                right = self.parse_term()
                expr = BinaryExpr(operator='>=', left=expr, right=right, line=expr.line, column=expr.column)
            else:
                break
                
        return expr
    
    def parse_term(self) -> ASTNode:
        """解析加减"""
        expr = self.parse_factor()
        
        while True:
            if self.match(TokenType.PLUS):
                right = self.parse_factor()
                expr = BinaryExpr(operator='+', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.MINUS):
                right = self.parse_factor()
                expr = BinaryExpr(operator='-', left=expr, right=right, line=expr.line, column=expr.column)
            else:
                break
                
        return expr
    
    def parse_factor(self) -> ASTNode:
        """解析乘除"""
        expr = self.parse_unary()
        
        while True:
            if self.match(TokenType.STAR):
                right = self.parse_unary()
                expr = BinaryExpr(operator='*', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.SLASH):
                right = self.parse_unary()
                expr = BinaryExpr(operator='/', left=expr, right=right, line=expr.line, column=expr.column)
            elif self.match(TokenType.PERCENT):
                right = self.parse_unary()
                expr = BinaryExpr(operator='%', left=expr, right=right, line=expr.line, column=expr.column)
            else:
                break
                
        return expr
    
    def parse_unary(self) -> ASTNode:
        """解析一元运算"""
        if self.match(TokenType.MINUS):
            token = self.tokens[self.pos - 1]
            operand = self.parse_unary()
            return UnaryExpr(operator='-', operand=operand, line=token.line, column=token.column)
        if self.match(TokenType.NOT):
            token = self.tokens[self.pos - 1]
            operand = self.parse_unary()
            return UnaryExpr(operator='!', operand=operand, line=token.line, column=token.column)
        return self.parse_call()
    
    def parse_call(self) -> ASTNode:
        """解析函数调用"""
        expr = self.parse_primary()
        
        while True:
            if self.match(TokenType.LPAREN):
                expr = self.finish_call(expr)
            else:
                break
                
        return expr
    
    def finish_call(self, callee: ASTNode) -> CallExpr:
        """完成函数调用解析"""
        arguments = []
        
        if not self.check(TokenType.RPAREN):
            arguments.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                arguments.append(self.parse_expression())
                
        self.expect(TokenType.RPAREN, "Expected ')' after arguments")
        return CallExpr(callee=callee, arguments=arguments, line=callee.line, column=callee.column)
    
    def parse_primary(self) -> ASTNode:
        """解析基本表达式"""
        token = self.peek()
        
        if self.match(TokenType.INTEGER, TokenType.FLOAT):
            return NumberLiteral(value=token.value, line=token.line, column=token.column)
        if self.match(TokenType.STRING):
            return StringLiteral(value=token.value, line=token.line, column=token.column)
        if self.match(TokenType.TRUE):
            return BoolLiteral(value=True, line=token.line, column=token.column)
        if self.match(TokenType.FALSE):
            return BoolLiteral(value=False, line=token.line, column=token.column)
        if self.match(TokenType.NULL):
            return NullLiteral(line=token.line, column=token.column)
        if self.match(TokenType.IDENTIFIER):
            return Identifier(name=token.value, line=token.line, column=token.column)
        if self.match(TokenType.LPAREN):
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN, "Expected ')' after expression")
            return expr
            
        self.error(f"Unexpected token: {token.type.name}")


# ==================== 代码生成器 ====================

class CodeGenerator:
    """代码生成器"""
    
    def __init__(self):
        self.code: List[int] = []
        self.constants: List[Any] = []
        self.constant_map: Dict[Any, int] = {}
        self.functions: Dict[str, Function] = {}
        self.current_function: Optional[str] = None
        self.locals: Dict[str, int] = {}
        self.loop_stack: List[Tuple[int, List[int]]] = []  # (continue_addr, break_patches)
        
    def emit(self, opcode: int, *operands: int):
        """发出指令"""
        self.code.append(opcode)
        for op in operands:
            self.code.append(op)
            
    def emit_jump(self, opcode: int) -> int:
        """发出跳转指令，返回需要回填的地址"""
        self.emit(opcode, 0)
        return len(self.code) - 1
    
    def patch_jump(self, addr: int, target: int = None):
        """回填跳转地址"""
        if target is None:
            target = len(self.code)
        self.code[addr] = target
        
    def add_constant(self, value: Any) -> int:
        """添加常量，返回索引"""
        key = (type(value).__name__, value)
        if key in self.constant_map:
            return self.constant_map[key]
        idx = len(self.constants)
        self.constants.append(value)
        self.constant_map[key] = idx
        return idx
    
    def compile(self, ast: Program) -> Tuple[List[int], List[Any], Dict[str, Function]]:
        """编译 AST"""
        # 先收集所有函数声明
        for stmt in ast.statements:
            if isinstance(stmt, FunctionDecl):
                self.functions[stmt.name] = Function(
                    name=stmt.name,
                    param_count=len(stmt.params),
                    local_count=0,
                    code_addr=0,
                    param_names=stmt.params
                )
                
        # 编译主程序
        for stmt in ast.statements:
            self.compile_statement(stmt)
            
        self.emit(OpCode.HALT)
        return self.code, self.constants, self.functions
    
    def compile_statement(self, stmt: ASTNode):
        """编译语句"""
        if isinstance(stmt, VarDecl):
            self.compile_var_decl(stmt)
        elif isinstance(stmt, ExprStmt):
            self.compile_expression(stmt.expression)
            self.emit(OpCode.POP)
        elif isinstance(stmt, PrintStmt):
            self.compile_print(stmt)
        elif isinstance(stmt, InputStmt):
            self.compile_input(stmt)
        elif isinstance(stmt, BlockStmt):
            for s in stmt.statements:
                self.compile_statement(s)
        elif isinstance(stmt, IfStmt):
            self.compile_if(stmt)
        elif isinstance(stmt, WhileStmt):
            self.compile_while(stmt)
        elif isinstance(stmt, ForStmt):
            self.compile_for(stmt)
        elif isinstance(stmt, FunctionDecl):
            self.compile_function(stmt)
        elif isinstance(stmt, ReturnStmt):
            self.compile_return(stmt)
        elif isinstance(stmt, BreakStmt):
            if not self.loop_stack:
                raise RuntimeError("'break' outside loop")
            _, break_patches = self.loop_stack[-1]
            break_patches.append(self.emit_jump(OpCode.JMP))
        elif isinstance(stmt, ContinueStmt):
            if not self.loop_stack:
                raise RuntimeError("'continue' outside loop")
            continue_addr, _ = self.loop_stack[-1]
            self.emit(OpCode.JMP, continue_addr)
            
    def compile_var_decl(self, stmt: VarDecl):
        """编译变量声明"""
        if stmt.init:
            self.compile_expression(stmt.init)
        else:
            self.emit(OpCode.LOAD_NULL)
        idx = self.add_constant(stmt.name)
        if self.current_function:
            self.emit(OpCode.STORE_LOCAL, idx)
        else:
            self.emit(OpCode.STORE_VAR, idx)
            
    def compile_print(self, stmt: PrintStmt):
        """编译 print 语句"""
        for i, expr in enumerate(stmt.expressions):
            self.compile_expression(expr)
            self.emit(OpCode.PRINT_ITEM)
            if i < len(stmt.expressions) - 1:
                self.emit(OpCode.PRINT_WHITESPACE)
        self.emit(OpCode.PRINT_NEWLINE)
        
    def compile_input(self, stmt: InputStmt):
        """编译 input 语句"""
        self.emit(OpCode.INPUT_INT)
        idx = self.add_constant(stmt.variable)
        self.emit(OpCode.STORE_VAR, idx)
        
    def compile_if(self, stmt: IfStmt):
        """编译 if 语句"""
        self.compile_expression(stmt.condition)
        
        jump_false = self.emit_jump(OpCode.JMP_FALSE)
        self.compile_statement(stmt.then_branch)
        
        if stmt.else_branch:
            jump_end = self.emit_jump(OpCode.JMP)
            self.patch_jump(jump_false)
            self.compile_statement(stmt.else_branch)
            self.patch_jump(jump_end)
        else:
            self.patch_jump(jump_false)
            
    def compile_while(self, stmt: WhileStmt):
        """编译 while 语句"""
        loop_start = len(self.code)
        break_patches = []
        self.loop_stack.append((loop_start, break_patches))
        
        self.compile_expression(stmt.condition)
        jump_exit = self.emit_jump(OpCode.JMP_FALSE)
        
        self.compile_statement(stmt.body)
        self.emit(OpCode.JMP, loop_start)
        
        self.patch_jump(jump_exit)
        
        # 回填 break
        for addr in break_patches:
            self.patch_jump(addr)
            
        self.loop_stack.pop()
        
    def compile_for(self, stmt: ForStmt):
        """编译 for 语句"""
        # 初始化
        if stmt.init:
            if isinstance(stmt.init, VarDecl):
                self.compile_var_decl(stmt.init)
            else:
                self.compile_expression(stmt.init)
                self.emit(OpCode.POP)
                
        loop_start = len(self.code)
        
        # 更新部分的地址（continue 跳转目标）
        update_addr = loop_start
        
        break_patches = []
        
        # 条件
        jump_exit = -1
        if stmt.condition:
            self.compile_expression(stmt.condition)
            jump_exit = self.emit_jump(OpCode.JMP_FALSE)
            
        # 记录循环体开始前的位置，以便正确处理 continue
        body_start = len(self.code)
        
        # 先计算 update 的位置
        # 这里需要特殊处理：continue 应该跳到 update，而不是条件检查
        self.loop_stack.append((len(self.code), break_patches))  # 临时，后面更新
        
        self.compile_statement(stmt.body)
        
        # continue 的实际目标
        update_addr = len(self.code)
        
        # 更新
        if stmt.update:
            self.compile_expression(stmt.update)
            self.emit(OpCode.POP)
            
        self.emit(OpCode.JMP, loop_start)
        
        if jump_exit >= 0:
            self.patch_jump(jump_exit)
            
        # 回填 break
        for addr in break_patches:
            self.patch_jump(addr)
            
        self.loop_stack.pop()
        
    def compile_function(self, stmt: FunctionDecl):
        """编译函数声明"""
        # 跳过函数体
        jump_over = self.emit_jump(OpCode.JMP)
        
        func = self.functions[stmt.name]
        func.code_addr = len(self.code)
        
        old_function = self.current_function
        old_locals = self.locals
        self.current_function = stmt.name
        self.locals = {}
        
        # 编译函数体
        if isinstance(stmt.body, BlockStmt):
            for s in stmt.body.statements:
                self.compile_statement(s)
        else:
            self.compile_statement(stmt.body)
            
        # 确保有返回
        self.emit(OpCode.LOAD_NULL)
        self.emit(OpCode.RETURN)
        
        self.current_function = old_function
        self.locals = old_locals
        
        self.patch_jump(jump_over)
        
    def compile_return(self, stmt: ReturnStmt):
        """编译 return 语句"""
        if stmt.value:
            self.compile_expression(stmt.value)
        else:
            self.emit(OpCode.LOAD_NULL)
        self.emit(OpCode.RETURN)
        
    def compile_expression(self, expr: ASTNode):
        """编译表达式"""
        if isinstance(expr, NumberLiteral):
            idx = self.add_constant(expr.value)
            self.emit(OpCode.LOAD_CONST, idx)
        elif isinstance(expr, StringLiteral):
            idx = self.add_constant(expr.value)
            self.emit(OpCode.LOAD_CONST, idx)
        elif isinstance(expr, BoolLiteral):
            self.emit(OpCode.LOAD_TRUE if expr.value else OpCode.LOAD_FALSE)
        elif isinstance(expr, NullLiteral):
            self.emit(OpCode.LOAD_NULL)
        elif isinstance(expr, Identifier):
            idx = self.add_constant(expr.name)
            self.emit(OpCode.LOAD_VAR, idx)
        elif isinstance(expr, BinaryExpr):
            self.compile_binary(expr)
        elif isinstance(expr, UnaryExpr):
            self.compile_unary(expr)
        elif isinstance(expr, AssignExpr):
            self.compile_expression(expr.value)
            self.emit(OpCode.DUP)  # 赋值表达式返回值
            idx = self.add_constant(expr.name)
            self.emit(OpCode.STORE_VAR, idx)
        elif isinstance(expr, CallExpr):
            self.compile_call(expr)
            
    def compile_binary(self, expr: BinaryExpr):
        """编译二元运算"""
        self.compile_expression(expr.left)
        self.compile_expression(expr.right)
        
        op_map = {
            '+': OpCode.ADD,
            '-': OpCode.SUB,
            '*': OpCode.MUL,
            '/': OpCode.DIV,
            '%': OpCode.MOD,
            '==': OpCode.EQ,
            '!=': OpCode.NE,
            '<': OpCode.LT,
            '<=': OpCode.LE,
            '>': OpCode.GT,
            '>=': OpCode.GE,
            '&&': OpCode.AND,
            '||': OpCode.OR,
        }
        
        if expr.operator in op_map:
            self.emit(op_map[expr.operator])
        else:
            raise RuntimeError(f"Unknown operator: {expr.operator}")
            
    def compile_unary(self, expr: UnaryExpr):
        """编译一元运算"""
        self.compile_expression(expr.operand)
        
        if expr.operator == '-':
            self.emit(OpCode.NEG)
        elif expr.operator == '!':
            self.emit(OpCode.NOT)
        else:
            raise RuntimeError(f"Unknown unary operator: {expr.operator}")
            
    def compile_call(self, expr: CallExpr):
        """编译函数调用"""
        # 编译参数
        for arg in expr.arguments:
            self.compile_expression(arg)
            
        # 获取函数名
        if isinstance(expr.callee, Identifier):
            func_name = expr.callee.name
            idx = self.add_constant(func_name)
            self.emit(OpCode.CALL, idx, len(expr.arguments))
        else:
            raise RuntimeError("Only direct function calls are supported")


# ==================== 字节码优化器 ====================

class BytecodeOptimizer:
    """字节码优化器"""
    
    def __init__(self, code: List[int], constants: List[Any]):
        self.code = code
        self.constants = constants
        
    def optimize(self) -> Tuple[List[int], List[Any]]:
        """执行所有优化"""
        self.constant_folding()
        self.peephole_optimization()
        self.dead_code_elimination()
        return self.code, self.constants
    
    def constant_folding(self):
        """常量折叠优化"""
        # 查找连续的 LOAD_CONST + 运算 模式
        i = 0
        while i < len(self.code) - 5:
            if (self.code[i] == OpCode.LOAD_CONST and 
                self.code[i + 2] == OpCode.LOAD_CONST):
                
                const1_idx = self.code[i + 1]
                const2_idx = self.code[i + 3]
                op = self.code[i + 4]
                
                const1 = self.constants[const1_idx]
                const2 = self.constants[const2_idx]
                
                # 检查是否可以折叠
                result = None
                if isinstance(const1, (int, float)) and isinstance(const2, (int, float)):
                    if op == OpCode.ADD:
                        result = const1 + const2
                    elif op == OpCode.SUB:
                        result = const1 - const2
                    elif op == OpCode.MUL:
                        result = const1 * const2
                    elif op == OpCode.DIV and const2 != 0:
                        result = const1 // const2 if isinstance(const1, int) and isinstance(const2, int) else const1 / const2
                        
                if result is not None:
                    # 添加新常量
                    new_idx = len(self.constants)
                    self.constants.append(result)
                    
                    # 替换为单个 LOAD_CONST
                    self.code[i] = OpCode.LOAD_CONST
                    self.code[i + 1] = new_idx
                    self.code[i + 2] = OpCode.NOP
                    self.code[i + 3] = OpCode.NOP
                    self.code[i + 4] = OpCode.NOP
                    
            i += 1
            
    def peephole_optimization(self):
        """窥孔优化"""
        i = 0
        while i < len(self.code) - 1:
            # PUSH + POP -> NOP
            if self.code[i] == OpCode.PUSH and self.code[i + 2] == OpCode.POP:
                self.code[i] = OpCode.NOP
                self.code[i + 1] = OpCode.NOP
                self.code[i + 2] = OpCode.NOP
                
            # DUP + POP -> NOP
            if self.code[i] == OpCode.DUP and self.code[i + 1] == OpCode.POP:
                self.code[i] = OpCode.NOP
                self.code[i + 1] = OpCode.NOP
                
            # 连续 JMP 合并
            if self.code[i] == OpCode.JMP:
                target = self.code[i + 1]
                if target < len(self.code) and self.code[target] == OpCode.JMP:
                    self.code[i + 1] = self.code[target + 1]
                    
            i += 1
            
    def dead_code_elimination(self):
        """死代码消除"""
        # 简单实现：移除连续的 NOP
        # 注意：完整实现需要更新跳转地址
        pass
    
    def remove_nops(self) -> List[int]:
        """移除 NOP 指令并更新跳转地址"""
        # 建立地址映射
        old_to_new = {}
        new_code = []
        new_addr = 0
        
        i = 0
        while i < len(self.code):
            old_to_new[i] = new_addr
            
            if self.code[i] == OpCode.NOP:
                i += 1
                continue
                
            op = self.code[i]
            new_code.append(op)
            new_addr += 1
            i += 1
            
            # 处理操作数
            if op in (OpCode.LOAD_CONST, OpCode.LOAD_VAR, OpCode.STORE_VAR,
                      OpCode.LOAD_LOCAL, OpCode.STORE_LOCAL, OpCode.PUSH):
                if i < len(self.code):
                    old_to_new[i] = new_addr
                    new_code.append(self.code[i])
                    new_addr += 1
                    i += 1
            elif op in (OpCode.JMP, OpCode.JMP_TRUE, OpCode.JMP_FALSE):
                if i < len(self.code):
                    old_to_new[i] = new_addr
                    # 跳转地址需要更新
                    old_target = self.code[i]
                    new_code.append(old_target)  # 暂时保留，后面更新
                    new_addr += 1
                    i += 1
            elif op == OpCode.CALL:
                if i + 1 < len(self.code):
                    old_to_new[i] = new_addr
                    new_code.append(self.code[i])
                    new_addr += 1
                    i += 1
                    old_to_new[i] = new_addr
                    new_code.append(self.code[i])
                    new_addr += 1
                    i += 1
                    
        # 更新跳转地址
        i = 0
        while i < len(new_code):
            op = new_code[i]
            if op in (OpCode.JMP, OpCode.JMP_TRUE, OpCode.JMP_FALSE):
                old_target = new_code[i + 1]
                if old_target in old_to_new:
                    new_code[i + 1] = old_to_new[old_target]
            i += 1
            
        self.code = new_code
        return new_code


# ==================== 主编译函数 ====================

def compile_source(source: str, optimize: bool = False) -> Tuple[List[int], List[Any], Dict[str, Function]]:
    """编译源代码"""
    # 词法分析
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    # 语法分析
    parser = Parser(tokens)
    ast = parser.parse()
    
    # 代码生成
    generator = CodeGenerator()
    code, constants, functions = generator.compile(ast)
    
    # 优化（默认关闭，优化器需要进一步完善）
    if optimize:
        optimizer = BytecodeOptimizer(code, constants)
        code, constants = optimizer.optimize()
        
    return code, constants, functions


def compile_and_run(source: str, debug: bool = False) -> Any:
    """编译并运行源代码"""
    from cilly_vm import CillyVM
    
    code, constants, functions = compile_source(source)
    
    vm = CillyVM(debug_mode=debug)
    vm.load_program(code, constants, functions)
    return vm.run()


# 导出
__all__ = [
    'TokenType', 'Token', 'Lexer',
    'Parser', 'Program',
    'CodeGenerator', 'BytecodeOptimizer',
    'compile_source', 'compile_and_run'
]


if __name__ == "__main__":
    # 测试编译器
    source = """
    var sum = 0;
    var i = 1;
    
    while (i <= 10) {
        sum = sum + i;
        i = i + 1;
    }
    
    print(sum);
    """
    
    print("=== 源代码 ===")
    print(source)
    
    print("\n=== 编译并运行 ===")
    compile_and_run(source)
