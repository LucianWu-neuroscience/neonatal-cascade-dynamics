import os
import numpy as np
import networkx as nx
import pandas as pd


# Set this to the folder containing one subfolder per subject.
# Each subject subfolder should contain a *_fiber_density_normalize.xlsx connectivity matrix.
base_folder = r"<path_to_subject_connectivity_folder>"
if base_folder.startswith("<"):
    raise ValueError("Please set base_folder before running this script.")

# 获取所有被试文件夹的列表
subject_folders = [os.path.join(base_folder, folder) for folder in os.listdir(base_folder) if
                   os.path.isdir(os.path.join(base_folder, folder))]

# 批处理所有被试
for subject_folder in subject_folders:
    try:
        file_path = os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_fiber_density_normalize.xlsx")
        df = pd.read_excel(file_path)
        num_nodes = 90
        # 将 DataFrame 转换为 NumPy 数组
        connectivity_matrix = df.to_numpy()
        left_indices = [i for i in range(0, 90, 2)]
        right_indices = [i for i in range(1, 90, 2)]
        ordered_indices = left_indices + right_indices
        ordered_matrix = connectivity_matrix[np.ix_(ordered_indices, ordered_indices)]
        G = nx.from_numpy_array(ordered_matrix, create_using=nx.DiGraph)
        num_nodes = ordered_matrix.shape[0]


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
        adoption_time_matrices = np.zeros((num_nodes, num_nodes))

        # 逐个脑区寻找触发全局级联的最小阈值
        for seed in range(num_nodes):
            th = 0.0015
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
            adoption_time_matrices[seed] = adoption_times.copy()
            df_adjusted_adoption_time_matrice = pd.DataFrame(adoption_time_matrices)
            df_adjusted_adoption_time_matrice.to_csv(os.path.join(subject_folder,
                                                                  f"{os.path.basename(subject_folder)}_single_adjust_adoption_time_matrices_0.0015_normalize.csv"),
                                                     index=True)

        print(f"{os.path.basename(subject_folder)} files have been saved successfully.")

    except Exception as e:
        print(f"Error processing {subject_folder}: {e}")

