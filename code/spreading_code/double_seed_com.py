import os
import numpy as np
import networkx as nx
import pandas as pd
import statsmodels.api as sm
from statsmodels.formula.api import ols
from sklearn.preprocessing import PolynomialFeatures
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from joblib import Parallel, delayed
import multiprocessing

# Set this to the folder containing one subfolder per subject.
# Each subject subfolder should contain a *_fiber_density.xlsx connectivity matrix.
base_folder = r"<path_to_subject_connectivity_folder>"
if base_folder.startswith("<"):
    raise ValueError("Please set base_folder before running this script.")

# 获取所有被试文件夹的列表
subject_folders = [os.path.join(base_folder, folder) for folder in os.listdir(base_folder) if
                   os.path.isdir(os.path.join(base_folder, folder))]


# 并行处理单个被试的数据
def process_subject(subject_folder):
    try:
        file_path = os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_fiber_density.xlsx")
        df = pd.read_excel(file_path)
        num_nodes = 90
        # 将 DataFrame 转换为 NumPy 数组
        connectivity_matrix = df.to_numpy()

        G = nx.from_numpy_array(connectivity_matrix , create_using=nx.DiGraph)
        num_nodes = connectivity_matrix .shape[0]

        def update_states_competition(G, states, thresholds):
            new_states = states.copy()
            for node in G.nodes:
                if states[node] == 0:
                    neighbors = list(G.predecessors(node))
                    active_neighbors_weight_red = sum(
                        connectivity_matrix[neighbor, node] * (states[neighbor] == 1) for neighbor in neighbors)
                    active_neighbors_weight_blue = sum(
                        connectivity_matrix[neighbor, node] * (states[neighbor] == 2) for neighbor in neighbors)
                    total_input_weight = sum(connectivity_matrix[neighbor, node] for neighbor in neighbors)

                    if total_input_weight > 0:
                        red_ratio = active_neighbors_weight_red / total_input_weight
                        blue_ratio = active_neighbors_weight_blue / total_input_weight

                        if red_ratio >= thresholds['red'] and red_ratio > blue_ratio:
                            new_states[node] = 1
                        elif blue_ratio >= thresholds['blue'] and blue_ratio > red_ratio:
                            new_states[node] = 2
            return new_states

        # 初始化存储阈值和传播时间的字典
        adoption_time_matrices_red = np.zeros((num_nodes, num_nodes))
        adoption_time_matrices_blue = np.zeros((num_nodes, num_nodes))
        diversity_matrix = np.zeros(num_nodes)
        conformity_scores = np.zeros(num_nodes)
        competitiveness_scores = np.zeros(num_nodes)

        # 逐个脑区组合寻找双点触发的传播情况
        for seed1 in range(num_nodes):
            seed1_coverage = []
            diversity_sum = 0
            conformity_sum = 0
            count = 0
            for seed2 in range(num_nodes):
                if seed1 == seed2:
                    continue
                thresholds = {'red': 0.0015, 'blue': 0.0015}
                states = np.full(num_nodes, 0)
                states[seed1] = 1  # 红色扰动
                states[seed2] = 2  # 蓝色扰动
                adoption_times = np.full(num_nodes, -1)
                adoption_times[seed1] = 0
                adoption_times[seed2] = 0
                time_step = 0
                active = True

                while active:
                    new_states = update_states_competition(G, states, thresholds)
                    if np.array_equal(new_states, states):
                        active = False
                    else:
                        time_step += 1
                        states = new_states
                        for node, state in enumerate(states):
                            if state != 0 and adoption_times[node] == -1:
                                adoption_times[node] = time_step

                # 记录传播时间矩阵
                for node in range(num_nodes):
                    if states[node] == 1:
                        adoption_time_matrices_red[seed1, node] = adoption_times[node]
                    elif states[node] == 2:
                        adoption_time_matrices_blue[seed2, node] = adoption_times[node]

                # 计算多样性（邻域中不同状态的比例）
                for node in G.nodes:
                    neighbors = list(G.predecessors(node))
                    red_count = sum(states[neighbor] == 1 for neighbor in neighbors)
                    blue_count = sum(states[neighbor] == 2 for neighbor in neighbors)
                    total_count = len(neighbors)
                    if total_count > 0:
                        p_red = red_count / total_count
                        p_blue = blue_count / total_count
                        if p_red > 0 and p_blue > 0:
                            diversity_sum += - (p_red * np.log2(p_red) + p_blue * np.log2(p_blue))
                            count += 1

                # 计算一致性（与邻居状态一致的程度）
                conformity_score = 0
                for node in G.nodes:
                    neighbors = list(G.predecessors(node))
                    if len(neighbors) > 0:
                        neighbor_states = states[neighbors]
                        node_state = states[node]
                        conformity_score += np.mean(neighbor_states == node_state)
                conformity_sum += conformity_score / num_nodes

                # 计算竞争力（从节点发起的传播覆盖的节点数占总节点数的比例）
                coverage_ratio = (states == 1).sum() / num_nodes
                seed1_coverage.append(coverage_ratio)

            # 对所有组合的覆盖比例取平均，得到竞争力
            competitiveness_scores[seed1] = np.mean(seed1_coverage)

            # 计算平均多样性和一致性
            if count > 0:
                diversity_matrix[seed1] = diversity_sum / count
            conformity_scores[seed1] = conformity_sum / (num_nodes - 1)

        # 保存结果为CSV文件（原始数据）
        df_adoption_time_red = pd.DataFrame(adoption_time_matrices_red)
        df_adoption_time_blue = pd.DataFrame(adoption_time_matrices_blue)
        df_diversity = pd.DataFrame({'Diversity': diversity_matrix})
        df_conformity = pd.DataFrame({'Conformity': conformity_scores})
        df_competitiveness = pd.DataFrame({'Competitiveness': competitiveness_scores})

        df_adoption_time_red.to_csv(
            os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_adoption_time_seed1.csv"),
            index=True)
        df_adoption_time_blue.to_csv(
            os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_adoption_time_seed2.csv"),
            index=True)
        df_diversity.to_csv(
            os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_diversity.csv"), index=True)
        df_conformity.to_csv(
            os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_conformity.csv"), index=True)
        df_competitiveness.to_csv(
            os.path.join(subject_folder, f"{os.path.basename(subject_folder)}_double_seed_competitiveness.csv"),
            index=True)

        print(f"{os.path.basename(subject_folder)} files have been saved successfully.")

    except Exception as e:
        print(f"Error processing {subject_folder}: {e}")


# 使用 joblib 并行处理所有被试
num_cores = min(11, len(subject_folders))  # 并行处理11个被试
Parallel(n_jobs=num_cores)(delayed(process_subject)(subject_folder) for subject_folder in subject_folders)
