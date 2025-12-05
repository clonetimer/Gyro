"""
优化器模块
========

实现多种优化算法：
- 遗传算法
- 粒子群优化
- 梯度优化
- 多目标优化
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
import warnings
from dataclasses import dataclass, field
from enum import Enum
import random
import math
from scipy.optimize import minimize, differential_evolution

class OptimizationType(Enum):
    """优化类型"""
    SINGLE_OBJECTIVE = "single_objective"
    MULTI_OBJECTIVE = "multi_objective"
    CONSTRAINED = "constrained"

class OptimizationMethod(Enum):
    """优化方法"""
    GENETIC_ALGORITHM = "genetic_algorithm"
    PARTICLE_SWARM = "particle_swarm"
    GRADIENT_DESCENT = "gradient_descent"
    DIFFERENTIAL_EVOLUTION = "differential_evolution"
    BAYESIAN_OPTIMIZATION = "bayesian_optimization"

@dataclass
class ParameterBounds:
    """参数边界定义"""
    name: str
    lower: float
    upper: float
    integer: bool = False
    
    def __post_init__(self):
        if self.lower >= self.upper:
            raise ValueError(f"参数 {self.name} 的下界必须小于上界")

@dataclass
class Objective:
    """目标函数定义"""
    name: str
    minimize: bool = True
    weight: float = 1.0
    
    def evaluate(self, value: float) -> float:
        """评估目标值"""
        return value if self.minimize else -value

@dataclass  
class Constraint:
    """约束定义"""
    name: str
    type: str  # 'inequality', 'equality'
    expression: Callable[[Dict[str, float]], float]
    bound: float
    tolerance: float = 1e-6

class Optimizer:
    """优化器基类"""
    
    def __init__(self, 
                 parameter_bounds: List[ParameterBounds],
                 objectives: List[Objective],
                 constraints: Optional[List[Constraint]] = None):
        self.parameter_bounds = parameter_bounds
        self.param_names = [pb.name for pb in parameter_bounds]
        self.n_params = len(parameter_bounds)
        self.objectives = objectives
        self.constraints = constraints or []
        self.history = []
        self.best_solution = None
        
    def objective_function(self, params_dict: Dict[str, float]) -> float:
        """目标函数（单目标优化）"""
        raise NotImplementedError("子类必须实现此方法")
        
    def optimize(self, 
                 max_iterations: int = 100,
                 population_size: int = 50,
                 verbose: bool = True) -> Dict:
        """执行优化"""
        raise NotImplementedError("子类必须实现此方法")
        
    def _dict_to_array(self, params_dict: Dict[str, float]) -> np.ndarray:
        """将参数字典转换为数组"""
        return np.array([params_dict[name] for name in self.param_names])
        
    def _array_to_dict(self, params_array: np.ndarray) -> Dict[str, float]:
        """将数组转换为参数字典"""
        return {name: params_array[i] for i, name in enumerate(self.param_names)}
        
    def _check_constraints(self, params_dict: Dict[str, float]) -> Tuple[bool, float]:
        """检查约束"""
        total_violation = 0.0
        feasible = True
        
        for constraint in self.constraints:
            value = constraint.expression(params_dict)
            
            if constraint.type == 'inequality':
                violation = max(0, value - constraint.bound)
            elif constraint.type == 'equality':
                violation = abs(value - constraint.bound)
            else:
                raise ValueError(f"未知约束类型: {constraint.type}")
                
            if violation > constraint.tolerance:
                feasible = False
                total_violation += violation
                
        return feasible, total_violation
        
    def add_to_history(self, 
                      iteration: int,
                      params: Dict[str, float],
                      objective_value: float,
                      feasible: bool = True):
        """添加到历史记录"""
        self.history.append({
            'iteration': iteration,
            'params': params.copy(),
            'objective_value': objective_value,
            'feasible': feasible,
            'timestamp': np.datetime64('now')
        })
        
    def get_best_solution(self) -> Dict:
        """获取最佳解"""
        if not self.history:
            return None
            
        # 只考虑可行解
        feasible_solutions = [s for s in self.history if s['feasible']]
        
        if not feasible_solutions:
            return None
            
        # 找到目标值最小的解
        best = min(feasible_solutions, key=lambda x: x['objective_value'])
        return best
        
    def plot_convergence(self):
        """绘制收敛曲线"""
        import matplotlib.pyplot as plt
        
        if not self.history:
            print("未找到优化历史")
            return
            
        iterations = [h['iteration'] for h in self.history]
        objective_values = [h['objective_value'] for h in self.history]
        feasible = [h['feasible'] for h in self.history]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # 区分可行解和不可行解
        feasible_x = []
        feasible_y = []
        infeasible_x = []
        infeasible_y = []
        
        for i, (x, y, f) in enumerate(zip(iterations, objective_values, feasible)):
            if f:
                feasible_x.append(x)
                feasible_y.append(y)
            else:
                infeasible_x.append(x)
                infeasible_y.append(y)
                
        # 绘制可行解
        if feasible_x:
            ax.scatter(feasible_x, feasible_y, c='green', alpha=0.6, 
                      label='可行解', s=20)
            
        # 绘制不可行解
        if infeasible_x:
            ax.scatter(infeasible_x, infeasible_y, c='red', alpha=0.3,
                      label='不可行解', s=10)
            
        # 绘制最佳值收敛线
        if feasible_x:
            # 计算到当前迭代的最佳值
            best_so_far = []
            min_value = float('inf')
            
            for y in feasible_y:
                if y < min_value:
                    min_value = y
                best_so_far.append(min_value)
                
            ax.plot(feasible_x, best_so_far, 'b-', linewidth=2, 
                   label='最佳值', alpha=0.8)
            
        ax.set_xlabel('迭代次数')
        ax.set_ylabel('目标函数值')
        ax.set_title('优化收敛曲线')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        plt.show()
        return fig, ax

class GeneticAlgorithm(Optimizer):
    """遗传算法优化器"""
    
    def __init__(self, 
                 parameter_bounds: List[ParameterBounds],
                 objectives: List[Objective],
                 constraints: Optional[List[Constraint]] = None):
        super().__init__(parameter_bounds, objectives, constraints)
        
        if len(objectives) > 1:
            warnings.warn("遗传算法当前只支持单目标优化，使用第一个目标")
            
        self.primary_objective = objectives[0]
        
    def objective_function(self, params_dict: Dict[str, float]) -> float:
        """目标函数"""
        # 检查约束
        feasible, violation = self._check_constraints(params_dict)
        
        if not feasible:
            # 惩罚不可行解
            penalty = 1e6 * (1 + violation)
            return penalty
            
        # 这里应该调用实际的目标函数
        # 简化处理：返回一个虚拟值
        return self._dummy_objective(params_dict)
        
    def _dummy_objective(self, params_dict: Dict[str, float]) -> float:
        """虚拟目标函数（应被实际函数替代）"""
        # 计算参数的平均偏差（作为示例）
        avg_value = np.mean(list(params_dict.values()))
        target = 0.5  # 目标值
        
        return abs(avg_value - target)
        
    def optimize(self, 
                 max_iterations: int = 100,
                 population_size: int = 50,
                 crossover_rate: float = 0.8,
                 mutation_rate: float = 0.1,
                 elite_size: int = 2,
                 verbose: bool = True) -> Dict:
        """
        执行遗传算法优化
        
        Args:
            max_iterations: 最大迭代次数
            population_size: 种群大小
            crossover_rate: 交叉概率
            mutation_rate: 变异概率
            elite_size: 精英保留数量
            verbose: 是否显示进度
            
        Returns:
            优化结果
        """
        print("开始遗传算法优化...")
        
        # 初始化种群
        population = self._initialize_population(population_size)
        
        # 主循环
        for iteration in range(max_iterations):
            # 评估适应度
            fitness_scores = self._evaluate_population(population)
            
            # 选择
            selected = self._selection(population, fitness_scores, 
                                      population_size - elite_size)
            
            # 交叉
            offspring = self._crossover(selected, crossover_rate)
            
            # 变异
            offspring = self._mutation(offspring, mutation_rate)
            
            # 精英保留
            elites = self._select_elites(population, fitness_scores, elite_size)
            
            # 新一代种群
            population = elites + offspring
            
            # 记录最佳解
            best_idx = np.argmin(fitness_scores)
            best_params = population[best_idx]
            best_fitness = fitness_scores[best_idx]
            
            self.add_to_history(iteration, best_params, best_fitness)
            
            if verbose and iteration % 10 == 0:
                print(f"迭代 {iteration}: 最佳适应度 = {best_fitness:.6f}")
                
        # 获取最终结果
        self.best_solution = self.get_best_solution()
        
        print("遗传算法优化完成")
        return {
            'method': 'genetic_algorithm',
            'best_solution': self.best_solution,
            'history': self.history,
            'parameters': self.param_names,
            'iterations': max_iterations,
            'population_size': population_size
        }
        
    def _initialize_population(self, size: int) -> List[Dict[str, float]]:
        """初始化种群"""
        population = []
        
        for _ in range(size):
            individual = {}
            for pb in self.parameter_bounds:
                if pb.integer:
                    value = np.random.randint(pb.lower, pb.upper + 1)
                else:
                    value = np.random.uniform(pb.lower, pb.upper)
                individual[pb.name] = value
                
            population.append(individual)
            
        return population
        
    def _evaluate_population(self, population: List[Dict[str, float]]) -> np.ndarray:
        """评估种群适应度"""
        fitness = np.zeros(len(population))
        
        for i, individual in enumerate(population):
            fitness[i] = self.objective_function(individual)
            
        return fitness
        
    def _selection(self, 
                  population: List[Dict[str, float]],
                  fitness: np.ndarray,
                  n_selected: int) -> List[Dict[str, float]]:
        """选择操作（锦标赛选择）"""
        selected = []
        tournament_size = 3
        
        for _ in range(n_selected):
            # 随机选择参赛者
            contenders = np.random.choice(len(population), tournament_size, replace=False)
            
            # 找到最佳适应度
            best_idx = contenders[np.argmin(fitness[contenders])]
            selected.append(population[best_idx].copy())
            
        return selected
        
    def _crossover(self, 
                  parents: List[Dict[str, float]],
                  rate: float) -> List[Dict[str, float]]:
        """交叉操作（模拟二进制交叉）"""
        offspring = []
        
        for i in range(0, len(parents) - 1, 2):
            parent1 = parents[i]
            parent2 = parents[i + 1]
            
            if np.random.rand() < rate:
                # 执行交叉
                child1 = {}
                child2 = {}
                
                for name in self.param_names:
                    x1 = parent1[name]
                    x2 = parent2[name]
                    
                    # 模拟二进制交叉
                    u = np.random.rand()
                    
                    if u <= 0.5:
                        beta = (2 * u) ** (1 / (1 + 1))  # 分布指数=1
                    else:
                        beta = (1 / (2 * (1 - u))) ** (1 / (1 + 1))
                        
                    child1[name] = 0.5 * ((1 + beta) * x1 + (1 - beta) * x2)
                    child2[name] = 0.5 * ((1 - beta) * x1 + (1 + beta) * x2)
                    
                    # 确保在边界内
                    pb = self.parameter_bounds[self.param_names.index(name)]
                    child1[name] = np.clip(child1[name], pb.lower, pb.upper)
                    child2[name] = np.clip(child2[name], pb.lower, pb.upper)
                    
                offspring.append(child1)
                offspring.append(child2)
            else:
                # 不交叉，直接复制
                offspring.append(parent1.copy())
                offspring.append(parent2.copy())
                
        return offspring
        
    def _mutation(self, 
                 population: List[Dict[str, float]],
                 rate: float) -> List[Dict[str, float]]:
        """变异操作（多项式变异）"""
        mutated = []
        
        for individual in population:
            mutant = individual.copy()
            
            for name in self.param_names:
                if np.random.rand() < rate:
                    x = mutant[name]
                    pb = self.parameter_bounds[self.param_names.index(name)]
                    
                    # 多项式变异
                    u = np.random.rand()
                    
                    if u < 0.5:
                        delta = (2 * u) ** (1 / (1 + 20)) - 1  # 分布指数=20
                    else:
                        delta = 1 - (2 * (1 - u)) ** (1 / (1 + 20))
                        
                    x_mutated = x + delta * (pb.upper - pb.lower)
                    x_mutated = np.clip(x_mutated, pb.lower, pb.upper)
                    
                    mutant[name] = x_mutated
                    
            mutated.append(mutant)
            
        return mutated
        
    def _select_elites(self, 
                      population: List[Dict[str, float]],
                      fitness: np.ndarray,
                      n_elites: int) -> List[Dict[str, float]]:
        """选择精英"""
        elite_indices = np.argsort(fitness)[:n_elites]
        elites = [population[i].copy() for i in elite_indices]
        return elites

class ParticleSwarmOptimizer(Optimizer):
    """粒子群优化器"""
    
    def __init__(self, 
                 parameter_bounds: List[ParameterBounds],
                 objectives: List[Objective],
                 constraints: Optional[List[Constraint]] = None):
        super().__init__(parameter_bounds, objectives, constraints)
        
        if len(objectives) > 1:
            warnings.warn("粒子群优化当前只支持单目标优化，使用第一个目标")
            
        self.primary_objective = objectives[0]
        self.particles = []
        self.velocities = []
        self.personal_best = []
        self.personal_best_fitness = []
        self.global_best = None
        self.global_best_fitness = float('inf')
        
    def objective_function(self, params_dict: Dict[str, float]) -> float:
        """目标函数"""
        feasible, violation = self._check_constraints(params_dict)
        
        if not feasible:
            penalty = 1e6 * (1 + violation)
            return penalty
            
        return self._dummy_objective(params_dict)
        
    def _dummy_objective(self, params_dict: Dict[str, float]) -> float:
        """虚拟目标函数"""
        avg_value = np.mean(list(params_dict.values()))
        target = 0.5
        return abs(avg_value - target)
        
    def optimize(self, 
                 max_iterations: int = 100,
                 n_particles: int = 30,
                 w: float = 0.729,  # 惯性权重
                 c1: float = 1.494,  # 个体学习因子
                 c2: float = 1.494,  # 社会学习因子
                 v_max_ratio: float = 0.2,
                 verbose: bool = True) -> Dict:
        """
        执行粒子群优化
        
        Args:
            max_iterations: 最大迭代次数
            n_particles: 粒子数量
            w: 惯性权重
            c1: 个体学习因子
            c2: 社会学习因子
            v_max_ratio: 最大速度与搜索空间的比例
            verbose: 是否显示进度
            
        Returns:
            优化结果
        """
        print("开始粒子群优化...")
        
        # 初始化粒子群
        self._initialize_particles(n_particles, v_max_ratio)
        
        # 主循环
        for iteration in range(max_iterations):
            # 更新每个粒子
            for i in range(n_particles):
                # 更新速度
                self._update_velocity(i, w, c1, c2)
                
                # 更新位置
                self._update_position(i)
                
                # 评估适应度
                fitness = self.objective_function(self.particles[i])
                
                # 更新个体最佳
                if fitness < self.personal_best_fitness[i]:
                    self.personal_best[i] = self.particles[i].copy()
                    self.personal_best_fitness[i] = fitness
                    
                # 更新全局最佳
                if fitness < self.global_best_fitness:
                    self.global_best = self.particles[i].copy()
                    self.global_best_fitness = fitness
                    
            # 记录历史
            self.add_to_history(iteration, self.global_best, self.global_best_fitness)
            
            if verbose and iteration % 10 == 0:
                print(f"迭代 {iteration}: 全局最佳适应度 = {self.global_best_fitness:.6f}")
                
        self.best_solution = self.get_best_solution()
        
        print("粒子群优化完成")
        return {
            'method': 'particle_swarm',
            'best_solution': self.best_solution,
            'history': self.history,
            'global_best': self.global_best,
            'global_best_fitness': self.global_best_fitness,
            'iterations': max_iterations,
            'n_particles': n_particles
        }
        
    def _initialize_particles(self, n_particles: int, v_max_ratio: float):
        """初始化粒子群"""
        self.particles = []
        self.velocities = []
        self.personal_best = []
        self.personal_best_fitness = []
        
        # 计算搜索空间大小和最大速度
        search_ranges = [(pb.upper - pb.lower) for pb in self.parameter_bounds]
        v_max = [r * v_max_ratio for r in search_ranges]
        
        for _ in range(n_particles):
            # 初始化粒子位置
            particle = {}
            velocity = {}
            
            for j, pb in enumerate(self.parameter_bounds):
                if pb.integer:
                    particle[pb.name] = np.random.randint(pb.lower, pb.upper + 1)
                else:
                    particle[pb.name] = np.random.uniform(pb.lower, pb.upper)
                    
                # 初始化速度（在-v_max到v_max之间）
                velocity[pb.name] = np.random.uniform(-v_max[j], v_max[j])
                
            self.particles.append(particle)
            self.velocities.append(velocity)
            
            # 初始化个体最佳
            self.personal_best.append(particle.copy())
            fitness = self.objective_function(particle)
            self.personal_best_fitness.append(fitness)
            
        # 初始化全局最佳
        best_idx = np.argmin(self.personal_best_fitness)
        self.global_best = self.personal_best[best_idx].copy()
        self.global_best_fitness = self.personal_best_fitness[best_idx]
        
    def _update_velocity(self, particle_idx: int, w: float, c1: float, c2: float):
        """更新粒子速度"""
        particle = self.particles[particle_idx]
        velocity = self.velocities[particle_idx]
        personal_best = self.personal_best[particle_idx]
        
        for name in self.param_names:
            r1 = np.random.rand()
            r2 = np.random.rand()
            
            # PSO速度更新公式
            cognitive = c1 * r1 * (personal_best[name] - particle[name])
            social = c2 * r2 * (self.global_best[name] - particle[name])
            
            velocity[name] = w * velocity[name] + cognitive + social
            
    def _update_position(self, particle_idx: int):
        """更新粒子位置"""
        particle = self.particles[particle_idx]
        velocity = self.velocities[particle_idx]
        
        for j, name in enumerate(self.param_names):
            pb = self.parameter_bounds[j]
            
            # 更新位置
            new_position = particle[name] + velocity[name]
            
            # 边界处理
            if new_position < pb.lower:
                new_position = pb.lower
                velocity[name] *= -0.5  # 反弹
            elif new_position > pb.upper:
                new_position = pb.upper
                velocity[name] *= -0.5  # 反弹
                
            particle[name] = new_position
            
            # 整数参数处理
            if pb.integer:
                particle[name] = int(round(particle[name]))

class GradientBasedOptimizer(Optimizer):
    """基于梯度的优化器"""
    
    def __init__(self, 
                 parameter_bounds: List[ParameterBounds],
                 objectives: List[Objective],
                 constraints: Optional[List[Constraint]] = None):
        super().__init__(parameter_bounds, objectives, constraints)
        
        if len(objectives) > 1:
            warnings.warn("梯度优化当前只支持单目标优化，使用第一个目标")
            
        self.primary_objective = objectives[0]
        
    def objective_function(self, params_dict: Dict[str, float]) -> float:
        """目标函数"""
        feasible, violation = self._check_constraints(params_dict)
        
        if not feasible:
            penalty = 1e6 * (1 + violation)
            return penalty
            
        return self._dummy_objective(params_dict)
        
    def _dummy_objective(self, params_dict: Dict[str, float]) -> float:
        """虚拟目标函数"""
        avg_value = np.mean(list(params_dict.values()))
        target = 0.5
        return abs(avg_value - target)
        
    def optimize(self, 
                 max_iterations: int = 100,
                 initial_guess: Optional[Dict[str, float]] = None,
                 learning_rate: float = 0.01,
                 method: str = 'bfgs',
                 verbose: bool = True) -> Dict:
        """
        执行梯度优化
        
        Args:
            max_iterations: 最大迭代次数
            initial_guess: 初始猜测
            learning_rate: 学习率（用于梯度下降）
            method: 优化方法 ('bfgs', 'nelder-mead', 'powell', 'cg', 'l-bfgs-b')
            verbose: 是否显示进度
            
        Returns:
            优化结果
        """
        print("开始梯度优化...")
        
        # 设置初始猜测
        if initial_guess is None:
            # 使用参数范围的中间值
            initial_guess = {}
            for pb in self.parameter_bounds:
                initial_guess[pb.name] = (pb.lower + pb.upper) / 2
                
        x0 = self._dict_to_array(initial_guess)
        
        # 定义边界
        bounds = [(pb.lower, pb.upper) for pb in self.parameter_bounds]
        
        # 定义scipy优化的目标函数
        def scipy_objective(x):
            params_dict = self._array_to_dict(x)
            return self.objective_function(params_dict)
            
        # 执行优化
        options = {
            'maxiter': max_iterations,
            'disp': verbose
        }
        
        try:
            result = minimize(scipy_objective, x0, method=method,
                            bounds=bounds, options=options)
            
            # 提取结果
            best_params = self._array_to_dict(result.x)
            best_value = result.fun
            
            # 记录历史（简化处理）
            for i in range(min(max_iterations, len(result.allvecs) if hasattr(result, 'allvecs') else 10)):
                if hasattr(result, 'allvecs') and i < len(result.allvecs):
                    params = self._array_to_dict(result.allvecs[i])
                    value = scipy_objective(result.allvecs[i])
                else:
                    # 线性插值
                    alpha = i / max_iterations
                    x = x0 + alpha * (result.x - x0)
                    params = self._array_to_dict(x)
                    value = scipy_objective(x)
                    
                self.add_to_history(i, params, value)
                
            self.best_solution = {
                'iteration': max_iterations,
                'params': best_params,
                'objective_value': best_value,
                'feasible': True
            }
            
            print(f"梯度优化完成，状态: {result.message}")
            
        except Exception as e:
            print(f"梯度优化失败: {e}")
            self.best_solution = None
            
        return {
            'method': f'gradient_{method}',
            'best_solution': self.best_solution,
            'history': self.history,
            'iterations': max_iterations,
            'method_used': method
        }

class MultiObjectiveOptimizer(Optimizer):
    """多目标优化器（基于NSGA-II）"""
    
    def __init__(self, 
                 parameter_bounds: List[ParameterBounds],
                 objectives: List[Objective],
                 constraints: Optional[List[Constraint]] = None):
        super().__init__(parameter_bounds, objectives, constraints)
        
        if len(objectives) < 2:
            warnings.warn("多目标优化器需要至少两个目标函数")
            
        self.pareto_front = []
        
    def objective_function(self, params_dict: Dict[str, float]) -> List[float]:
        """多目标函数，返回多个目标值"""
        feasible, violation = self._check_constraints(params_dict)
        
        if not feasible:
            # 对不可行解返回大惩罚值
            return [1e6 * (1 + violation)] * len(self.objectives)
            
        return self._dummy_multi_objective(params_dict)
        
    def _dummy_multi_objective(self, params_dict: Dict[str, float]) -> List[float]:
        """虚拟多目标函数"""
        values = list(params_dict.values())
        
        # 两个示例目标：最小化平均值和方差
        obj1 = np.mean(values)  # 最小化平均值
        obj2 = np.var(values)   # 最小化方差
        
        return [obj1, obj2]
        
    def optimize(self, 
                 max_generations: int = 100,
                 population_size: int = 100,
                 crossover_rate: float = 0.9,
                 mutation_rate: float = 0.1,
                 verbose: bool = True) -> Dict:
        """
        执行多目标优化（简化版NSGA-II）
        
        Args:
            max_generations: 最大代数
            population_size: 种群大小
            crossover_rate: 交叉概率
            mutation_rate: 变异概率
            verbose: 是否显示进度
            
        Returns:
            优化结果
        """
        print("开始多目标优化...")
        
        # 简化实现，使用权重和方法将多目标转换为单目标
        # 在实际应用中，应实现完整的NSGA-II算法
        
        warnings.warn("这是多目标优化的简化实现，建议使用完整的NSGA-II库")
        
        # 使用加权和方法
        def weighted_sum(params_dict):
            objectives = self.objective_function(params_dict)
            weighted_sum = 0
            for i, obj in enumerate(objectives):
                weight = self.objectives[i].weight
                weighted_sum += weight * self.objectives[i].evaluate(obj)
            return weighted_sum
            
        # 创建单目标优化器
        single_objective = Objective(name='weighted_sum', minimize=True)
        
        ga_optimizer = GeneticAlgorithm(self.parameter_bounds, [single_objective], 
                                       self.constraints)
        
        # 修改目标函数
        ga_optimizer.objective_function = weighted_sum
        
        # 运行优化
        result = ga_optimizer.optimize(
            max_iterations=max_generations,
            population_size=population_size,
            crossover_rate=crossover_rate,
            mutation_rate=mutation_rate,
            verbose=verbose
        )
        
        # 从历史中提取Pareto前沿（简化）
        self._extract_pareto_front(ga_optimizer.history)
        
        print("多目标优化完成")
        return {
            'method': 'multi_objective_simplified',
            'best_solution': result['best_solution'],
            'history': result['history'],
            'pareto_front': self.pareto_front,
            'generations': max_generations,
            'population_size': population_size
        }
        
    def _extract_pareto_front(self, history: List[Dict]):
        """从历史中提取Pareto前沿（简化）"""
        # 收集所有解
        solutions = []
        
        for record in history:
            if record['feasible']:
                # 计算多目标值
                objectives = self.objective_function(record['params'])
                solutions.append({
                    'params': record['params'],
                    'objectives': objectives,
                    'fitness': record['objective_value']
                })
                
        if not solutions:
            return
            
        # 简单的Pareto前沿提取
        n_obj = len(self.objectives)
        pareto_front = []
        
        for i, sol_i in enumerate(solutions):
            dominated = False
            
            for j, sol_j in enumerate(solutions):
                if i != j:
                    # 检查sol_j是否支配sol_i
                    dominates = True
                    for k in range(n_obj):
                        if self.objectives[k].minimize:
                            if sol_j['objectives'][k] > sol_i['objectives'][k]:
                                dominates = False
                                break
                        else:
                            if sol_j['objectives'][k] < sol_i['objectives'][k]:
                                dominates = False
                                break
                                
                    if dominates:
                        dominated = True
                        break
                        
            if not dominated:
                pareto_front.append(sol_i)
                
        self.pareto_front = pareto_front
        
    def plot_pareto_front(self):
        """绘制Pareto前沿"""
        import matplotlib.pyplot as plt
        
        if not self.pareto_front or len(self.objectives) < 2:
            print("无法绘制Pareto前沿")
            return
            
        # 提取目标值
        obj1_values = [sol['objectives'][0] for sol in self.pareto_front]
        obj2_values = [sol['objectives'][1] for sol in self.pareto_front]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # 绘制Pareto点
        scatter = ax.scatter(obj1_values, obj2_values, c='blue', s=100, 
                           alpha=0.7, edgecolors='black')
        
        # 连接点（按第一个目标排序）
        sorted_indices = np.argsort(obj1_values)
        sorted_obj1 = np.array(obj1_values)[sorted_indices]
        sorted_obj2 = np.array(obj2_values)[sorted_indices]
        
        ax.plot(sorted_obj1, sorted_obj2, 'r--', alpha=0.5, linewidth=1)
        
        # 标记理想点
        if self.objectives[0].minimize:
            ideal_obj1 = min(obj1_values)
        else:
            ideal_obj1 = max(obj1_values)
            
        if self.objectives[1].minimize:
            ideal_obj2 = min(obj2_values)
        else:
            ideal_obj2 = max(obj2_values)
            
        ax.plot(ideal_obj1, ideal_obj2, 'g*', markersize=15, 
               label='理想点', markeredgecolor='black', markeredgewidth=1)
        
        ax.set_xlabel(self.objectives[0].name)
        ax.set_ylabel(self.objectives[1].name)
        ax.set_title('Pareto前沿')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        plt.show()
        return fig, ax