import os
import numpy as np
import networkx as nx
import pandas as pd
from multiprocessing import Pool, cpu_count
from tqdm import tqdm

# Set this to the folder containing one subfolder per subject.
# Each subject subfolder should contain a *_fiber_density.xlsx connectivity matrix.
base_path = r"<path_to_subject_connectivity_folder>"
false_adoption_time_path = r"<path_to_false_double_coo_adoption_time_matrices.npy>"
if base_path.startswith("<") or false_adoption_time_path.startswith("<"):
    raise ValueError("Please set base_path and false_adoption_time_path before running this script.")
# 定义一个函数来提取 Threshold_Seed1 和 Threshold_Seed2
def extract_thresholds(seed_pair, matrix):
    seed1, seed2 = seed_pair
    threshold_seed1 = matrix[seed1, seed1]
    threshold_seed2 = matrix[seed2, seed2]
    return threshold_seed1, threshold_seed2

def process_subject(subject_folder):
    # 从CSV文件加载结构连接矩阵
    import numpy as np
    import networkx as nx
    import pandas as pd
    # 从CSV文件加载结构连接矩阵
    excel_file = os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_fiber_density.xlsx")
    df = pd.read_excel(excel_file)
    connectivity_matrix = df.to_numpy()
    left_indices = [i for i in range(0, 90, 2)]
    right_indices = [i for i in range(1, 90, 2)]
    ordered_indices = left_indices + right_indices
    ordered_matrix = connectivity_matrix[np.ix_(ordered_indices, ordered_indices)]
    G = nx.from_numpy_array(ordered_matrix, create_using=nx.DiGraph)
    num_nodes = ordered_matrix.shape[0]

    def update_states_double_seed(G, states, threshold):
        new_states = states.copy()
        for node in G.nodes:
            if states[node] == 0:
                neighbors = list(G.predecessors(node))
                active_neighbors_weight = sum(
                    ordered_matrix[neighbor, node] * states[neighbor] for neighbor in neighbors)
                total_input_weight = sum(ordered_matrix[neighbor, node] for neighbor in neighbors)
                if total_input_weight > 0 and active_neighbors_weight / total_input_weight >= threshold:
                    new_states[node] = 1
        return new_states

    # 初始化存储所有阈值和传播时间矩阵的字典
    threshold_matrices_double_seed_coo = {}

    for seed1 in range(num_nodes):
        for seed2 in range(seed1 + 1, num_nodes):
            threshold = 0.5
            # 找到可以触发全局级联的最小阈值
            while threshold > 0:
                states = np.zeros(num_nodes)
                states[seed1] = 1
                states[seed2] = 1
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed1] = 0
                adoption_times[seed2] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states_double_seed(G, states, threshold)
                    if np.array_equal(new_states, states):
                        active = False
                    else:
                        time_step += 1
                        states = new_states
                        for node, state in enumerate(states):
                            if state == 1 and adoption_times[node] == -1:
                                adoption_times[node] = time_step

                if np.all(adoption_times >= 0):  # 全局级联成功
                    thresholds = np.linspace(threshold / 5, threshold, 5)
                    threshold_matrices_double_seed_coo[(seed1, seed2)] = thresholds
                    break
                threshold -= 0.0001  # 减小阈值

    # 保存最大阈值下的传播步数及其阈值矩阵
    np.save(os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_coo_threshold_matrices.npy"),
            threshold_matrices_double_seed_coo)  # 保存阈值矩阵

    # 初始化存储数据的列表
    data_list = []
    false_adoption_time_matrices_double_seed_coo = np.load(
        false_adoption_time_path,
        allow_pickle=True).item()
    # 遍历adoption_time_matrices_double_seed字典
    for key, times in false_adoption_time_matrices_double_seed_coo.items():
        seed1, seed2, threshold_index = key  # 提取seed pair和阈值索引
        data_list.append({
            'SeedPair': (seed1, seed2),
            'Threshold': threshold_matrices_double_seed_coo[(seed1, seed2)][threshold_index],  # 获取对应的阈值
        })

    # 将数据转换为DataFrame
    df = pd.DataFrame(data_list)
    # 找到每个 SeedPair 对应的最大阈值的行索引
    max_threshold_idx = df.groupby('SeedPair')['Threshold'].idxmax()

    # 根据找到的索引提取对应的行
    max_threshold_df = df.loc[max_threshold_idx].reset_index(drop=True)

    single_double_threshold_df = max_threshold_df

    single_threshold_matrices = np.load(
        os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_threshold_matrices.npy"),
        allow_pickle=True).item()
    single_adoption_time_matrices = np.load(
        os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_adoption_time_matrices.npy"),
        allow_pickle=True).item()
    single_max_threshold_adoption_time_matrices = np.full((num_nodes, num_nodes), 0)
    single_max_threshold_matrices = np.zeros((num_nodes, num_nodes))
    for seed in range(num_nodes):
        single_max_threshold_adoption_time_matrices[seed] = single_adoption_time_matrices[(seed, 4)]
    for i in range(num_nodes):
        for j in range(num_nodes):
            single_max_threshold_matrices[i][j] = single_threshold_matrices[i][4]

    # 使用 apply 方法将 Threshold_Seed1 和 Threshold_Seed2 添加到数据框
    single_double_threshold_df[['Threshold_Seed1', 'Threshold_Seed2']] = single_double_threshold_df['SeedPair'].apply(
        lambda pair: extract_thresholds(pair, single_max_threshold_matrices)).apply(pd.Series)

    single_double_threshold_df['min_Threshold'] = single_double_threshold_df[
        ['Threshold', 'Threshold_Seed1', 'Threshold_Seed2']].min(axis=1)

    min_threshold_matrices_double_seed_coo = {}
    adoption_time_matrices_double_seed_coo = {}

    min_threshold_matrices_double_seed_coo = {}

    adoption_time_matrices_double_seed_coo = {}

    for seed1 in range(num_nodes):
        for seed2 in range(seed1 + 1, num_nodes):
            threshold = single_double_threshold_df[(single_double_threshold_df['SeedPair'] == (seed1, seed2)) | (
                        single_double_threshold_df['SeedPair'] == (seed1, seed2))]['min_Threshold'].values
            thresholds = np.linspace(threshold / 5, threshold, 5)
            min_threshold_matrices_double_seed_coo[(seed1, seed2)] = thresholds
            for i, th in enumerate(thresholds):
                # 重新运行动态模型以获取不同阈值下的传播时间
                states = np.full(num_nodes, 0)
                states[seed1] = 1
                states[seed2] = 1
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed1] = 0
                adoption_times[seed2] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states_double_seed(G, states, th)
                    if np.array_equal(new_states, states):
                        active = False
                    else:
                        time_step += 1
                        states = new_states
                        for node, state in enumerate(states):
                            if state == 1 and adoption_times[node] == -1:
                                adoption_times[node] = time_step
                adoption_time_matrices_double_seed_coo[(seed1, seed2, i)] = adoption_times.copy()
    np.save(
        os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_coo_adoption_time_matrices.npy"),
        adoption_time_matrices_double_seed_coo)

    adoption_time_matrices_double_seed_coo_seed1 = {}
    adoption_time_matrices_double_seed_coo_seed2 = {}

    def update_states(G, states, threshold):
        new_states = states.copy()
        for node in G.nodes:
            if states[node] == 0:
                neighbors = list(G.predecessors(node))
                active_neighbors_weight = sum(
                    ordered_matrix[neighbor, node] * states[neighbor] for neighbor in neighbors)
                total_input_weight = sum(ordered_matrix[neighbor, node] for neighbor in neighbors)
                if total_input_weight > 0 and active_neighbors_weight / total_input_weight >= threshold:
                    new_states[node] = 1
        return new_states

    for seed1 in range(num_nodes):
        for seed2 in range(seed1 + 1, num_nodes):
            threshold = single_double_threshold_df[(single_double_threshold_df['SeedPair'] == (seed1, seed2)) | (
                        single_double_threshold_df['SeedPair'] == (seed1, seed2))]['min_Threshold'].values
            thresholds = np.linspace(threshold / 5, threshold, 5)
            for i, th in enumerate(thresholds):
                # 重新运行动态模型以获取不同阈值下的传播时间
                states = np.full(num_nodes, 0)
                states[seed1] = 1
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed1] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states(G, states, th)
                    if np.array_equal(new_states, states):
                        active = False
                    else:
                        time_step += 1
                        states = new_states
                        for node, state in enumerate(states):
                            if state == 1 and adoption_times[node] == -1:
                                adoption_times[node] = time_step
                adoption_time_matrices_double_seed_coo_seed1[(seed1, seed2, i)] = adoption_times.copy()

                states = np.full(num_nodes, 0)
                states[seed2] = 1
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed2] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states(G, states, th)
                    if np.array_equal(new_states, states):
                        active = False
                    else:
                        time_step += 1
                        states = new_states
                        for node, state in enumerate(states):
                            if state == 1 and adoption_times[node] == -1:
                                adoption_times[node] = time_step
                adoption_time_matrices_double_seed_coo_seed2[(seed1, seed2, i)] = adoption_times.copy()

    np.save(os.path.join(subject_folder,
                         f"{os.path.basename(subject_folder)}_double_seed_coo_seed1_adoption_time_matrices.npy"),
            adoption_time_matrices_double_seed_coo_seed1)
    np.save(os.path.join(subject_folder,
                         f"{os.path.basename(subject_folder)}_double_seed_coo_seed2_adoption_time_matrices.npy"),
            adoption_time_matrices_double_seed_coo_seed2)

    # 创建一个空的列表来存储数据
    data = []

    # 遍历字典，整理数据
    for seed_pair, thresholds in min_threshold_matrices_double_seed_coo.items():
        for threshold in thresholds.flatten():  # 使用 flatten() 将数组展平成一维
            data.append({'SeedPair': seed_pair, 'threshold': threshold})
    max_double_adoption_time = [np.max(arr) for arr in adoption_time_matrices_double_seed_coo.values()]
    # 将结果组合成一个NumPy数组
    max_double_adoption_time_array = np.array(max_double_adoption_time)

    max_adoption_time_seed1 = [np.max(arr) for arr in adoption_time_matrices_double_seed_coo_seed1.values()]
    # 将结果组合成一个NumPy数组
    max_adoption_time_seed1_array = np.array(max_adoption_time_seed1)

    max_adoption_time_seed2 = [np.max(arr) for arr in adoption_time_matrices_double_seed_coo_seed2.values()]
    # 将结果组合成一个NumPy数组
    max_adoption_time_seed2_array = np.array(max_adoption_time_seed2)

    # 将数据转换为 DataFrame
    double_cal_coo_df = pd.DataFrame(data)
    double_cal_coo_df['double_seed_adoption_time'] = max_double_adoption_time_array
    double_cal_coo_df['single_seed1_adoption_time'] = max_adoption_time_seed1_array
    double_cal_coo_df['single_seed2_adoption_time'] = max_adoption_time_seed2_array

    idx = double_cal_coo_df.groupby('SeedPair')['threshold'].idxmax()

    # 使用这些索引提取对应的行
    max_double_cal_coo_df = double_cal_coo_df.loc[idx].reset_index(drop=True)


    # 计算 acceleration_ratio
    max_double_cal_coo_df['acceleration_ratio'] = (
            (max_double_cal_coo_df[['single_seed1_adoption_time', 'single_seed2_adoption_time']].min(axis=1)
             - max_double_cal_coo_df['double_seed_adoption_time'])
            / max_double_cal_coo_df[['single_seed1_adoption_time', 'single_seed2_adoption_time']].min(axis=1)
    )

    num_seeds = max_double_cal_coo_df['SeedPair'].apply(lambda x: max(x)).max() + 1  # 确定种子数目

    # 初始化一个矩阵来存储 acceleration_ratio
    heatmap_matrix = np.zeros((num_seeds, num_seeds))

    # 遍历每个 SeedPair，填充上三角矩阵
    for _, row in max_double_cal_coo_df.iterrows():
        seed1, seed2 = row['SeedPair']
        heatmap_matrix[seed1, seed2] = row['acceleration_ratio']
        heatmap_matrix[seed2, seed1] = row['acceleration_ratio']  # 对称地填充下三角部分

    # 设置对角线为 0
    np.fill_diagonal(heatmap_matrix, 0)
    double_seed_coo_acceleration_ratio = pd.DataFrame(heatmap_matrix)
    double_seed_coo_acceleration_ratio.to_csv(
        os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_coo_acceleration_ratio.csv"))

    print(f"Finished processing subject: {os.path.basename(subject_folder)}")


def main():
    # 批量处理所有被试文件夹并行化
    subject_folders = [os.path.join(base_path, folder) for folder in os.listdir(base_path) if
                       os.path.isdir(os.path.join(base_path, folder))]

    # 创建一个进程池，并行处理每个被试文件夹，并使用tqdm显示进度条
    with Pool(processes=11) as pool:
        for _ in tqdm(pool.imap_unordered(process_subject, subject_folders), total=len(subject_folders)):
            pass

    print("All subjects processed.")


if __name__ == "__main__":
    main()
