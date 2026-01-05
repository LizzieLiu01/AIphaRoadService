import csv


def read_txt_file(file_path):
    """
    读取txt文件，按回车分割行，按||分割列
    """
    # 存储数据的列表
    data = []

    # 读取文件
    with open(file_path, 'r', encoding='utf-8') as file:
        # 按行读取文件
        lines = file.readlines()

        # 处理每一行
        for line_num, line in enumerate(lines):
            # 去除行尾的换行符和空白字符
            line = line.strip()

            if not line:  # 跳过空行
                continue

            # 按||分割列
            columns = line.split('||')

            # 添加到数据列表
            data.append({
                'line_number': line_num + 1,
                'original_line': line,
                'columns': columns,
                'column_count': len(columns)
            })

    return data


def process_txt_data(file_path, output_csv=None):
    """
    处理txt数据，并可选保存为CSV文件
    """
    # 读取数据
    data = read_txt_file(file_path)

    if not data:
        print("文件为空或没有有效数据")
        return

    # 获取表头（第一行）
    headers = data[0]['columns'] if data else []

    print(f"文件共有 {len(data)} 行数据")
    print(f"表头包含 {len(headers)} 列: {headers}")

    # 显示前几行数据预览
    print("\n前3行数据预览：")
    for i in range(min(3, len(data))):
        print(f"\n第{i + 1}行:")
        print(f"  原始行: {data[i]['original_line'][:100]}..." if len(
            data[i]['original_line']) > 100 else f"  原始行: {data[i]['original_line']}")
        print(f"  列数: {data[i]['column_count']}")
        print(f"  列数据: {data[i]['columns'][:5]}...")  # 只显示前5列

    # 如果指定了输出文件，保存为CSV
    if output_csv:
        save_to_csv(data, headers, output_csv)

    return data, headers


def save_to_csv(data, headers, output_file):
    """
    将数据保存为CSV文件
    """
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        # 创建CSV写入器
        writer = csv.writer(csvfile)

        # 写入表头
        writer.writerow(headers)

        # 写入数据行（跳过表头行）
        for row in data[1:]:
            writer.writerow(row['columns'])

    print(f"\n数据已保存到CSV文件: {output_file}")


def analyze_data_structure(data):
    """
    分析数据结构，检查列数一致性
    """
    print("\n数据结构分析：")

    # 统计各行列数分布
    column_counts = {}
    for row in data:
        cnt = row['column_count']
        column_counts[cnt] = column_counts.get(cnt, 0) + 1

    print("列数分布：")
    for cnt, count in sorted(column_counts.items()):
        print(f"  {cnt}列: {count}行")

    # 检查是否有行列数不一致的情况
    if len(column_counts) > 1:
        print("\n警告：发现行列数不一致的情况！")
        print("行号和对应的列数：")
        for row in data:
            if row['column_count'] != list(column_counts.keys())[0]:
                print(f"  第{row['line_number']}行: {row['column_count']}列")


# 使用示例
if __name__ == "__main__":
    # 文件路径
    file_path = r'C:/Users/Administrator/Desktop/odpscmd_public_0.48.0/data/test_2.txt'

    # 处理数据
    data, headers = process_txt_data(file_path)

    # 分析数据结构
    analyze_data_structure(data)

    # 可选：保存为CSV文件
    # process_txt_data(file_path, output_csv='output.csv')

    # 如果需要将数据转换为字典列表格式
    dict_data = []
    if data and headers:
        for row in data[1:]:  # 跳过表头
            row_dict = dict(zip(headers, row['columns']))
            dict_data.append(row_dict)

        print(f"\n转换为字典列表格式，共{len(dict_data)}条记录")
        print("第一条记录示例：")
        for key, value in list(dict_data[0].items())[:10]:  # 只显示前10个字段
            print(f"  {key}: {value[:50]}..." if isinstance(value, str) and len(value) > 50 else f"  {key}: {value}")