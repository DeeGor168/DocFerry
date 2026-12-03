import sys
import os
from markitdown import MarkItDown


def default_output_path(input_file):
    """按原规则生成输出路径：与源文件同目录、同名 .md。"""
    base_name, _ = os.path.splitext(input_file)
    return f"{base_name}.md"


def convert_file(input_file, output_file=None):
    """转换单个文件并返回生成的 Markdown 绝对路径，供命令行和 GUI 共用。"""
    input_file = os.path.abspath(input_file)
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"找不到文件 '{input_file}'，请检查路径。")

    output_file = os.path.abspath(output_file or default_output_path(input_file))
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    result = MarkItDown().convert(input_file)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(result.text_content)

    return output_file


def main():
    # 1. 检查是否传入了参数
    if len(sys.argv) < 2:
        print("用法: python convert_doc.py <文件路径或文件名>")
        sys.exit(1)

    # 2. 获取传入的文件路径
    input_arg = sys.argv[1]

    # 转换为绝对路径，确保在不同目录下运行都能找到文件
    input_file = os.path.abspath(input_arg)

    if not os.path.exists(input_file):
        print(f"错误：找不到文件 '{input_file}'，请检查路径。")
        sys.exit(1)

    print(f"正在准备解析: {input_file} ...")

    # 3. 执行转换
    try:
        output_file = convert_file(input_file)
        print(f"✅ 转换成功！已生成: {output_file}")
    except Exception as e:
        print(f"❌ 转换过程中出现错误: {e}")


if __name__ == "__main__":
    main()
