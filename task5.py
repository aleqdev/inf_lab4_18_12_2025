from enum import Enum, auto
from dataclasses import dataclass
from typing import Any, List, Dict, Optional, Union
import sys
import time

class TokenType(Enum):
    ID = auto()
    STR = auto()
    NUM = auto()
    BOOL = auto()
    LBR = auto()
    RBR = auto()
    LBT = auto()
    RBT = auto()
    EQ = auto()
    COM = auto()
    EOF = auto()

@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    col: int

@dataclass
class Lexer:
    text: str
    pos: int = 0
    line: int = 1
    col: int = 1

    def __post_init__(self):
        self.current = self.text[self.pos] if self.text else None

    def advance(self):
        if self.current == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        self.pos += 1
        self.current = self.text[self.pos] if self.pos < len(self.text) else None

    def skip_space(self):
        while self.current and self.current.isspace():
            self.advance()

    def skip_comment(self):
        while self.current and self.current != '\n':
            self.advance()
        if self.current == '\n':
            self.advance()

    def read_string(self, q):
        s = ''
        self.advance()
        while self.current and self.current != q:
            if self.current == '\\' and self.pos + 1 < len(self.text):
                self.advance()
                if self.current == 'n': s += '\n'
                elif self.current == 't': s += '\t'
                elif self.current in '"\'': s += self.current
                else: s += '\\' + self.current
            else:
                s += self.current
            self.advance()
        if self.current == q:
            self.advance()
        return s

    def read_ident(self):
        s = ''
        while self.current and (self.current.isalnum() or self.current in '_-'):
            s += self.current
            self.advance()
        if s == 'true': return True
        if s == 'false': return False
        return s

    def read_number(self):
        s = ''
        while self.current and (self.current.isdigit() or self.current == '.'):
            s += self.current
            self.advance()
        return float(s) if '.' in s else int(s)

    def next_token(self) -> Token:
        while self.current:
            if self.current.isspace():
                self.skip_space()
                continue
            if self.current == '#':
                self.skip_comment()
                continue
            if self.current == '"':
                return Token(TokenType.STR, self.read_string('"'), self.line, self.col)
            if self.current == "'":
                return Token(TokenType.STR, self.read_string("'"), self.line, self.col)
            if self.current.isalpha() or self.current == '_':
                val = self.read_ident()
                typ = TokenType.BOOL if isinstance(val, bool) else TokenType.ID
                return Token(typ, val, self.line, self.col)
            if self.current.isdigit():
                return Token(TokenType.NUM, self.read_number(), self.line, self.col)
            if self.current == '{':
                self.advance()
                return Token(TokenType.LBR, '{', self.line, self.col)
            if self.current == '}':
                self.advance()
                return Token(TokenType.RBR, '}', self.line, self.col)
            if self.current == '[':
                self.advance()
                return Token(TokenType.LBT, '[', self.line, self.col)
            if self.current == ']':
                self.advance()
                return Token(TokenType.RBT, ']', self.line, self.col)
            if self.current == '=':
                self.advance()
                return Token(TokenType.EQ, '=', self.line, self.col)
            if self.current == ',':
                self.advance()
                return Token(TokenType.COM, ',', self.line, self.col)
            raise SyntaxError(f"Char '{self.current}' at {self.line}:{self.col}")
        return Token(TokenType.EOF, None, self.line, self.col)

@dataclass
class Parser:
    lexer: Lexer
    current_token: Token = None

    def __post_init__(self):
        self.current_token = self.lexer.next_token()

    def eat(self, typ: TokenType):
        if self.current_token.type != typ:
            raise SyntaxError(f"Exp {typ}, got {self.current_token.type} at {self.current_token.line}:{self.current_token.col}")
        self.current_token = self.lexer.next_token()

    def parse(self) -> Dict[str, List[Any]]:
        res: Dict[str, List[Any]] = {}
        while self.current_token.type != TokenType.EOF:
            name = self.current_token.value
            self.eat(TokenType.ID)
            label: Optional[str] = None
            if self.current_token.type == TokenType.STR:
                label = self.current_token.value
                self.eat(TokenType.STR)
            self.eat(TokenType.LBR)
            body = self.parse_obj()
            self.eat(TokenType.RBR)
            if name not in res:
                res[name] = []
            if label is not None:
                res[name].append({label: body})
            else:
                res[name].append(body)
        return res

    def parse_obj(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {}
        while self.current_token.type not in (TokenType.RBR, TokenType.EOF):
            if self.current_token.type == TokenType.ID:
                key = self.current_token.value
                self.eat(TokenType.ID)
                if self.current_token.type == TokenType.LBR:
                    self.eat(TokenType.LBR)
                    inner = self.parse_obj()
                    self.eat(TokenType.RBR)
                    if key not in d:
                        d[key] = []
                    d[key].append(inner)
                elif self.current_token.type == TokenType.EQ:
                    self.eat(TokenType.EQ)
                    val = self.parse_value()
                    d[key] = val
                else:
                    raise SyntaxError(f"After ID: {self.current_token.type}")
            else:
                break
        return d

    def parse_value(self) -> Any:
        if self.current_token.type == TokenType.STR:
            v = self.current_token.value
            self.eat(TokenType.STR)
            return v
        if self.current_token.type == TokenType.NUM:
            v = self.current_token.value
            self.eat(TokenType.NUM)
            return v
        if self.current_token.type == TokenType.BOOL:
            v = self.current_token.value
            self.eat(TokenType.BOOL)
            return v
        if self.current_token.type == TokenType.LBT:
            return self.parse_array()
        if self.current_token.type == TokenType.LBR:
            self.eat(TokenType.LBR)
            v = self.parse_obj()
            self.eat(TokenType.RBR)
            return v
        if self.current_token.type == TokenType.ID:
            v = self.current_token.value
            self.eat(TokenType.ID)
            return v
        raise SyntaxError(f"Val token: {self.current_token.type}")

    def parse_array(self) -> List[Any]:
        self.eat(TokenType.LBT)
        arr = []
        if self.current_token.type != TokenType.RBT:
            while True:
                arr.append(self.parse_value())
                if self.current_token.type == TokenType.COM:
                    self.eat(TokenType.COM)
                else:
                    break
        self.eat(TokenType.RBT)
        return arr

def to_yaml(data: Any, indent: int = 0) -> str:
    s = ' ' * indent
    if isinstance(data, dict):
        if not data:
            return s + '{}\n'
        lines = []
        for k, v in data.items():
            if isinstance(v, list):
                lines.append(f"{s}{k}:")
                for item in v:
                    if isinstance(item, dict):
                        dict_str = to_yaml(item, indent + 2)
                        dict_lines = dict_str.rstrip().split('\n')
                        if dict_lines:
                            first_line = dict_lines[0]
                            rest_lines = dict_lines[1:]
                            first_line_content = first_line[len(' ' * (indent + 2)):]
                            lines.append(f"{s}- {first_line_content}")
                            lines.extend(rest_lines)
                        else:
                            lines.append(f"{s}- {{}}")
                    else:
                        lines.append(f"{s}- {item}")
            elif isinstance(v, dict):
                lines.append(f"{s}{k}:")
                lines.append(to_yaml(v, indent + 1).rstrip())
            else:
                lines.append(f"{s}{k}: {v}")
        return '\n'.join(lines) + '\n'
    elif isinstance(data, list):
        if not data:
            return s + '[]\n'
        lines = []
        for item in data:
            if isinstance(item, dict):
                dict_str = to_yaml(item, indent + 1)
                dict_lines = dict_str.rstrip().split('\n')
                if dict_lines:
                    first_line = dict_lines[0]
                    rest_lines = dict_lines[1:]
                    first_line_content = first_line[len(' ' * (indent + 1)):]
                    lines.append(f"{s}- {first_line_content}")
                    lines.extend(rest_lines)
                else:
                    lines.append(f"{s}- {{}}")
            else:
                lines.append(f"{s}- {item}")
        return '\n'.join(lines) + '\n'
    else:
        return f"{s}{data}\n"


with open('schedule.hcl', 'r', encoding='utf-8') as f:
    hcl_text = f.read()

_ii = [1]
def run_our():
    lexer = Lexer(hcl_text)
    parser = Parser(lexer)
    data = parser.parse()
    _ = to_yaml(data)
    _ii[0] += 7

import hcl, yaml
def run_lib():
    data = hcl.loads(hcl_text)
    _ = yaml.dump(data, allow_unicode=True, default_flow_style=False)
    _ii[0] += 7

N = 100

t0 = time.perf_counter()
for _ in range(N):
    run_our()
our_time = time.perf_counter() - t0

t0 = time.perf_counter()
for _ in range(N):
    run_lib()
lib_time = time.perf_counter() - t0

print(f"наше ({N}): {our_time:.4f} s")
print(f"библиотечное ({N}): {lib_time:.4f} s")
print(f"соотношение (наше/библиотечное): {our_time / lib_time:.2f}x")
