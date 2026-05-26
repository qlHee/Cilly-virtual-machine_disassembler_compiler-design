"""
Cilly 虚拟机实现
基于栈结构的虚拟机，支持字节码执行
"""

from enum import IntEnum, auto
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field


class OpCode(IntEnum):
    """操作码定义"""
    # 栈操作
    PUSH = auto()
    POP = auto()
    DUP = auto()  # 复制栈顶
    
    # 常量加载
    LOAD_CONST = auto()
    LOAD_TRUE = auto()
    LOAD_FALSE = auto()
    LOAD_NULL = auto()
    
    # 变量操作
    LOAD_VAR = auto()
    STORE_VAR = auto()
    LOAD_LOCAL = auto()   # 加载局部变量
    STORE_LOCAL = auto()  # 存储局部变量
    
    # 算术运算
    ADD = auto()
    SUB = auto()
    MUL = auto()
    DIV = auto()
    MOD = auto()
    NEG = auto()  # 取负
    
    # 比较运算
    EQ = auto()   # ==
    NE = auto()   # !=
    LT = auto()   # <
    LE = auto()   # <=
    GT = auto()   # >
    GE = auto()   # >=
    
    # 逻辑运算
    AND = auto()
    OR = auto()
    NOT = auto()
    
    # 跳转指令
    JMP = auto()
    JMP_TRUE = auto()
    JMP_FALSE = auto()
    
    # 函数相关
    CALL = auto()
    RETURN = auto()
    MAKE_CLOSURE = auto()  # 创建闭包
    
    # I/O操作
    INPUT_INT = auto()
    PRINT_ITEM = auto()
    PRINT_WHITESPACE = auto()
    PRINT_NEWLINE = auto()
    
    # 控制指令
    HALT = auto()
    NOP = auto()
    
    # 调试指令
    BREAKPOINT = auto()


@dataclass
class CallFrame:
    """调用帧，用于函数调用"""
    return_addr: int          # 返回地址
    base_pointer: int         # 基指针（局部变量起始位置）
    local_vars: Dict[str, Any] = field(default_factory=dict)  # 局部变量
    closure_vars: Dict[str, Any] = field(default_factory=dict)  # 闭包变量


@dataclass
class Function:
    """函数对象"""
    name: str
    param_count: int
    local_count: int
    code_addr: int  # 函数代码起始地址
    param_names: List[str] = field(default_factory=list)


@dataclass
class Closure:
    """闭包对象"""
    function: Function
    captured_vars: Dict[str, Any] = field(default_factory=dict)


class CillyVM:
    """Cilly 虚拟机"""
    
    def __init__(self, debug_mode: bool = False):
        self.stack: List[Any] = []           # 操作数栈
        self.pc: int = 0                      # 程序计数器
        self.code: List[int] = []             # 字节码
        self.constants: List[Any] = []        # 常量池
        self.globals: Dict[str, Any] = {}     # 全局变量表
        self.call_stack: List[CallFrame] = [] # 调用栈
        self.functions: Dict[str, Function] = {}  # 函数表
        self.running: bool = False
        
        # 调试相关
        self.debug_mode = debug_mode
        self.breakpoints: set = set()         # 断点集合
        self.step_mode: bool = False          # 单步模式
        self.trace_log: List[str] = []        # 执行跟踪日志
        
    def load_program(self, code: List[int], constants: List[Any] = None, 
                     functions: Dict[str, Function] = None):
        """加载程序"""
        self.code = code
        self.constants = constants or []
        self.functions = functions or {}
        self.pc = 0
        self.stack = []
        self.globals = {}
        self.call_stack = []
        
    def push(self, value: Any):
        """压栈"""
        self.stack.append(value)
        
    def pop(self) -> Any:
        """出栈"""
        if not self.stack:
            raise RuntimeError("Stack underflow")
        return self.stack.pop()
    
    def peek(self, offset: int = 0) -> Any:
        """查看栈顶元素"""
        if len(self.stack) <= offset:
            raise RuntimeError("Stack underflow")
        return self.stack[-(offset + 1)]
    
    def current_frame(self) -> Optional[CallFrame]:
        """获取当前调用帧"""
        return self.call_stack[-1] if self.call_stack else None
    
    def get_var(self, name: str) -> Any:
        """获取变量值（支持作用域链）"""
        frame = self.current_frame()
        if frame:
            # 先查找局部变量
            if name in frame.local_vars:
                return frame.local_vars[name]
            # 再查找闭包变量
            if name in frame.closure_vars:
                return frame.closure_vars[name]
        # 最后查找全局变量
        if name in self.globals:
            return self.globals[name]
        raise RuntimeError(f"Undefined variable: {name}")
    
    def set_var(self, name: str, value: Any, is_local: bool = False):
        """设置变量值"""
        frame = self.current_frame()
        if frame and is_local:
            frame.local_vars[name] = value
        elif frame and name in frame.local_vars:
            frame.local_vars[name] = value
        elif frame and name in frame.closure_vars:
            frame.closure_vars[name] = value
        else:
            self.globals[name] = value
            
    def fetch(self) -> int:
        """取指令"""
        if self.pc >= len(self.code):
            return OpCode.HALT
        opcode = self.code[self.pc]
        self.pc += 1
        return opcode
    
    def fetch_operand(self) -> int:
        """取操作数"""
        if self.pc >= len(self.code):
            raise RuntimeError("Unexpected end of code")
        operand = self.code[self.pc]
        self.pc += 1
        return operand
    
    def log_trace(self, msg: str):
        """记录跟踪日志"""
        if self.debug_mode:
            self.trace_log.append(msg)
            
    def execute_instruction(self, opcode: int) -> bool:
        """执行单条指令，返回是否继续执行"""
        
        if self.debug_mode:
            self.log_trace(f"PC={self.pc-1:04d} OP={OpCode(opcode).name} Stack={self.stack}")
        
        if opcode == OpCode.HALT:
            return False
            
        elif opcode == OpCode.NOP:
            pass
            
        elif opcode == OpCode.PUSH:
            value = self.fetch_operand()
            self.push(value)
            
        elif opcode == OpCode.POP:
            self.pop()
            
        elif opcode == OpCode.DUP:
            self.push(self.peek())
            
        elif opcode == OpCode.LOAD_CONST:
            idx = self.fetch_operand()
            self.push(self.constants[idx])
            
        elif opcode == OpCode.LOAD_TRUE:
            self.push(True)
            
        elif opcode == OpCode.LOAD_FALSE:
            self.push(False)
            
        elif opcode == OpCode.LOAD_NULL:
            self.push(None)
            
        elif opcode == OpCode.LOAD_VAR:
            idx = self.fetch_operand()
            name = self.constants[idx]
            self.push(self.get_var(name))
            
        elif opcode == OpCode.STORE_VAR:
            idx = self.fetch_operand()
            name = self.constants[idx]
            value = self.pop()
            self.set_var(name, value)
            
        elif opcode == OpCode.LOAD_LOCAL:
            idx = self.fetch_operand()
            name = self.constants[idx]
            frame = self.current_frame()
            if frame and name in frame.local_vars:
                self.push(frame.local_vars[name])
            else:
                raise RuntimeError(f"Undefined local variable: {name}")
                
        elif opcode == OpCode.STORE_LOCAL:
            idx = self.fetch_operand()
            name = self.constants[idx]
            value = self.pop()
            self.set_var(name, value, is_local=True)
            
        # 算术运算
        elif opcode == OpCode.ADD:
            b, a = self.pop(), self.pop()
            self.push(a + b)
            
        elif opcode == OpCode.SUB:
            b, a = self.pop(), self.pop()
            self.push(a - b)
            
        elif opcode == OpCode.MUL:
            b, a = self.pop(), self.pop()
            self.push(a * b)
            
        elif opcode == OpCode.DIV:
            b, a = self.pop(), self.pop()
            if b == 0:
                raise RuntimeError("Division by zero")
            self.push(a // b if isinstance(a, int) and isinstance(b, int) else a / b)
            
        elif opcode == OpCode.MOD:
            b, a = self.pop(), self.pop()
            self.push(a % b)
            
        elif opcode == OpCode.NEG:
            self.push(-self.pop())
            
        # 比较运算
        elif opcode == OpCode.EQ:
            b, a = self.pop(), self.pop()
            self.push(a == b)
            
        elif opcode == OpCode.NE:
            b, a = self.pop(), self.pop()
            self.push(a != b)
            
        elif opcode == OpCode.LT:
            b, a = self.pop(), self.pop()
            self.push(a < b)
            
        elif opcode == OpCode.LE:
            b, a = self.pop(), self.pop()
            self.push(a <= b)
            
        elif opcode == OpCode.GT:
            b, a = self.pop(), self.pop()
            self.push(a > b)
            
        elif opcode == OpCode.GE:
            b, a = self.pop(), self.pop()
            self.push(a >= b)
            
        # 逻辑运算
        elif opcode == OpCode.AND:
            b, a = self.pop(), self.pop()
            self.push(bool(a) and bool(b))
            
        elif opcode == OpCode.OR:
            b, a = self.pop(), self.pop()
            self.push(bool(a) or bool(b))
            
        elif opcode == OpCode.NOT:
            self.push(not self.pop())
            
        # 跳转指令
        elif opcode == OpCode.JMP:
            addr = self.fetch_operand()
            self.pc = addr
            
        elif opcode == OpCode.JMP_TRUE:
            addr = self.fetch_operand()
            if self.pop():
                self.pc = addr
                
        elif opcode == OpCode.JMP_FALSE:
            addr = self.fetch_operand()
            if not self.pop():
                self.pc = addr
                
        # 函数调用
        elif opcode == OpCode.CALL:
            func_idx = self.fetch_operand()
            arg_count = self.fetch_operand()
            
            # 获取函数
            if isinstance(func_idx, int) and func_idx < len(self.constants):
                func_name = self.constants[func_idx]
                if func_name in self.functions:
                    func = self.functions[func_name]
                elif func_name in self.globals and isinstance(self.globals[func_name], (Function, Closure)):
                    func = self.globals[func_name]
                else:
                    raise RuntimeError(f"Undefined function: {func_name}")
            else:
                raise RuntimeError(f"Invalid function index: {func_idx}")
            
            # 处理闭包
            closure_vars = {}
            if isinstance(func, Closure):
                closure_vars = func.captured_vars.copy()
                func = func.function
            
            # 收集参数
            args = []
            for _ in range(arg_count):
                args.insert(0, self.pop())
            
            # 创建新的调用帧
            frame = CallFrame(
                return_addr=self.pc,
                base_pointer=len(self.stack),
                closure_vars=closure_vars
            )
            
            # 绑定参数到局部变量
            for i, param_name in enumerate(func.param_names):
                if i < len(args):
                    frame.local_vars[param_name] = args[i]
                    
            self.call_stack.append(frame)
            self.pc = func.code_addr
            
        elif opcode == OpCode.RETURN:
            if not self.call_stack:
                return False
            
            # 获取返回值（如果有）
            return_value = self.pop() if self.stack else None
            
            frame = self.call_stack.pop()
            
            # 清理栈
            while len(self.stack) > frame.base_pointer:
                self.pop()
                
            # 压入返回值
            if return_value is not None:
                self.push(return_value)
                
            self.pc = frame.return_addr
            
        elif opcode == OpCode.MAKE_CLOSURE:
            func_idx = self.fetch_operand()
            capture_count = self.fetch_operand()
            
            func_name = self.constants[func_idx]
            func = self.functions[func_name]
            
            # 捕获变量
            captured = {}
            for _ in range(capture_count):
                var_name = self.constants[self.fetch_operand()]
                captured[var_name] = self.get_var(var_name)
                
            closure = Closure(function=func, captured_vars=captured)
            self.push(closure)
            
        # I/O操作
        elif opcode == OpCode.INPUT_INT:
            try:
                value = int(input())
                self.push(value)
            except ValueError:
                raise RuntimeError("Invalid integer input")
                
        elif opcode == OpCode.PRINT_ITEM:
            value = self.pop()
            print(value, end='')
            
        elif opcode == OpCode.PRINT_WHITESPACE:
            print(' ', end='')
            
        elif opcode == OpCode.PRINT_NEWLINE:
            print()
            
        # 调试指令
        elif opcode == OpCode.BREAKPOINT:
            if self.debug_mode:
                print(f"[BREAKPOINT] PC={self.pc}, Stack={self.stack}")
                self.step_mode = True
                
        else:
            raise RuntimeError(f"Unknown opcode: {opcode}")
            
        return True
    
    def run(self) -> Any:
        """运行程序"""
        self.running = True
        
        while self.running:
            # 检查断点
            if self.debug_mode and self.pc in self.breakpoints:
                print(f"[BREAKPOINT] at PC={self.pc}")
                self.step_mode = True
                
            # 单步模式
            if self.debug_mode and self.step_mode:
                cmd = input(f"[DEBUG PC={self.pc}] (s)tep, (c)ontinue, (p)rint stack, (q)uit: ").strip()
                if cmd == 'q':
                    break
                elif cmd == 'c':
                    self.step_mode = False
                elif cmd == 'p':
                    print(f"Stack: {self.stack}")
                    print(f"Globals: {self.globals}")
                    continue
                    
            opcode = self.fetch()
            if not self.execute_instruction(opcode):
                break
                
        self.running = False
        return self.stack[-1] if self.stack else None
    
    def add_breakpoint(self, addr: int):
        """添加断点"""
        self.breakpoints.add(addr)
        
    def remove_breakpoint(self, addr: int):
        """移除断点"""
        self.breakpoints.discard(addr)
        
    def get_trace(self) -> List[str]:
        """获取执行跟踪"""
        return self.trace_log


def run_bytecode(code: List[int], constants: List[Any] = None, 
                 functions: Dict[str, Function] = None,
                 debug: bool = False) -> Any:
    """便捷函数：运行字节码"""
    vm = CillyVM(debug_mode=debug)
    vm.load_program(code, constants, functions)
    return vm.run()


# 导出
__all__ = ['OpCode', 'CillyVM', 'Function', 'Closure', 'CallFrame', 'run_bytecode']


if __name__ == "__main__":
    # 简单测试：计算 1 + 2
    code = [
        OpCode.LOAD_CONST, 0,  # 加载常量 1
        OpCode.LOAD_CONST, 1,  # 加载常量 2
        OpCode.ADD,            # 相加
        OpCode.PRINT_ITEM,     # 输出结果
        OpCode.PRINT_NEWLINE,  # 换行
        OpCode.HALT            # 停止
    ]
    constants = [1, 2]
    
    print("测试: 1 + 2 =", end=' ')
    run_bytecode(code, constants)
