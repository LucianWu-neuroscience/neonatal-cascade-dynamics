# import os
import numpy as np
import networkx as nx
import pandas as pd
import multiprocessing
import os
# Set this to the folder containing one subfolder per subject.
# Each subject subfolder should contain a *_fiber_density.xlsx connectivity matrix.
base_path = r"<path_to_subject_connectivity_folder>"
if base_path.startswith("<"):
    raise ValueError("Please set base_path before running this script.")

# 获取所有被试文件夹路径
subject_dirs = [os.path.join(base_path, d) for d in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, d))]
def process_subject(subject_dir):
    try:
        print(f"Processing {subject_dir}...")
        # 查找 Excel 文件路径
        excel_file = None
        for file in os.listdir(subject_dir):
            if file.endswith('fiber_density.xlsx'):
                excel_file = os.path.join(subject_dir, file)
                break

        if excel_file is None:
            print(f"No Excel file found in {subject_dir}")
            return

        # 加载数据
        print(f"Loading data from {excel_file}...")
        df = pd.read_excel(excel_file)
        connectivity_matrix = df.to_numpy()

        # 矩阵重新排序
        left_indices = [i for i in range(0, 90, 2)]
        right_indices = [i for i in range(1, 90, 2)]
        ordered_indices = left_indices + right_indices
        ordered_matrix = connectivity_matrix[np.ix_(ordered_indices, ordered_indices)]

        # 创建有向图
        G = nx.from_numpy_array(ordered_matrix, create_using=nx.DiGraph)
        num_nodes = ordered_matrix.shape[0]

        # 定义状态更新函数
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

        # 初始化存储阈值和传播时间的字典
        threshold_matrices = {}
        adoption_time_matrices = {}

        # 逐个脑区寻找触发全局级联的最小阈值
        for seed in range(num_nodes):
            threshold = 0.5
            while threshold > 0:
                states = np.zeros(num_nodes)
                states[seed] = 1
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states(G, states, threshold)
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
                    threshold_matrices[seed] = thresholds
                    for i, th in enumerate(thresholds):
                        states = np.full(num_nodes, 0)
                        states[seed] = 1
                        adoption_times = np.full(num_nodes, -1)
                        adoption_times[seed] = 0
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
                        adoption_time_matrices[(seed, i)] = adoption_times.copy()
                    break
                threshold -= 0.0001

        # 保存当前被试的阈值和传播时间矩阵
        subject_name = os.path.basename(subject_dir)
        print(f"Saving results for {subject_name}...")
        np.save(os.path.join(subject_dir, f'{subject_name}_threshold_matrices.npy'), threshold_matrices)
        np.save(os.path.join(subject_dir, f'{subject_name}_adoption_time_matrices.npy'), adoption_time_matrices)

        print(f"Saved threshold and adoption time matrices for {subject_name}")

    except Exception as e:
        print(f"Error processing {subject_dir}: {e}")
if __name__ == '__main__':
    # 使用 multiprocessing.Pool 进行并行处理
    num_workers = 12  # 根据你的系统调整进程数量
    with multiprocessing.Pool(processes=num_workers) as pool:
        pool.map(process_subject, subject_dirs)

    print("Batch processing and saving completed.")
