"""
Cilly 测试程序集
包含各种测试用例，用于测试虚拟机和编译器
"""

from cilly_vm import OpCode, CillyVM, Function, run_bytecode
from cilly_compiler import compile_source, compile_and_run
from cilly_disassembler import cilly_vm_dis


def print_separator(title: str):
    """打印分隔符"""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)


# ==================== 汇编程序测试（直接字节码）====================

def test_sum_1_to_n_asm():
    """汇编测试：计算 1+2+3+...+n"""
    print_separator("汇编测试: 1+2+...+n (n=10)")
    
    # 常量池: [0]=n的值, [1]=1, [2]=0, [3]="sum", [4]="i"
    constants = [10, 1, 0, "sum", "i"]
    
    code = [
        # sum = 0
        OpCode.LOAD_CONST, 2,     # 0-1: 加载 0
        OpCode.STORE_VAR, 3,      # 2-3: 存储到 sum
        
        # i = 1  
        OpCode.LOAD_CONST, 1,     # 4-5: 加载 1
        OpCode.STORE_VAR, 4,      # 6-7: 存储到 i
        
        # while (i <= n) {
        # 8: 循环开始
        OpCode.LOAD_VAR, 4,       # 8-9: 加载 i
        OpCode.LOAD_CONST, 0,     # 10-11: 加载 n (10)
        OpCode.LE,                # 12: i <= n
        OpCode.JMP_FALSE, 31,     # 13-14: 如果假，跳到循环结束(地址31)
        
        # sum = sum + i
        OpCode.LOAD_VAR, 3,       # 15-16: 加载 sum
        OpCode.LOAD_VAR, 4,       # 17-18: 加载 i
        OpCode.ADD,               # 19: sum + i
        OpCode.STORE_VAR, 3,      # 20-21: 存储到 sum
        
        # i = i + 1
        OpCode.LOAD_VAR, 4,       # 22-23: 加载 i
        OpCode.LOAD_CONST, 1,     # 24-25: 加载 1
        OpCode.ADD,               # 26: i + 1
        OpCode.STORE_VAR, 4,      # 27-28: 存储到 i
        
        OpCode.JMP, 8,            # 29-30: 跳回循环开始
        # }
        
        # print(sum)
        OpCode.LOAD_VAR, 3,       # 31-32: 加载 sum
        OpCode.PRINT_ITEM,        # 33: 输出
        OpCode.PRINT_NEWLINE,     # 34: 换行
        
        OpCode.HALT               # 35: 结束
    ]
    
    print("字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    run_bytecode(code, constants)
    print("预期结果: 55")


def test_arithmetic_asm():
    """汇编测试：四则运算"""
    print_separator("汇编测试: 四则运算 (3+5)*2-10/2")
    
    constants = [3, 5, 2, 10]
    
    code = [
        OpCode.LOAD_CONST, 0,     # 3
        OpCode.LOAD_CONST, 1,     # 5
        OpCode.ADD,               # 3+5=8
        OpCode.LOAD_CONST, 2,     # 2
        OpCode.MUL,               # 8*2=16
        OpCode.LOAD_CONST, 3,     # 10
        OpCode.LOAD_CONST, 2,     # 2
        OpCode.DIV,               # 10/2=5
        OpCode.SUB,               # 16-5=11
        OpCode.PRINT_ITEM,
        OpCode.PRINT_NEWLINE,
        OpCode.HALT
    ]
    
    print("字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    run_bytecode(code, constants)
    print("预期结果: 11")


def test_condition_asm():
    """汇编测试：条件判断"""
    print_separator("汇编测试: 条件判断 if (5 > 3)")
    
    constants = [5, 3, "5 > 3 is true", "5 > 3 is false"]
    
    code = [
        OpCode.LOAD_CONST, 0,     # 5
        OpCode.LOAD_CONST, 1,     # 3
        OpCode.GT,                # 5 > 3
        OpCode.JMP_FALSE, 13,     # 如果假，跳到 else
        
        # then 分支
        OpCode.LOAD_CONST, 2,     # "5 > 3 is true"
        OpCode.PRINT_ITEM,
        OpCode.PRINT_NEWLINE,
        OpCode.JMP, 18,           # 跳过 else
        
        # else 分支 (地址13)
        OpCode.LOAD_CONST, 3,     # "5 > 3 is false"
        OpCode.PRINT_ITEM,
        OpCode.PRINT_NEWLINE,
        
        # 结束 (地址18)
        OpCode.HALT
    ]
    
    print("字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    run_bytecode(code, constants)
    print("预期结果: 5 > 3 is true")


def test_function_call_asm():
    """汇编测试：函数调用"""
    print_separator("汇编测试: 函数调用 (计算 add(3, 5))")
    
    constants = [3, 5, "add", "a", "b"]
    
    # 定义 add 函数
    add_func = Function(
        name="add",
        param_count=2,
        local_count=0,
        code_addr=13,
        param_names=["a", "b"]
    )
    
    code = [
        # 主程序
        OpCode.LOAD_CONST, 0,     # 0: 加载 3
        OpCode.LOAD_CONST, 1,     # 2: 加载 5
        OpCode.CALL, 2, 2,        # 4: 调用 add(3, 5)
        OpCode.PRINT_ITEM,        # 7: 打印结果
        OpCode.PRINT_NEWLINE,     # 8: 换行
        OpCode.HALT,              # 9: 结束
        
        # 填充到地址13
        OpCode.NOP,               # 10
        OpCode.NOP,               # 11
        OpCode.NOP,               # 12
        
        # add 函数 (地址13)
        OpCode.LOAD_VAR, 3,       # 13: 加载 a
        OpCode.LOAD_VAR, 4,       # 15: 加载 b
        OpCode.ADD,               # 17: a + b
        OpCode.RETURN,            # 18: 返回
    ]
    
    functions = {"add": add_func}
    
    print("字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    vm = CillyVM()
    vm.load_program(code, constants, functions)
    vm.run()
    print("预期结果: 8")


def test_factorial_asm():
    """汇编测试：递归函数（阶乘）"""
    print_separator("汇编测试: 递归阶乘 factorial(5)")
    
    constants = [5, "factorial", "n", 1, 0]
    
    # 定义 factorial 函数
    factorial_func = Function(
        name="factorial",
        param_count=1,
        local_count=0,
        code_addr=10,
        param_names=["n"]
    )
    
    code = [
        # 主程序
        OpCode.LOAD_CONST, 0,     # 0: 加载 5
        OpCode.CALL, 1, 1,        # 2: 调用 factorial(5)
        OpCode.PRINT_ITEM,        # 5: 打印结果
        OpCode.PRINT_NEWLINE,     # 6: 换行
        OpCode.HALT,              # 7: 结束
        
        # 填充
        OpCode.NOP,               # 8
        OpCode.NOP,               # 9
        
        # factorial 函数 (地址10)
        # if (n <= 1) return 1
        OpCode.LOAD_VAR, 2,       # 10: 加载 n
        OpCode.LOAD_CONST, 3,     # 12: 加载 1
        OpCode.LE,                # 14: n <= 1
        OpCode.JMP_FALSE, 20,     # 15: 如果假，跳到递归
        
        # 基本情况: return 1
        OpCode.LOAD_CONST, 3,     # 17: 加载 1
        OpCode.RETURN,            # 19: 返回
        
        # 递归情况: return n * factorial(n-1)
        OpCode.LOAD_VAR, 2,       # 20: 加载 n
        OpCode.LOAD_VAR, 2,       # 22: 加载 n
        OpCode.LOAD_CONST, 3,     # 24: 加载 1
        OpCode.SUB,               # 26: n - 1
        OpCode.CALL, 1, 1,        # 27: 调用 factorial(n-1)
        OpCode.MUL,               # 30: n * factorial(n-1)
        OpCode.RETURN,            # 31: 返回
    ]
    
    functions = {"factorial": factorial_func}
    
    print("字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    vm = CillyVM()
    vm.load_program(code, constants, functions)
    vm.run()
    print("预期结果: 120")


# ==================== 编译器测试（Cilly 源代码）====================

def test_sum_1_to_n_compile():
    """编译器测试：计算 1+2+...+n"""
    print_separator("编译器测试: 1+2+...+n")
    
    source = """
    var sum = 0;
    var i = 1;
    var n = 10;
    
    while (i <= n) {
        sum = sum + i;
        i = i + 1;
    }
    
    print(sum);
    """
    
    print("源代码:")
    print(source)
    
    code, constants, functions = compile_source(source)
    print("\n生成的字节码:")
    print(cilly_vm_dis(code, constants))
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 55")


def test_arithmetic_compile():
    """编译器测试：四则运算"""
    print_separator("编译器测试: 四则运算")
    
    source = """
    var a = 10;
    var b = 3;
    
    print(a + b);
    print(a - b);
    print(a * b);
    print(a / b);
    print(a % b);
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 13, 7, 30, 3, 1")


def test_condition_compile():
    """编译器测试：条件判断"""
    print_separator("编译器测试: 条件判断")
    
    source = """
    var x = 10;
    
    if (x > 5) {
        print(1);
    } else {
        print(0);
    }
    
    if (x < 5) {
        print(1);
    } else {
        print(0);
    }
    
    if (x == 10) {
        print(1);
    }
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 1, 0, 1")


def test_while_loop_compile():
    """编译器测试：while 循环"""
    print_separator("编译器测试: while 循环")
    
    source = """
    var i = 0;
    while (i < 5) {
        print(i);
        i = i + 1;
    }
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 0 1 2 3 4 (每行一个)")


def test_for_loop_compile():
    """编译器测试：for 循环"""
    print_separator("编译器测试: for 循环")
    
    source = """
    var sum = 0;
    for (var i = 1; i <= 5; i = i + 1) {
        sum = sum + i;
    }
    print(sum);
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 15")


def test_function_compile():
    """编译器测试：函数调用"""
    print_separator("编译器测试: 函数调用")
    
    source = """
    function add(a, b) {
        return a + b;
    }
    
    function multiply(a, b) {
        return a * b;
    }
    
    var result = add(3, 5);
    print(result);
    
    result = multiply(4, 6);
    print(result);
    
    print(add(multiply(2, 3), 4));
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 8, 24, 10")


def test_factorial_compile():
    """编译器测试：递归阶乘"""
    print_separator("编译器测试: 递归阶乘")
    
    source = """
    function factorial(n) {
        if (n <= 1) {
            return 1;
        }
        return n * factorial(n - 1);
    }
    
    print(factorial(1));
    print(factorial(5));
    print(factorial(6));
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 1, 120, 720")


def test_fibonacci_compile():
    """编译器测试：斐波那契数列"""
    print_separator("编译器测试: 斐波那契数列")
    
    source = """
    function fib(n) {
        if (n <= 1) {
            return n;
        }
        return fib(n - 1) + fib(n - 2);
    }
    
    var i = 0;
    while (i <= 10) {
        print(fib(i));
        i = i + 1;
    }
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 0 1 1 2 3 5 8 13 21 34 55 (每行一个)")


def test_nested_loops_compile():
    """编译器测试：嵌套循环"""
    print_separator("编译器测试: 嵌套循环（打印乘法表部分）")
    
    source = """
    var i = 1;
    while (i <= 3) {
        var j = 1;
        while (j <= 3) {
            print(i * j);
            j = j + 1;
        }
        i = i + 1;
    }
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 1 2 3 2 4 6 3 6 9 (每行一个)")


def test_logical_operators_compile():
    """编译器测试：逻辑运算符"""
    print_separator("编译器测试: 逻辑运算符")
    
    source = """
    var a = 5;
    var b = 3;
    
    if (a > 3 && b < 5) {
        print(1);
    } else {
        print(0);
    }
    
    if (a < 3 || b < 5) {
        print(1);
    } else {
        print(0);
    }
    
    if (!false) {
        print(1);
    }
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 1, 1, 1")


def test_complex_expression_compile():
    """编译器测试：复杂表达式"""
    print_separator("编译器测试: 复杂表达式")
    
    source = """
    var result = (2 + 3) * 4 - 10 / 2;
    print(result);
    
    result = 1 + 2 * 3 + 4;
    print(result);
    
    result = -5 + 10;
    print(result);
    """
    
    print("源代码:")
    print(source)
    
    print("\n运行结果:")
    compile_and_run(source)
    print("预期结果: 15, 11, 5")


# ==================== 主函数 ====================

def run_all_tests():
    """运行所有测试"""
    print("\n" + "#" * 70)
    print("#" + " " * 20 + "Cilly VM 测试套件" + " " * 21 + "#")
    print("#" * 70)
    
    # 汇编程序测试
    print("\n>>> 第一部分：汇编程序测试（直接字节码）<<<\n")
    test_sum_1_to_n_asm()
    test_arithmetic_asm()
    test_condition_asm()
    test_function_call_asm()
    test_factorial_asm()
    
    # 编译器测试
    print("\n>>> 第二部分：编译器测试（Cilly 源代码）<<<\n")
    test_sum_1_to_n_compile()
    test_arithmetic_compile()
    test_condition_compile()
    test_while_loop_compile()
    test_for_loop_compile()
    test_function_compile()
    test_factorial_compile()
    test_fibonacci_compile()
    test_nested_loops_compile()
    test_logical_operators_compile()
    test_complex_expression_compile()
    
    print("\n" + "#" * 70)
    print("#" + " " * 20 + "所有测试完成！" + " " * 23 + "#")
    print("#" * 70 + "\n")


if __name__ == "__main__":
    run_all_tests()
