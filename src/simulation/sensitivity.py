"""
灵敏度分析
========

实现多种灵敏度分析方法：
- 局部灵敏度（梯度法）
- 全局灵敏度（Sobol、Morris方法）
- 基于方差的灵敏度分析
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
import warnings
from dataclasses import dataclass
from scipy import stats as sp_stats
from SALib.sample import saltelli, morris as morris_sample
from SALib.analyze import sobol, morris as morris_analyze
import pandas as pd

@dataclass
class ParameterRange:
    """参数范围定义"""
    name: str
    min: float
    max: float
    default: Optional[float] = None
    distribution: str = 'uniform'  # 'uniform', 'normal', 'loguniform'
    
    def __post_init__(self):
        if self.default is None:
            self.default = (self.min + self.max) / 2

class SensitivityAnalyzer:
    """灵敏度分析器基类"""
    
    def __init__(self, parameters: List[ParameterRange]):
        self.parameters = parameters
        self.param_names = [p.name for p in parameters]
        self.n_params = len(parameters)
        self.results = {}
        
    def analyze(self, 
                model_func: Callable[[Dict[str, float]], Dict[str, float]],
                output_names: List[str],
                n_samples: int = 1000) -> Dict:
        """
        执行灵敏度分析
        
        Args:
            model_func: 模型函数，接收参数字典，返回输出字典
            output_names: 输出名称列表
            n_samples: 样本数
            
        Returns:
            灵敏度分析结果
        """
        raise NotImplementedError("子类必须实现此方法")
        
    def create_problem_definition(self) -> Dict:
        """创建SALib问题定义"""
        problem = {
            'num_vars': self.n_params,
            'names': self.param_names,
            'bounds': [[p.min, p.max] for p in self.parameters]
        }
        
        # 添加分布信息
        distributions = []
        for p in self.parameters:
            if p.distribution == 'normal':
                # 对于正态分布，需要均值和标准差
                # 这里简化处理，使用min为均值，max为标准差
                distributions.append({
                    'type': 'norm',
                    'loc': p.min,
                    'scale': p.max
                })
            else:
                distributions.append({
                    'type': 'unif',
                    'lower': p.min,
                    'upper': p.max
                })
                
        problem['distributions'] = distributions
        return problem
        
    def _evaluate_model(self, 
                       model_func: Callable,
                       param_samples: List[Dict],
                       output_names: List[str],
                       parallel: bool = False) -> Dict[str, np.ndarray]:
        """评估模型"""
        n_samples = len(param_samples)
        outputs = {name: np.zeros(n_samples) for name in output_names}
        
        if parallel:
            from multiprocessing import Pool
            import os
            
            n_processes = min(os.cpu_count() or 1, 8)
            with Pool(processes=n_processes) as pool:
                results = pool.map(self._run_single_eval, 
                                  [(model_func, params, output_names) 
                                   for params in param_samples])
                
            for i, result in enumerate(results):
                for name, value in result.items():
                    outputs[name][i] = value
        else:
            for i, params in enumerate(param_samples):
                result = model_func(params)
                for name in output_names:
                    if name in result:
                        outputs[name][i] = result[name]
                    else:
                        outputs[name][i] = np.nan
                        
        return outputs
        
    @staticmethod
    def _run_single_eval(args):
        """运行单次评估（用于并行）"""
        model_func, params, output_names = args
        result = model_func(params)
        return {name: result.get(name, np.nan) for name in output_names}

class SobolAnalyzer(SensitivityAnalyzer):
    """Sobol全局灵敏度分析"""
    
    def __init__(self, parameters: List[ParameterRange], calc_second_order: bool = True):
        super().__init__(parameters)
        self.calc_second_order = calc_second_order
        
    def analyze(self, 
                model_func: Callable,
                output_names: List[str],
                n_samples: int = 1000) -> Dict:
        """
        执行Sobol灵敏度分析
        
        Args:
            model_func: 模型函数
            output_names: 输出名称
            n_samples: 基础样本数
            
        Returns:
            Sobol分析结果
        """
        print("开始Sobol全局灵敏度分析...")
        
        # 创建问题定义
        problem = self.create_problem_definition()
        
        # 生成Saltelli样本
        param_values = saltelli.sample(problem, n_samples, 
                                       calc_second_order=self.calc_second_order)
        
        # 转换为参数字典列表
        n_total_samples = len(param_values)
        param_samples = []
        
        for i in range(n_total_samples):
            params = {}
            for j, name in enumerate(self.param_names):
                params[name] = param_values[i, j]
            param_samples.append(params)
            
        # 评估模型
        outputs = self._evaluate_model(model_func, param_samples, output_names)
        
        # 分析结果
        sobol_results = {}
        
        for output_name, output_values in outputs.items():
            # 移除NaN
            valid_mask = ~np.isnan(output_values)
            if np.sum(valid_mask) < n_total_samples * 0.5:
                print(f"警告: 输出 {output_name} 有超过50%的NaN值")
                continue
                
            valid_values = output_values[valid_mask]
            valid_params = param_values[valid_mask]
            
            # Sobol分析
            try:
                result = sobol.analyze(problem, valid_values, 
                                       calc_second_order=self.calc_second_order)
                
                sobol_results[output_name] = {
                    'S1': dict(zip(self.param_names, result['S1'])),
                    'S1_conf': dict(zip(self.param_names, result['S1_conf'])),
                    'ST': dict(zip(self.param_names, result['ST'])),
                    'ST_conf': dict(zip(self.param_names, result['ST_conf'])),
                    'n_samples': n_total_samples,
                    'valid_samples': len(valid_values),
                    'success_rate': len(valid_values) / n_total_samples
                }
                
                if self.calc_second_order:
                    sobol_results[output_name]['S2'] = result.get('S2', {})
                    sobol_results[output_name]['S2_conf'] = result.get('S2_conf', {})
                    
            except Exception as e:
                print(f"Sobol分析失败 {output_name}: {e}")
                
        # 计算综合灵敏度
        self._compute_composite_sensitivity(sobol_results)
        
        self.results = {
            'method': 'sobol',
            'parameters': self.param_names,
            'n_samples': n_samples,
            'n_total_samples': n_total_samples,
            'outputs': sobol_results,
            'param_samples': param_samples,
            'output_values': outputs
        }
        
        print("Sobol灵敏度分析完成")
        return self.results
        
    def _compute_composite_sensitivity(self, results: Dict):
        """计算综合灵敏度"""
        for output_name, result in results.items():
            # 计算总效应指数的加权平均
            ST_values = list(result['ST'].values())
            if len(ST_values) > 0 and np.sum(ST_values) > 0:
                composite = np.sum(ST_values) / len(ST_values)
                results[output_name]['composite_sensitivity'] = composite
                
                # 计算每个参数的相对重要性
                total = np.sum(ST_values)
                relative_importance = {name: val/total 
                                      for name, val in result['ST'].items()}
                results[output_name]['relative_importance'] = relative_importance
                
    def plot_sensitivity(self, output_names: Optional[List[str]] = None):
        """绘制灵敏度结果"""
        import matplotlib.pyplot as plt
        
        if not self.results:
            print("未找到分析结果")
            return
            
        if output_names is None:
            output_names = list(self.results['outputs'].keys())
            
        n_outputs = len(output_names)
        fig, axes = plt.subplots(n_outputs, 2, figsize=(14, 4*n_outputs))
        
        if n_outputs == 1:
            axes = [axes]
            
        for i, output_name in enumerate(output_names):
            if output_name not in self.results['outputs']:
                continue
                
            result = self.results['outputs'][output_name]
            param_names = self.param_names
            
            # 第一阶灵敏度
            ax1 = axes[i][0]
            S1 = [result['S1'][name] for name in param_names]
            S1_conf = [result['S1_conf'][name] for name in param_names]
            
            y_pos = np.arange(len(param_names))
            ax1.barh(y_pos, S1, xerr=S1_conf, capsize=5, alpha=0.7)
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(param_names)
            ax1.set_xlabel('第一阶灵敏度指数')
            ax1.set_title(f'{output_name} - 第一阶灵敏度')
            ax1.grid(True, alpha=0.3)
            
            # 总效应灵敏度
            ax2 = axes[i][1]
            ST = [result['ST'][name] for name in param_names]
            ST_conf = [result['ST_conf'][name] for name in param_names]
            
            ax2.barh(y_pos, ST, xerr=ST_conf, capsize=5, alpha=0.7, color='orange')
            ax2.set_yticks(y_pos)
            ax2.set_yticklabels(param_names)
            ax2.set_xlabel('总效应灵敏度指数')
            ax2.set_title(f'{output_name} - 总效应灵敏度')
            ax2.grid(True, alpha=0.3)
            
            # 添加垂直参考线
            for ax in [ax1, ax2]:
                ax.axvline(x=0, color='black', linewidth=0.5)
                
        fig.tight_layout()
        plt.show()
        
        return fig, axes

class MorrisAnalyzer(SensitivityAnalyzer):
    """Morris全局灵敏度分析"""
    
    def __init__(self, parameters: List[ParameterRange], num_levels: int = 4):
        super().__init__(parameters)
        self.num_levels = num_levels
        
    def analyze(self, 
                model_func: Callable,
                output_names: List[str],
                n_trajectories: int = 10) -> Dict:
        """
        执行Morris灵敏度分析
        
        Args:
            model_func: 模型函数
            output_names: 输出名称
            n_trajectories: 轨迹数
            
        Returns:
            Morris分析结果
        """
        print("开始Morris全局灵敏度分析...")
        
        # 创建问题定义
        problem = self.create_problem_definition()
        
        # 生成Morris样本
        param_values = morris_sample.sample(problem, n_trajectories, 
                                           num_levels=self.num_levels)
        
        # 转换为参数字典列表
        n_total_samples = len(param_values)
        param_samples = []
        
        for i in range(n_total_samples):
            params = {}
            for j, name in enumerate(self.param_names):
                params[name] = param_values[i, j]
            param_samples.append(params)
            
        # 评估模型
        outputs = self._evaluate_model(model_func, param_samples, output_names)
        
        # 分析结果
        morris_results = {}
        
        for output_name, output_values in outputs.items():
            # 移除NaN
            valid_mask = ~np.isnan(output_values)
            if np.sum(valid_mask) < n_total_samples * 0.5:
                print(f"警告: 输出 {output_name} 有超过50%的NaN值")
                continue
                
            valid_values = output_values[valid_mask]
            valid_params = param_values[valid_mask]
            
            # Morris分析
            try:
                result = morris_analyze.analyze(problem, valid_params, valid_values,
                                               num_levels=self.num_levels)
                
                morris_results[output_name] = {
                    'mu': dict(zip(self.param_names, result['mu'])),
                    'mu_star': dict(zip(self.param_names, result['mu_star'])),
                    'sigma': dict(zip(self.param_names, result['sigma'])),
                    'mu_star_conf': dict(zip(self.param_names, result['mu_star_conf'])),
                    'n_trajectories': n_trajectories,
                    'valid_samples': len(valid_values),
                    'success_rate': len(valid_values) / n_total_samples
                }
                
            except Exception as e:
                print(f"Morris分析失败 {output_name}: {e}")
                
        # 计算综合灵敏度
        self._compute_composite_sensitivity(morris_results)
        
        self.results = {
            'method': 'morris',
            'parameters': self.param_names,
            'n_trajectories': n_trajectories,
            'n_total_samples': n_total_samples,
            'outputs': morris_results,
            'param_samples': param_samples,
            'output_values': outputs
        }
        
        print("Morris灵敏度分析完成")
        return self.results
        
    def _compute_composite_sensitivity(self, results: Dict):
        """计算综合灵敏度"""
        for output_name, result in results.items():
            # 计算mu_star的加权平均
            mu_star_values = list(result['mu_star'].values())
            if len(mu_star_values) > 0 and np.sum(mu_star_values) > 0:
                composite = np.sum(mu_star_values) / len(mu_star_values)
                results[output_name]['composite_sensitivity'] = composite
                
                # 计算每个参数的相对重要性
                total = np.sum(mu_star_values)
                relative_importance = {name: val/total 
                                      for name, val in result['mu_star'].items()}
                results[output_name]['relative_importance'] = relative_importance
                
    def plot_sensitivity(self, output_names: Optional[List[str]] = None):
        """绘制灵敏度结果"""
        import matplotlib.pyplot as plt
        
        if not self.results:
            print("未找到分析结果")
            return
            
        if output_names is None:
            output_names = list(self.results['outputs'].keys())
            
        n_outputs = len(output_names)
        fig, axes = plt.subplots(n_outputs, 2, figsize=(14, 4*n_outputs))
        
        if n_outputs == 1:
            axes = [axes]
            
        for i, output_name in enumerate(output_names):
            if output_name not in self.results['outputs']:
                continue
                
            result = self.results['outputs'][output_name]
            param_names = self.param_names
            
            # μ*图
            ax1 = axes[i][0]
            mu_star = [result['mu_star'][name] for name in param_names]
            mu_star_conf = [result['mu_star_conf'][name] for name in param_names]
            
            y_pos = np.arange(len(param_names))
            ax1.barh(y_pos, mu_star, xerr=mu_star_conf, capsize=5, alpha=0.7)
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(param_names)
            ax1.set_xlabel('μ* (绝对平均效应)')
            ax1.set_title(f'{output_name} - Morris μ*')
            ax1.grid(True, alpha=0.3)
            
            # μ vs σ图
            ax2 = axes[i][1]
            mu = [result['mu'][name] for name in param_names]
            sigma = [result['sigma'][name] for name in param_names]
            
            scatter = ax2.scatter(mu, sigma, s=100, alpha=0.7)
            ax2.set_xlabel('μ (平均效应)')
            ax2.set_ylabel('σ (标准差)')
            ax2.set_title(f'{output_name} - Morris μ vs σ')
            ax2.grid(True, alpha=0.3)
            
            # 添加参考线
            ax2.axvline(x=0, color='black', linewidth=0.5)
            ax2.axhline(y=0, color='black', linewidth=0.5)
            
            # 添加标签
            for j, name in enumerate(param_names):
                ax2.annotate(name, (mu[j], sigma[j]), xytext=(5, 5),
                           textcoords='offset points', fontsize=9)
                
        fig.tight_layout()
        plt.show()
        
        return fig, axes

class GradientSensitivityAnalyzer(SensitivityAnalyzer):
    """基于梯度的局部灵敏度分析"""
    
    def __init__(self, parameters: List[ParameterRange]):
        super().__init__(parameters)
        
    def analyze(self, 
                model_func: Callable,
                output_names: List[str],
                base_point: Optional[Dict[str, float]] = None,
                epsilon: float = 1e-6) -> Dict:
        """
        执行梯度灵敏度分析
        
        Args:
            model_func: 模型函数
            output_names: 输出名称
            base_point: 基准点，如果为None则使用默认值
            epsilon: 有限差分步长
            
        Returns:
            梯度灵敏度结果
        """
        print("开始梯度灵敏度分析...")
        
        # 设置基准点
        if base_point is None:
            base_point = {p.name: p.default for p in self.parameters}
            
        # 检查基准点
        for name in self.param_names:
            if name not in base_point:
                base_point[name] = self.parameters[self.param_names.index(name)].default
                
        # 计算基准输出
        base_output = model_func(base_point)
        
        # 初始化结果存储
        gradient_results = {}
        
        for output_name in output_names:
            if output_name not in base_output:
                continue
                
            base_value = base_output[output_name]
            gradients = {}
            normalized_gradients = {}
            elasticities = {}
            
            # 对每个参数计算梯度
            for param_name in self.param_names:
                # 前向差分
                params_plus = base_point.copy()
                params_plus[param_name] += epsilon
                
                # 后向差分（用于中心差分）
                params_minus = base_point.copy()
                params_minus[param_name] -= epsilon
                
                # 计算函数值
                try:
                    output_plus = model_func(params_plus)[output_name]
                    output_minus = model_func(params_minus)[output_name]
                    
                    # 中心差分
                    gradient = (output_plus - output_minus) / (2 * epsilon)
                    
                    # 归一化梯度
                    param_value = base_point[param_name]
                    if abs(param_value) > 1e-12:
                        normalized_gradient = gradient * param_value / base_value
                        elasticity = normalized_gradient  # 弹性 = (dy/y)/(dx/x)
                    else:
                        normalized_gradient = np.nan
                        elasticity = np.nan
                        
                except Exception as e:
                    print(f"梯度计算失败 {param_name} -> {output_name}: {e}")
                    gradient = np.nan
                    normalized_gradient = np.nan
                    elasticity = np.nan
                    
                gradients[param_name] = gradient
                normalized_gradients[param_name] = normalized_gradient
                elasticities[param_name] = elasticity
                
            gradient_results[output_name] = {
                'base_value': base_value,
                'gradients': gradients,
                'normalized_gradients': normalized_gradients,
                'elasticities': elasticities,
                'base_point': base_point
            }
            
        # 计算综合灵敏度
        self._compute_composite_sensitivity(gradient_results)
        
        self.results = {
            'method': 'gradient',
            'parameters': self.param_names,
            'base_point': base_point,
            'epsilon': epsilon,
            'outputs': gradient_results
        }
        
        print("梯度灵敏度分析完成")
        return self.results
        
    def _compute_composite_sensitivity(self, results: Dict):
        """计算综合灵敏度"""
        for output_name, result in results.items():
            # 使用弹性绝对值作为重要性度量
            elasticity_values = [abs(val) for val in result['elasticities'].values() 
                               if not np.isnan(val)]
            
            if len(elasticity_values) > 0 and np.sum(elasticity_values) > 0:
                composite = np.mean(elasticity_values)
                results[output_name]['composite_sensitivity'] = composite
                
                # 计算相对重要性
                total = np.sum(elasticity_values)
                relative_importance = {name: abs(result['elasticities'][name])/total 
                                      for name in self.param_names
                                      if not np.isnan(result['elasticities'][name])}
                results[output_name]['relative_importance'] = relative_importance
                
    def plot_sensitivity(self, output_names: Optional[List[str]] = None):
        """绘制灵敏度结果"""
        import matplotlib.pyplot as plt
        
        if not self.results:
            print("未找到分析结果")
            return
            
        if output_names is None:
            output_names = list(self.results['outputs'].keys())
            
        n_outputs = len(output_names)
        fig, axes = plt.subplots(n_outputs, 2, figsize=(14, 4*n_outputs))
        
        if n_outputs == 1:
            axes = [axes]
            
        for i, output_name in enumerate(output_names):
            if output_name not in self.results['outputs']:
                continue
                
            result = self.results['outputs'][output_name]
            param_names = self.param_names
            
            # 梯度图
            ax1 = axes[i][0]
            gradients = [result['gradients'][name] for name in param_names]
            
            y_pos = np.arange(len(param_names))
            bars = ax1.barh(y_pos, gradients, alpha=0.7)
            
            # 根据梯度方向着色
            for j, bar in enumerate(bars):
                if gradients[j] > 0:
                    bar.set_color('green')
                elif gradients[j] < 0:
                    bar.set_color('red')
                    
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(param_names)
            ax1.set_xlabel('梯度')
            ax1.set_title(f'{output_name} - 梯度灵敏度')
            ax1.grid(True, alpha=0.3)
            ax1.axvline(x=0, color='black', linewidth=0.5)
            
            # 弹性图
            ax2 = axes[i][1]
            elasticities = [result['elasticities'][name] for name in param_names]
            
            bars2 = ax2.barh(y_pos, elasticities, alpha=0.7)
            
            # 根据弹性方向着色
            for j, bar in enumerate(bars2):
                if elasticities[j] > 0:
                    bar.set_color('lightgreen')
                elif elasticities[j] < 0:
                    bar.set_color('lightcoral')
                    
            ax2.set_yticks(y_pos)
            ax2.set_yticklabels(param_names)
            ax2.set_xlabel('弹性')
            ax2.set_title(f'{output_name} - 弹性系数')
            ax2.grid(True, alpha=0.3)
            ax2.axvline(x=0, color='black', linewidth=0.5)
            
        fig.tight_layout()
        plt.show()
        
        return fig, axes

class CompositeSensitivityAnalyzer:
    """综合灵敏度分析器，组合多种方法"""
    
    def __init__(self, parameters: List[ParameterRange]):
        self.parameters = parameters
        self.analyzers = {
            'sobol': SobolAnalyzer(parameters),
            'morris': MorrisAnalyzer(parameters),
            'gradient': GradientSensitivityAnalyzer(parameters)
        }
        self.results = {}
        
    def analyze(self, 
                model_func: Callable,
                output_names: List[str],
                methods: List[str] = None,
                **kwargs) -> Dict:
        """
        执行综合灵敏度分析
        
        Args:
            model_func: 模型函数
            output_names: 输出名称
            methods: 分析方法列表 ['sobol', 'morris', 'gradient']
            **kwargs: 各方法的额外参数
            
        Returns:
            综合灵敏度结果
        """
        if methods is None:
            methods = ['sobol', 'morris', 'gradient']
            
        self.results = {
            'methods': {},
            'composite': {},
            'parameters': [p.name for p in self.parameters]
        }
        
        for method in methods:
            if method in self.analyzers:
                print(f"\n执行 {method} 灵敏度分析...")
                
                try:
                    # 提取该方法特定的参数
                    method_kwargs = {}
                    for key, value in kwargs.items():
                        if key.startswith(f"{method}_"):
                            method_kwargs[key[len(method)+1:]] = value
                            
                    # 执行分析
                    result = self.analyzers[method].analyze(model_func, output_names, 
                                                           **method_kwargs)
                    self.results['methods'][method] = result
                    
                except Exception as e:
                    print(f"{method} 分析失败: {e}")
                    
        # 计算综合结果
        self._compute_composite_results(output_names)
        
        return self.results
        
    def _compute_composite_results(self, output_names: List[str]):
        """计算综合结果"""
        for output_name in output_names:
            composite_result = {
                'parameter_importance': {},
                'method_agreement': {},
                'consistency_score': 0
            }
            
            param_names = [p.name for p in self.parameters]
            
            # 初始化重要性分数
            for param in param_names:
                composite_result['parameter_importance'][param] = {
                    'scores': {},
                    'average_score': 0,
                    'rank': 0
                }
                
            # 收集各方法的结果
            method_scores = {}
            
            for method, result in self.results['methods'].items():
                if 'outputs' in result and output_name in result['outputs']:
                    method_output = result['outputs'][output_name]
                    
                    # 提取灵敏度分数
                    scores = self._extract_scores(method, method_output, param_names)
                    method_scores[method] = scores
                    
                    # 存储到综合结果
                    for param, score in scores.items():
                        if param in composite_result['parameter_importance']:
                            composite_result['parameter_importance'][param]['scores'][method] = score
                            
            # 计算平均分数
            for param in param_names:
                scores = []
                for method in method_scores:
                    if param in method_scores[method]:
                        scores.append(method_scores[method][param])
                        
                if scores:
                    composite_result['parameter_importance'][param]['average_score'] = np.mean(scores)
                    
            # 排序
            avg_scores = [(param, composite_result['parameter_importance'][param]['average_score']) 
                         for param in param_names]
            avg_scores.sort(key=lambda x: x[1], reverse=True)
            
            for rank, (param, _) in enumerate(avg_scores):
                composite_result['parameter_importance'][param]['rank'] = rank + 1
                
            # 计算方法一致性
            if len(method_scores) > 1:
                consistency = self._compute_consistency(method_scores)
                composite_result['method_agreement'] = consistency
                composite_result['consistency_score'] = np.mean(list(consistency.values()))
                
            self.results['composite'][output_name] = composite_result
            
    def _extract_scores(self, method: str, method_output: Dict, param_names: List[str]) -> Dict:
        """从方法结果中提取灵敏度分数"""
        scores = {}
        
        if method == 'sobol':
            # 使用总效应指数
            if 'ST' in method_output:
                for param in param_names:
                    if param in method_output['ST']:
                        scores[param] = method_output['ST'][param]
                        
        elif method == 'morris':
            # 使用μ*
            if 'mu_star' in method_output:
                for param in param_names:
                    if param in method_output['mu_star']:
                        scores[param] = method_output['mu_star'][param]
                        
        elif method == 'gradient':
            # 使用弹性绝对值
            if 'elasticities' in method_output:
                for param in param_names:
                    if param in method_output['elasticities']:
                        scores[param] = abs(method_output['elasticities'][param])
                        
        return scores
        
    def _compute_consistency(self, method_scores: Dict[str, Dict[str, float]]) -> Dict:
        """计算方法间的一致性"""
        methods = list(method_scores.keys())
        n_methods = len(methods)
        
        if n_methods < 2:
            return {}
            
        # 计算两两之间的相关系数
        consistency = {}
        
        for i in range(n_methods):
            for j in range(i+1, n_methods):
                method1 = methods[i]
                method2 = methods[j]
                
                scores1 = method_scores[method1]
                scores2 = method_scores[method2]
                
                # 获取共同参数
                common_params = set(scores1.keys()) & set(scores2.keys())
                
                if len(common_params) >= 2:
                    values1 = [scores1[p] for p in common_params]
                    values2 = [scores2[p] for p in common_params]
                    
                    # 计算秩相关系数
                    correlation = sp_stats.spearmanr(values1, values2)[0]
                    consistency[f"{method1}_{method2}"] = correlation
                    
        return consistency
        
    def plot_composite_results(self, output_names: Optional[List[str]] = None):
        """绘制综合结果"""
        import matplotlib.pyplot as plt
        
        if not self.results or 'composite' not in self.results:
            print("未找到综合结果")
            return
            
        if output_names is None:
            output_names = list(self.results['composite'].keys())
            
        for output_name in output_names:
            if output_name not in self.results['composite']:
                continue
                
            composite = self.results['composite'][output_name]
            param_names = list(composite['parameter_importance'].keys())
            
            # 创建图形
            fig, axes = plt.subplots(1, 2, figsize=(14, 6))
            
            # 1. 平均重要性条形图
            ax1 = axes[0]
            avg_scores = [composite['parameter_importance'][p]['average_score'] 
                         for p in param_names]
            
            y_pos = np.arange(len(param_names))
            ax1.barh(y_pos, avg_scores, alpha=0.7)
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(param_names)
            ax1.set_xlabel('平均灵敏度分数')
            ax1.set_title(f'{output_name} - 综合灵敏度')
            ax1.grid(True, alpha=0.3)
            
            # 添加排名
            for i, (param, score) in enumerate(zip(param_names, avg_scores)):
                rank = composite['parameter_importance'][param]['rank']
                ax1.text(score, i, f' #{rank}', va='center')
                
            # 2. 方法一致性热图
            if composite['method_agreement']:
                ax2 = axes[1]
                
                # 提取方法对和相关系数
                method_pairs = list(composite['method_agreement'].keys())
                correlations = list(composite['method_agreement'].values())
                
                # 创建热图数据
                methods = set()
                for pair in method_pairs:
                    m1, m2 = pair.split('_')
                    methods.add(m1)
                    methods.add(m2)
                    
                methods = sorted(list(methods))
                n_methods = len(methods)
                heatmap_data = np.ones((n_methods, n_methods))
                
                for pair, corr in zip(method_pairs, correlations):
                    m1, m2 = pair.split('_')
                    i = methods.index(m1)
                    j = methods.index(m2)
                    heatmap_data[i, j] = corr
                    heatmap_data[j, i] = corr
                    
                # 绘制热图
                im = ax2.imshow(heatmap_data, cmap='RdYlGn', vmin=-1, vmax=1)
                ax2.set_xticks(np.arange(n_methods))
                ax2.set_yticks(np.arange(n_methods))
                ax2.set_xticklabels(methods)
                ax2.set_yticklabels(methods)
                
                # 添加文本
                for i in range(n_methods):
                    for j in range(n_methods):
                        text = ax2.text(j, i, f'{heatmap_data[i, j]:.2f}',
                                       ha="center", va="center", color="black")
                        
                ax2.set_title(f'方法一致性 (总: {composite["consistency_score"]:.2f})')
                plt.colorbar(im, ax=ax2)
                
            fig.suptitle(f'综合灵敏度分析 - {output_name}', fontsize=16)
            fig.tight_layout()
            plt.show()