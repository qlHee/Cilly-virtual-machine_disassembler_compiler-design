"""
Cilly 调试器
提供交互式调试功能，包括：
- 断点管理
- 单步执行
- 变量查看
- 栈查看
- 执行跟踪
"""

from typing import List, Any, Dict, Optional, Set
from cilly_vm import OpCode, CillyVM, Function
from cilly_disassembler import cilly_vm_dis


class CillyDebugger:
    """Cilly 交互式调试器"""
    
    def __init__(self, vm: CillyVM = None):
        self.vm = vm or CillyVM(debug_mode=True)
        self.breakpoints: Set[int] = set()
        self.watchpoints: Dict[str, Any] = {}  # 变量监视点
        self.history: List[str] = []  # 命令历史
        self.step_count: int = 0
        self.running: bool = False
        
    def load_program(self, code: List[int], constants: List[Any] = None,
                     functions: Dict[str, Function] = None):
        """加载程序"""
        self.vm.load_program(code, constants, functions)
        self.step_count = 0
        print(f"[DEBUG] 程序已加载，共 {len(code)} 字节")
        print(f"[DEBUG] 常量池大小: {len(constants or [])}")
        print(f"[DEBUG] 函数数量: {len(functions or {})}")
        
    def add_breakpoint(self, addr: int):
        """添加断点"""
        self.breakpoints.add(addr)
        self.vm.add_breakpoint(addr)
        print(f"[DEBUG] 断点已设置于地址 {addr:04d}")
        
    def remove_breakpoint(self, addr: int):
        """移除断点"""
        self.breakpoints.discard(addr)
        self.vm.remove_breakpoint(addr)
        print(f"[DEBUG] 断点已移除: {addr:04d}")
        
    def list_breakpoints(self):
        """列出所有断点"""
        if not self.breakpoints:
            print("[DEBUG] 没有设置断点")
        else:
            print("[DEBUG] 当前断点:")
            for bp in sorted(self.breakpoints):
                print(f"  - {bp:04d}")
                
    def add_watchpoint(self, var_name: str):
        """添加变量监视点"""
        self.watchpoints[var_name] = None
        print(f"[DEBUG] 监视点已设置: {var_name}")
        
    def check_watchpoints(self):
        """检查监视点变化"""
        for var_name in self.watchpoints:
            try:
                current_value = self.vm.get_var(var_name)
                if self.watchpoints[var_name] != current_value:
                    old_value = self.watchpoints[var_name]
                    self.watchpoints[var_name] = current_value
                    if old_value is not None:
                        print(f"[WATCH] {var_name}: {old_value} -> {current_value}")
            except:
                pass
                
    def print_state(self):
        """打印当前状态"""
        print(f"\n[STATE] PC={self.vm.pc:04d}, 步数={self.step_count}")
        print(f"[STATE] 栈: {self.vm.stack}")
        print(f"[STATE] 全局变量: {self.vm.globals}")
        if self.vm.call_stack:
            print(f"[STATE] 调用栈深度: {len(self.vm.call_stack)}")
            frame = self.vm.current_frame()
            if frame:
                print(f"[STATE] 当前帧局部变量: {frame.local_vars}")
                
    def print_current_instruction(self):
        """打印当前指令"""
        if self.vm.pc < len(self.vm.code):
            opcode = self.vm.code[self.vm.pc]
            try:
                op_name = OpCode(opcode).name
            except:
                op_name = f"UNKNOWN({opcode})"
            print(f"[NEXT] {self.vm.pc:04d}: {op_name}")
            
    def step(self) -> bool:
        """单步执行"""
        if self.vm.pc >= len(self.vm.code):
            print("[DEBUG] 程序已结束")
            return False
            
        self.print_current_instruction()
        
        opcode = self.vm.fetch()
        result = self.vm.execute_instruction(opcode)
        self.step_count += 1
        
        self.check_watchpoints()
        
        if not result:
            print("[DEBUG] 程序执行完毕")
            return False
            
        return True
    
    def step_n(self, n: int):
        """执行 n 步"""
        for _ in range(n):
            if not self.step():
                break
                
    def continue_execution(self) -> bool:
        """继续执行直到断点或结束"""
        while True:
            if self.vm.pc in self.breakpoints:
                print(f"[DEBUG] 在地址 {self.vm.pc:04d} 处命中断点")
                return True
                
            if not self.step():
                return False
                
    def run_until(self, addr: int):
        """运行到指定地址"""
        while self.vm.pc != addr:
            if not self.step():
                break
                
    def disassemble(self, start: int = 0, count: int = 10):
        """反汇编指定范围"""
        end = min(start + count * 3, len(self.vm.code))
        sub_code = self.vm.code[start:end]
        print(cilly_vm_dis(sub_code, self.vm.constants, show_header=False))
        
    def interactive(self):
        """交互式调试"""
        print("\n" + "=" * 50)
        print("Cilly 交互式调试器")
        print("=" * 50)
        print("命令:")
        print("  s, step       - 单步执行")
        print("  s N           - 执行 N 步")
        print("  c, continue   - 继续执行")
        print("  b ADDR        - 设置断点")
        print("  rb ADDR       - 移除断点")
        print("  lb            - 列出断点")
        print("  w VAR         - 添加监视点")
        print("  p             - 打印状态")
        print("  d [ADDR] [N]  - 反汇编")
        print("  stack         - 打印栈")
        print("  vars          - 打印变量")
        print("  r, run        - 从头运行")
        print("  q, quit       - 退出")
        print("=" * 50 + "\n")
        
        self.print_state()
        self.print_current_instruction()
        
        while True:
            try:
                cmd = input("\n(cilly-dbg) ").strip()
            except EOFError:
                break
                
            if not cmd:
                continue
                
            self.history.append(cmd)
            parts = cmd.split()
            command = parts[0].lower()
            
            try:
                if command in ('q', 'quit', 'exit'):
                    print("[DEBUG] 退出调试器")
                    break
                    
                elif command in ('s', 'step'):
                    if len(parts) > 1:
                        n = int(parts[1])
                        self.step_n(n)
                    else:
                        self.step()
                    self.print_current_instruction()
                    
                elif command in ('c', 'continue'):
                    if not self.continue_execution():
                        print("[DEBUG] 程序执行完毕")
                    else:
                        self.print_state()
                        self.print_current_instruction()
                        
                elif command == 'b':
                    if len(parts) > 1:
                        addr = int(parts[1])
                        self.add_breakpoint(addr)
                    else:
                        print("[ERROR] 用法: b ADDR")
                        
                elif command == 'rb':
                    if len(parts) > 1:
                        addr = int(parts[1])
                        self.remove_breakpoint(addr)
                    else:
                        print("[ERROR] 用法: rb ADDR")
                        
                elif command == 'lb':
                    self.list_breakpoints()
                    
                elif command == 'w':
                    if len(parts) > 1:
                        self.add_watchpoint(parts[1])
                    else:
                        print("[ERROR] 用法: w VAR")
                        
                elif command == 'p':
                    self.print_state()
                    
                elif command == 'd':
                    start = int(parts[1]) if len(parts) > 1 else self.vm.pc
                    count = int(parts[2]) if len(parts) > 2 else 10
                    self.disassemble(start, count)
                    
                elif command == 'stack':
                    print(f"[STACK] {self.vm.stack}")
                    
                elif command == 'vars':
                    print(f"[GLOBALS] {self.vm.globals}")
                    if self.vm.call_stack:
                        frame = self.vm.current_frame()
                        print(f"[LOCALS] {frame.local_vars if frame else {}}")
                        
                elif command in ('r', 'run'):
                    self.vm.pc = 0
                    self.vm.stack = []
                    self.vm.globals = {}
                    self.vm.call_stack = []
                    self.step_count = 0
                    print("[DEBUG] 程序已重置")
                    self.print_current_instruction()
                    
                elif command == 'trace':
                    for line in self.vm.get_trace()[-20:]:
                        print(line)
                        
                else:
                    print(f"[ERROR] 未知命令: {command}")
                    
            except Exception as e:
                print(f"[ERROR] {e}")


def debug_bytecode(code: List[int], constants: List[Any] = None,
                   functions: Dict[str, Function] = None):
    """便捷函数：启动调试器"""
    debugger = CillyDebugger()
    debugger.load_program(code, constants, functions)
    debugger.interactive()


def debug_source(source: str):
    """便捷函数：调试源代码"""
    from cilly_compiler import compile_source
    
    code, constants, functions = compile_source(source, optimize=False)
    debug_bytecode(code, constants, functions)


# 导出
__all__ = ['CillyDebugger', 'debug_bytecode', 'debug_source']


if __name__ == "__main__":
    # 测试调试器
    from cilly_vm import OpCode
    
    # 简单的测试程序
    code = [
        OpCode.LOAD_CONST, 0,
        OpCode.STORE_VAR, 2,
        OpCode.LOAD_CONST, 1,
        OpCode.STORE_VAR, 3,
        OpCode.LOAD_VAR, 2,
        OpCode.LOAD_VAR, 3,
        OpCode.ADD,
        OpCode.PRINT_ITEM,
        OpCode.PRINT_NEWLINE,
        OpCode.HALT
    ]
    constants = [10, 20, "a", "b"]
    
    print("启动调试器...")
    print("测试程序: a=10, b=20, print(a+b)")
    debug_bytecode(code, constants)
