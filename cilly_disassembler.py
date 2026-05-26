"""
Cilly 反汇编器
将字节码转换为可读的汇编形式
"""

from typing import List, Any, Optional
from cilly_vm import OpCode


# 指令信息：(操作数个数, 格式化函数)
INSTRUCTION_INFO = {
    OpCode.PUSH: (1, lambda ops, consts: f"{ops[0]}"),
    OpCode.POP: (0, None),
    OpCode.DUP: (0, None),
    OpCode.LOAD_CONST: (1, lambda ops, consts: f"{ops[0]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.LOAD_TRUE: (0, None),
    OpCode.LOAD_FALSE: (0, None),
    OpCode.LOAD_NULL: (0, None),
    OpCode.LOAD_VAR: (1, lambda ops, consts: f"{ops[0]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.STORE_VAR: (1, lambda ops, consts: f"{ops[0]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.LOAD_LOCAL: (1, lambda ops, consts: f"{ops[0]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.STORE_LOCAL: (1, lambda ops, consts: f"{ops[0]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.ADD: (0, None),
    OpCode.SUB: (0, None),
    OpCode.MUL: (0, None),
    OpCode.DIV: (0, None),
    OpCode.MOD: (0, None),
    OpCode.NEG: (0, None),
    OpCode.EQ: (0, None),
    OpCode.NE: (0, None),
    OpCode.LT: (0, None),
    OpCode.LE: (0, None),
    OpCode.GT: (0, None),
    OpCode.GE: (0, None),
    OpCode.AND: (0, None),
    OpCode.OR: (0, None),
    OpCode.NOT: (0, None),
    OpCode.JMP: (1, lambda ops, consts: f"@{ops[0]:04d}"),
    OpCode.JMP_TRUE: (1, lambda ops, consts: f"@{ops[0]:04d}"),
    OpCode.JMP_FALSE: (1, lambda ops, consts: f"@{ops[0]:04d}"),
    OpCode.CALL: (2, lambda ops, consts: f"{ops[0]}, {ops[1]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}({ops[1]} args)"),
    OpCode.RETURN: (0, None),
    OpCode.MAKE_CLOSURE: (2, lambda ops, consts: f"{ops[0]}, {ops[1]}    ; {consts[ops[0]] if ops[0] < len(consts) else '?'}"),
    OpCode.INPUT_INT: (0, None),
    OpCode.PRINT_ITEM: (0, None),
    OpCode.PRINT_WHITESPACE: (0, None),
    OpCode.PRINT_NEWLINE: (0, None),
    OpCode.HALT: (0, None),
    OpCode.NOP: (0, None),
    OpCode.BREAKPOINT: (0, None),
}


def cilly_vm_dis(code: List[int], consts: List[Any] = None, 
                 show_bytes: bool = False, show_header: bool = True) -> str:
    """
    反汇编字节码
    
    Args:
        code: 字节码列表
        consts: 常量池
        show_bytes: 是否显示原始字节
        show_header: 是否显示头部信息
        
    Returns:
        反汇编后的字符串
    """
    if consts is None:
        consts = []
        
    lines = []
    
    # 头部信息
    if show_header:
        lines.append("=" * 60)
        lines.append("Cilly Disassembler Output")
        lines.append("=" * 60)
        lines.append(f"Code length: {len(code)} bytes")
        lines.append(f"Constants: {len(consts)}")
        if consts:
            lines.append("\nConstant Pool:")
            for i, c in enumerate(consts):
                lines.append(f"  [{i:3d}] {type(c).__name__:10s} {repr(c)}")
        lines.append("\nDisassembly:")
        lines.append("-" * 60)
    
    pc = 0
    while pc < len(code):
        addr = pc
        opcode = code[pc]
        pc += 1
        
        # 获取操作码名称
        try:
            op_enum = OpCode(opcode)
            op_name = op_enum.name
            info = INSTRUCTION_INFO.get(op_enum, (0, None))
        except ValueError:
            op_name = f"UNKNOWN({opcode})"
            info = (0, None)
            
        operand_count, formatter = info
        
        # 读取操作数
        operands = []
        for _ in range(operand_count):
            if pc < len(code):
                operands.append(code[pc])
                pc += 1
            else:
                operands.append("?")
                
        # 格式化输出
        if show_bytes:
            # 显示原始字节
            bytes_str = ' '.join(f'{b:02x}' for b in [opcode] + operands)
            bytes_str = bytes_str.ljust(12)
            line = f"{addr:04d}  {bytes_str}  {op_name}"
        else:
            line = f"{addr:04d}  {op_name}"
            
        # 添加操作数
        if operands and formatter:
            line += " " + formatter(operands, consts)
        elif operands:
            line += " " + ", ".join(str(o) for o in operands)
            
        lines.append(line)
        
    return "\n".join(lines)


def disassemble_function(name: str, func, code: List[int], 
                         consts: List[Any]) -> str:
    """反汇编单个函数"""
    lines = []
    lines.append(f"\nFunction: {name}")
    lines.append(f"  Parameters: {func.param_count} ({', '.join(func.param_names)})")
    lines.append(f"  Locals: {func.local_count}")
    lines.append(f"  Code address: {func.code_addr}")
    lines.append("-" * 40)
    
    # 找到函数代码范围（简化处理：到下一个RETURN或文件末尾）
    start = func.code_addr
    end = len(code)
    
    # 尝试找到函数结束位置
    pc = start
    depth = 0
    while pc < len(code):
        op = code[pc]
        if op == OpCode.RETURN:
            end = pc + 1
            break
        pc += 1
        if op in INSTRUCTION_INFO:
            pc += INSTRUCTION_INFO[OpCode(op)][0]
            
    # 反汇编函数代码
    func_code = code[start:end]
    
    pc = 0
    while pc < len(func_code):
        addr = start + pc
        opcode = func_code[pc]
        pc += 1
        
        try:
            op_enum = OpCode(opcode)
            op_name = op_enum.name
            info = INSTRUCTION_INFO.get(op_enum, (0, None))
        except ValueError:
            op_name = f"UNKNOWN({opcode})"
            info = (0, None)
            
        operand_count, formatter = info
        
        operands = []
        for _ in range(operand_count):
            if pc < len(func_code):
                operands.append(func_code[pc])
                pc += 1
                
        line = f"  {addr:04d}  {op_name}"
        if operands and formatter:
            line += " " + formatter(operands, consts)
        elif operands:
            line += " " + ", ".join(str(o) for o in operands)
            
        lines.append(line)
        
    return "\n".join(lines)


def pretty_print_bytecode(code: List[int], consts: List[Any] = None):
    """美化打印字节码"""
    print(cilly_vm_dis(code, consts, show_bytes=True))


def export_to_file(code: List[int], consts: List[Any], 
                   filename: str, functions: dict = None):
    """导出反汇编结果到文件"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(cilly_vm_dis(code, consts))
        
        if functions:
            f.write("\n\n")
            f.write("=" * 60)
            f.write("\nFunctions:\n")
            for name, func in functions.items():
                f.write(disassemble_function(name, func, code, consts))
                f.write("\n")


# 导出
__all__ = ['cilly_vm_dis', 'disassemble_function', 'pretty_print_bytecode', 'export_to_file']


if __name__ == "__main__":
    # 测试反汇编器
    from cilly_vm import OpCode
    
    # 示例字节码：计算 1 + 2 并输出
    code = [
        OpCode.LOAD_CONST, 0,
        OpCode.LOAD_CONST, 1,
        OpCode.ADD,
        OpCode.PRINT_ITEM,
        OpCode.PRINT_NEWLINE,
        OpCode.HALT
    ]
    consts = [1, 2]
    
    print(cilly_vm_dis(code, consts, show_bytes=True))
