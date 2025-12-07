"""
蒙特卡洛分析
==========

实现蒙特卡洛仿真，用于分析参数变化对系统性能的影响。
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
import warnings
import multiprocessing as mp
from tqdm import tqdm
from dataclasses import dataclass
import pandas as pd
from scipy import stats as sp_stats

@dataclass
class Distribution:
    """概率分布定义"""
    name: str
    type: str  # 'normal', 'uniform', 'triangular', 'lognormal', 'beta', 'gamma'
    mean: float = 0.0
    std: float = 1.0
    min: Optional[float] = None
    max: Optional[float] = None
    a: Optional[float] = None  # 三角分布的最小值 / Beta分布的alpha
    b: Optional[float] = None  # 三角分布的众数 / Beta分布的beta
    c: Optional[float] = None  # 三角分布的最大值
    shape: Optional[float] = None  # Gamma分布的形状参数
    scale: Optional[float] = None  # Gamma分布的尺度参数
    
    def sample(self, size: int = 1) -> np.ndarray:
        """生成样本"""
        if self.type == 'normal':
            samples = np.random.normal(self.mean, self.std, size)
            if self.min is not None or self.max is not None:
                samples = np.clip(samples, self.min, self.max)
                
        elif self.type == 'uniform':
            if self.min is None or self.max is None:
                raise ValueError("均匀分布需要min和max参数")
            samples = np.random.uniform(self.min, self.max, size)
            
        elif self.type == 'triangular':
            if self.a is None or self.b is None or self.c is None:
                raise ValueError("三角分布需要a, b, c参数")
            samples = np.random.triangular(self.a, self.b, self.c, size)
            
        elif self.type == 'lognormal':
            # 将均值和标准差转换为对数正态分布的参数
            mu = np.log(self.mean**2 / np.sqrt(self.std**2 + self.mean**2))
            sigma = np.sqrt(np.log(1 + (self.std**2 / self.mean**2)))
            samples = np.random.lognormal(mu, sigma, size)
            
        elif self.type == 'beta':
            if self.a is None or self.b is None:
                raise ValueError("Beta分布需要a(alpha)和b(beta)参数")
            samples = np.random.beta(self.a, self.b, size)
            
        elif self.type == 'gamma':
            if self.shape is None or self.scale is None:
                raise ValueError("Gamma分布需要shape和scale参数")
            samples = np.random.gamma(self.shape, self.scale, size)
            
        elif self.type == 'exponential':
            if self.mean is None:
                raise ValueError("指数分布需要mean参数")
            samples = np.random.exponential(self.mean, size)
            
        else:
            raise ValueError(f"不支持的分布类型: {self.type}")
            
        return samples
        
    def pdf(self, x: np.ndarray) -> np.ndarray:
        """概率密度函数"""
        if self.type == 'normal':
            return sp_stats.norm.pdf(x, self.mean, self.std)
        elif self.type == 'uniform':
            if self.min is None or self.max is None:
                raise ValueError("均匀分布需要min和max参数")
            return sp_stats.uniform.pdf(x, self.min, self.max - self.min)
        elif self.type == 'triangular':
            if self.a is None or self.b is None or self.c is None:
                raise ValueError("三角分布需要a, b, c参数")
            return sp_stats.triang.pdf(x, (self.b - self.a)/(self.c - self.a), 
                                      self.a, self.c - self.a)
        else:
            warnings.warn(f"PDF计算不支持分布类型: {self.type}")
            return np.ones_like(x)

class MonteCarloAnalyzer:
    """蒙特卡洛分析器"""
    
    def __init__(self, 
                 n_runs: int = 1000, 
                 parallel: bool = True,
                 n_processes: Optional[int] = None,
                 random_seed: Optional[int] = None):
        """
        初始化蒙特卡洛分析器
        
        Args:
            n_runs: 仿真次数
            parallel: 是否并行
            n_processes: 进程数
            random_seed: 随机种子
        """
        self.n_runs = n_runs
        self.parallel = parallel
        self.n_processes = n_processes or max(1, mp.cpu_count() - 1)
        
        # 设置随机种子
        if random_seed is not None:
            np.random.seed(random_seed)
            
        self.distributions = {}
        self.results = {}
        self.correlation_matrix = None
        
    def add_parameter(self, name: str, distribution: Distribution):
        """添加参数分布"""
        self.distributions[name] = distribution
        
    def add_correlation(self, param1: str, param2: str, correlation: float):
        """添加参数相关性"""
        if not hasattr(self, 'correlations'):
            self.correlations = {}
            
        key = (min(param1, param2), max(param1, param2))
        self.correlations[key] = correlation
        
    def generate_samples(self, 
                        method: str = 'random',
                        latin_hypercube_samples: Optional[int] = None) -> pd.DataFrame:
        """
        生成参数样本
        
        Args:
            method: 采样方法 ('random', 'lhs', 'sobol', 'halton')
            latin_hypercube_samples: LHS样本数
            
        Returns:
            参数样本DataFrame
        """
        param_names = list(self.distributions.keys())
        n_params = len(param_names)
        
        if method == 'random':
            # 简单随机采样
            samples = np.random.rand(self.n_runs, n_params)
            
        elif method == 'lhs':
            # 拉丁超立方采样
            from scipy.stats import qmc
            sampler = qmc.LatinHypercube(d=n_params)
            samples = sampler.random(n=self.n_runs)
            
        elif method == 'sobol':
            # Sobol序列采样
            from scipy.stats import qmc
            sampler = qmc.Sobol(d=n_params, scramble=True)
            samples = sampler.random_base2(m=int(np.log2(self.n_runs)))
            samples = samples[:self.n_runs]  # 确保数量正确
            
        elif method == 'halton':
            # Halton序列采样
            from scipy.stats import qmc
            sampler = qmc.Halton(d=n_params, scramble=True)
            samples = sampler.random(n=self.n_runs)
            
        else:
            raise ValueError(f"不支持的采样方法: {method}")
            
        # 转换为实际参数值
        param_samples = {}
        for i, param_name in enumerate(param_names):
            dist = self.distributions[param_name]
            
            # 使用分位数函数转换均匀分布到目标分布
            if dist.type == 'normal':
                # 使用正态分布的PPF
                param_samples[param_name] = sp_stats.norm.ppf(samples[:, i], 
                                                             dist.mean, dist.std)
            elif dist.type == 'uniform':
                param_samples[param_name] = (dist.min + 
                                            samples[:, i] * (dist.max - dist.min))
            elif dist.type == 'lognormal':
                mu = np.log(dist.mean**2 / np.sqrt(dist.std**2 + dist.mean**2))
                sigma = np.sqrt(np.log(1 + (dist.std**2 / dist.mean**2)))
                param_samples[param_name] = sp_stats.lognorm.ppf(samples[:, i], 
                                                                sigma, scale=np.exp(mu))
            else:
                # 对于其他分布，使用逆变换采样
                param_samples[param_name] = dist.sample(self.n_runs)
                
        # 应用相关性（如果存在）
        if hasattr(self, 'correlations') and self.correlations:
            self._apply_correlations(param_samples)
            
        return pd.DataFrame(param_samples)
    
    def _apply_correlations(self, param_samples: Dict[str, np.ndarray]):
        """应用参数相关性"""
        param_names = list(param_samples.keys())
        n_params = len(param_names)
        n_samples = len(param_samples[param_names[0]])
        
        # 构建相关矩阵
        corr_matrix = np.eye(n_params)
        
        # 填充相关性
        for (param1, param2), corr in self.correlations.items():
            if param1 in param_names and param2 in param_names:
                i = param_names.index(param1)
                j = param_names.index(param2)
                corr_matrix[i, j] = corr
                corr_matrix[j, i] = corr
                
        self.correlation_matrix = corr_matrix
        
        # Cholesky分解
        try:
            L = np.linalg.cholesky(corr_matrix)
        except np.linalg.LinAlgError:
            # 矩阵不正定，使用最近的正定矩阵
            from scipy import linalg
            corr_matrix = self._nearest_spd(corr_matrix)
            L = np.linalg.cholesky(corr_matrix)
            
        # 应用相关性
        samples_array = np.column_stack([param_samples[name] for name in param_names])
        
        # 转换为标准正态分布
        for i, name in enumerate(param_names):
            dist = self.distributions[name]
            if dist.type == 'normal':
                # 已经是正态分布
                pass
            else:
                # 使用秩相关
                # 简化处理：使用经验CDF
                ranks = sp_stats.rankdata(samples_array[:, i])
                samples_array[:, i] = sp_stats.norm.ppf(ranks / (n_samples + 1))
                
        # 应用相关性
        correlated_samples = samples_array @ L.T
        
        # 转换回原始分布
        for i, name in enumerate(param_names):
            dist = self.distributions[name]
            
            if dist.type == 'normal':
                # 反变换到原始正态分布
                param_samples[name] = (correlated_samples[:, i] * dist.std + dist.mean)
            else:
                # 使用逆CDF
                # 简化处理：使用经验分布
                cdf_values = sp_stats.norm.cdf(correlated_samples[:, i])
                # 这里需要实现逆变换，简化处理
                param_samples[name] = dist.sample(n_samples)
                
    def _nearest_spd(self, A: np.ndarray) -> np.ndarray:
        """找到最近的正定矩阵"""
        from scipy import linalg
        
        B = (A + A.T) / 2
        _, s, V = linalg.svd(B)
        
        H = V.T @ np.diag(s) @ V
        
        A_spd = (B + H) / 2
        A_spd = (A_spd + A_spd.T) / 2
        
        # 确保最小特征值>0
        min_eig = np.min(np.real(linalg.eigvals(A_spd)))
        if min_eig <= 0:
            A_spd += (-min_eig * 1.01 + np.finfo(float).eps) * np.eye(A.shape[0])
            
        return A_spd
        
    def analyze(self, 
                simulation_func: Callable,
                output_names: List[str],
                metrics_func: Optional[Callable] = None,
                progress_bar: bool = True) -> Dict:
        """
        执行蒙特卡洛分析
        
        Args:
            simulation_func: 仿真函数，接收参数字典，返回输出字典
            output_names: 要记录的输出名称列表
            metrics_func: 计算性能指标的函数
            progress_bar: 是否显示进度条
            
        Returns:
            分析结果
        """
        # 生成参数样本
        param_samples_df = self.generate_samples()
        param_samples = param_samples_df.to_dict('records')
        
        self.logger = self._setup_logger()
        self.logger.log(f"开始蒙特卡洛分析，仿真次数: {self.n_runs}", "INFO")
        
        # 运行仿真
        if self.parallel:
            results = self._run_parallel(simulation_func, param_samples, 
                                        output_names, progress_bar)
        else:
            results = self._run_serial(simulation_func, param_samples, 
                                      output_names, progress_bar)
            
        # 计算统计信息
        self.results = self._compute_statistics(results, param_samples_df, 
                                               metrics_func)
        
        self.logger.log("蒙特卡洛分析完成", "INFO")
        return self.results
    
    def _setup_logger(self):
        """设置日志记录器"""
        class Logger:
            def __init__(self):
                pass
                
            def log(self, msg, level="INFO"):
                prefix = f"[{level}]" if level != "INFO" else ""
                print(f"{prefix} {msg}")
                
        return Logger()
        
    def _run_serial(self, 
                    simulation_func: Callable,
                    param_samples: List[Dict],
                    output_names: List[str],
                    progress_bar: bool) -> Dict[str, List]:
        """串行运行仿真"""
        results = {name: [] for name in output_names}
        all_params = []
        all_outputs = []
        
        if progress_bar:
            iterator = tqdm(param_samples, desc="蒙特卡洛仿真")
        else:
            iterator = param_samples
            
        for i, params in enumerate(iterator):
            all_params.append(params)
            
            try:
                outputs = simulation_func(params)
                all_outputs.append(outputs)
                
                for name in output_names:
                    if name in outputs:
                        results[name].append(outputs[name])
                    else:
                        results[name].append(np.nan)
            except Exception as e:
                warnings.warn(f"第 {i} 次仿真失败: {e}")
                all_outputs.append({})
                for name in output_names:
                    results[name].append(np.nan)
                    
        # 存储原始数据
        self.raw_params = all_params
        self.raw_outputs = all_outputs
        
        return results
    
    def _run_parallel(self,
                     simulation_func: Callable,
                     param_samples: List[Dict],
                     output_names: List[str],
                     progress_bar: bool) -> Dict[str, List]:
        """并行运行仿真"""
        # 创建进程池
        with mp.Pool(processes=self.n_processes) as pool:
            # 准备任务
            tasks = [(simulation_func, params, output_names) 
                    for params in param_samples]
            
            # 执行任务
            if progress_bar:
                results_list = list(tqdm(pool.imap(self._run_single_simulation, tasks), 
                                        total=len(tasks),
                                        desc="并行蒙特卡洛仿真"))
            else:
                results_list = pool.map(self._run_single_simulation, tasks)
                
        # 整理结果
        results = {name: [] for name in output_names}
        for run_results in results_list:
            for name, value in run_results.items():
                results[name].append(value)
                
        return results
    
    @staticmethod
    def _run_single_simulation(task: Tuple) -> Dict[str, float]:
        """运行单次仿真（用于并行）"""
        simulation_func, params, output_names = task
        
        try:
            outputs = simulation_func(params)
            result = {}
            
            for name in output_names:
                if name in outputs:
                    # 尝试转换为标量
                    val = outputs[name]
                    if isinstance(val, (np.ndarray, list)):
                        # 取最后一个值或均值
                        if len(val) > 0:
                            result[name] = float(val[-1])
                        else:
                            result[name] = np.nan
                    else:
                        result[name] = float(val)
                else:
                    result[name] = np.nan
                    
            return result
            
        except Exception as e:
            warnings.warn(f"仿真失败: {e}")
            return {name: np.nan for name in output_names}
    
    def _compute_statistics(self, 
                           results: Dict[str, List],
                           param_samples: pd.DataFrame,
                           metrics_func: Optional[Callable] = None) -> Dict:
        """计算统计信息"""
        stats = {
            'parameters': list(self.distributions.keys()),
            'n_runs': self.n_runs,
            'successful_runs': 0,
            'outputs': {},
            'correlations': {},
            'sensitivities': {},
            'failure_analysis': {}
        }
        
        # 计算每个输出的统计
        for output_name, values in results.items():
            # 转换为数组并移除NaN
            values_array = np.array(values)
            valid_mask = ~np.isnan(values_array)
            valid_values = values_array[valid_mask]
            
            if len(valid_values) == 0:
                continue
                
            # 基本统计
            stats['outputs'][output_name] = {
                'values': valid_values,
                'mean': np.mean(valid_values),
                'std': np.std(valid_values),
                'variance': np.var(valid_values),
                'min': np.min(valid_values),
                'max': np.max(valid_values),
                'median': np.median(valid_values),
                'percentile_5': np.percentile(valid_values, 5),
                'percentile_95': np.percentile(valid_values, 95),
                'iqr': np.percentile(valid_values, 75) - np.percentile(valid_values, 25),
                'skewness': sp_stats.skew(valid_values),
                'kurtosis': sp_stats.kurtosis(valid_values),
                'success_rate': np.mean(valid_mask)
            }
            
            # 分布拟合
            try:
                # 尝试拟合正态分布
                norm_params = sp_stats.norm.fit(valid_values)
                stats['outputs'][output_name]['norm_fit'] = {
                    'mean': norm_params[0],
                    'std': norm_params[1],
                    'ks_statistic': self._ks_test(valid_values, 'norm', norm_params)
                }
                
                # 尝试拟合对数正态分布
                lognorm_params = sp_stats.lognorm.fit(valid_values)
                stats['outputs'][output_name]['lognorm_fit'] = {
                    'shape': lognorm_params[0],
                    'loc': lognorm_params[1],
                    'scale': lognorm_params[2],
                    'ks_statistic': self._ks_test(valid_values, 'lognorm', lognorm_params)
                }
            except:
                pass
                
        stats['successful_runs'] = len(valid_values)
        
        # 计算参数-输出相关性
        self._compute_correlations(stats, param_samples, results)
        
        # 计算灵敏度
        self._compute_sensitivities(stats, param_samples, results)
        
        # 失败分析
        self._analyze_failures(stats, param_samples, results)
        
        # 计算性能指标（如果有）
        if metrics_func is not None:
            stats['metrics'] = self._compute_metrics(metrics_func, results)
            
        return stats
    
    def _ks_test(self, data: np.ndarray, dist_name: str, params: Tuple) -> float:
        """Kolmogorov-Smirnov检验"""
        if dist_name == 'norm':
            dist = sp_stats.norm(*params)
        elif dist_name == 'lognorm':
            dist = sp_stats.lognorm(*params)
        else:
            return np.nan
            
        return sp_stats.kstest(data, dist.cdf)[0]
        
    def _compute_correlations(self, stats: Dict, 
                             param_samples: pd.DataFrame,
                             results: Dict[str, List]):
        """计算相关性"""
        param_names = list(self.distributions.keys())
        output_names = list(results.keys())
        
        # 构建相关矩阵
        corr_matrix = np.zeros((len(param_names), len(output_names)))
        p_values = np.zeros((len(param_names), len(output_names)))
        
        for i, param_name in enumerate(param_names):
            for j, output_name in enumerate(output_names):
                param_data = param_samples[param_name].values
                output_data = np.array(results[output_name])
                
                # 移除NaN
                mask = ~np.isnan(output_data)
                if np.sum(mask) > 10:  # 需要足够样本
                    param_valid = param_data[mask]
                    output_valid = output_data[mask]
                    
                    # 计算Pearson相关系数
                    corr, p_val = sp_stats.pearsonr(param_valid, output_valid)
                    corr_matrix[i, j] = corr
                    p_values[i, j] = p_val
                    
        stats['correlations']['pearson'] = {
            'matrix': corr_matrix,
            'p_values': p_values,
            'param_names': param_names,
            'output_names': output_names
        }
        
    def _compute_sensitivities(self, stats: Dict,
                              param_samples: pd.DataFrame,
                              results: Dict[str, List]):
        """计算灵敏度"""
        # 使用回归分析计算灵敏度
        param_names = list(self.distributions.keys())
        
        for output_name, values in results.items():
            output_data = np.array(values)
            mask = ~np.isnan(output_data)
            
            if np.sum(mask) < 10:
                continue
                
            # 准备数据
            X = param_samples.values[mask]
            y = output_data[mask]
            
            # 标准化
            X_mean = np.mean(X, axis=0)
            X_std = np.std(X, axis=0)
            y_mean = np.mean(y)
            y_std = np.std(y)
            
            X_norm = (X - X_mean) / X_std
            y_norm = (y - y_mean) / y_std
            
            # 线性回归
            try:
                from sklearn.linear_model import LinearRegression
                from sklearn.metrics import r2_score
                
                model = LinearRegression()
                model.fit(X_norm, y_norm)
                
                # 计算灵敏度（标准化回归系数）
                sensitivities = model.coef_
                
                # 计算重要性（标准化系数的绝对值）
                importance = np.abs(sensitivities) / np.sum(np.abs(sensitivities))
                
                stats['sensitivities'][output_name] = {
                    'coefficients': dict(zip(param_names, sensitivities)),
                    'importance': dict(zip(param_names, importance)),
                    'r_squared': r2_score(y_norm, model.predict(X_norm)),
                    'intercept': model.intercept_
                }
            except:
                pass
                
    def _analyze_failures(self, stats: Dict,
                         param_samples: pd.DataFrame,
                         results: Dict[str, List]):
        """分析失败案例"""
        output_names = list(results.keys())
        
        for output_name in output_names:
            output_data = np.array(results[output_name])
            success_mask = ~np.isnan(output_data)
            failure_mask = np.isnan(output_data)
            
            if np.sum(failure_mask) > 0:
                # 分析失败案例的参数分布
                failure_params = {}
                
                for param_name in self.distributions.keys():
                    param_data = param_samples[param_name].values
                    
                    # 成功和失败的参数统计
                    success_params = param_data[success_mask]
                    failure_params_data = param_data[failure_mask]
                    
                    if len(success_params) > 0 and len(failure_params_data) > 0:
                        failure_params[param_name] = {
                            'success_mean': np.mean(success_params),
                            'success_std': np.std(success_params),
                            'failure_mean': np.mean(failure_params_data),
                            'failure_std': np.std(failure_params_data),
                            't_test': sp_stats.ttest_ind(success_params, failure_params_data)[1]
                        }
                        
                stats['failure_analysis'][output_name] = {
                    'failure_rate': np.mean(failure_mask),
                    'failure_count': int(np.sum(failure_mask)),
                    'parameter_differences': failure_params
                }
                
    def _compute_metrics(self, 
                        metrics_func: Callable,
                        results: Dict[str, List]) -> Dict:
        """计算性能指标"""
        # 这里实现具体的指标计算逻辑
        pass
    
    def create_report(self) -> str:
        """创建分析报告"""
        if not self.results:
            return "未找到分析结果"
            
        report = "="*60 + "\n"
        report += "蒙特卡洛分析报告\n"
        report += "="*60 + "\n\n"
        
        # 基本信息
        report += f"仿真次数: {self.results['n_runs']}\n"
        report += f"成功次数: {self.results['successful_runs']}\n"
        report += f"成功率: {self.results['successful_runs']/self.results['n_runs']*100:.1f}%\n\n"
        
        # 参数信息
        report += "分析参数:\n"
        for param_name in self.results['parameters']:
            dist = self.distributions[param_name]
            report += f"  {param_name}: {dist.type}"
            if dist.type == 'normal':
                report += f", μ={dist.mean:.3e}, σ={dist.std:.3e}"
            elif dist.type == 'uniform':
                report += f", 范围=[{dist.min:.3e}, {dist.max:.3e}]"
            report += "\n"
        report += "\n"
        
        # 输出统计
        report += "输出统计:\n"
        for output_name, output_stats in self.results['outputs'].items():
            report += f"  {output_name}:\n"
            report += f"    均值: {output_stats['mean']:.3e}\n"
            report += f"    标准差: {output_stats['std']:.3e}\n"
            report += f"    范围: [{output_stats['min']:.3e}, {output_stats['max']:.3e}]\n"
            report += f"    5%分位数: {output_stats['percentile_5']:.3e}\n"
            report += f"    95%分位数: {output_stats['percentile_95']:.3e}\n"
            report += f"    偏度: {output_stats['skewness']:.3f}\n"
            report += f"    峰度: {output_stats['kurtosis']:.3f}\n"
            report += f"    成功概率: {output_stats['success_rate']:.3f}\n"
            
        # 灵敏度分析
        if 'sensitivities' in self.results:
            report += "\n灵敏度分析:\n"
            for output_name, sens in self.results['sensitivities'].items():
                report += f"  {output_name}:\n"
                for param_name, importance in sens['importance'].items():
                    report += f"    {param_name}: {importance:.3f}\n"
                    
        return report
    
    def plot_distributions(self, output_names: Optional[List[str]] = None):
        """绘制输出分布"""
        import matplotlib.pyplot as plt
        
        if output_names is None:
            output_names = list(self.results['outputs'].keys())
            
        n_outputs = len(output_names)
        fig, axes = plt.subplots(n_outputs, 2, figsize=(12, 4*n_outputs))
        
        if n_outputs == 1:
            axes = [axes]
            
        for i, output_name in enumerate(output_names):
            if output_name in self.results['outputs']:
                output_stats = self.results['outputs'][output_name]
                values = output_stats['values']
                
                # 直方图
                ax1 = axes[i][0]
                n, bins, patches = ax1.hist(values, bins=50, alpha=0.7, 
                                          edgecolor='black', density=True)
                
                # 添加拟合分布
                if 'norm_fit' in output_stats:
                    from scipy.stats import norm
                    x = np.linspace(np.min(values), np.max(values), 1000)
                    y = norm.pdf(x, output_stats['norm_fit']['mean'], 
                                output_stats['norm_fit']['std'])
                    ax1.plot(x, y, 'r-', linewidth=2, label='正态拟合')
                    
                ax1.set_xlabel(output_name)
                ax1.set_ylabel('概率密度')
                ax1.set_title(f'{output_name} - 分布')
                ax1.grid(True, alpha=0.3)
                ax1.legend()
                
                # 箱线图
                ax2 = axes[i][1]
                box = ax2.boxplot(values, vert=True, patch_artist=True)
                
                # 设置颜色
                box['boxes'][0].set_facecolor('lightblue')
                box['medians'][0].set_color('red')
                
                # 添加统计信息
                stats_text = (f'均值: {output_stats["mean"]:.3e}\n'
                             f'标准差: {output_stats["std"]:.3e}\n'
                             f'中位数: {output_stats["median"]:.3e}\n'
                             f'IQR: {output_stats["iqr"]:.3e}')
                
                ax2.text(0.05, 0.95, stats_text, transform=ax2.transAxes,
                        verticalalignment='top',
                        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
                
                ax2.set_ylabel(output_name)
                ax2.set_title(f'{output_name} - 箱线图')
                ax2.grid(True, alpha=0.3)
                
        fig.tight_layout()
        plt.show()
        
        return fig, axes
    
    def export_results(self, filename: str, format: str = 'h5'):
        """导出结果"""
        if format == 'h5':
            import h5py
            
            with h5py.File(filename, 'w') as f:
                # 保存参数分布
                dist_group = f.create_group('distributions')
                for name, dist in self.distributions.items():
                    dist_group.attrs[name] = str(dist)
                    
                # 保存结果
                res_group = f.create_group('results')
                for key, value in self.results.items():
                    if isinstance(value, dict):
                        sub_group = res_group.create_group(key)
                        for sub_key, sub_value in value.items():
                            if isinstance(sub_value, (np.ndarray, list)):
                                sub_group.create_dataset(sub_key, data=sub_value)
                    elif isinstance(value, (np.ndarray, list)):
                        res_group.create_dataset(key, data=value)
                        
        elif format == 'csv':
            # 创建综合DataFrame
            data_frames = []
            
            # 参数样本
            if hasattr(self, 'raw_params'):
                params_df = pd.DataFrame(self.raw_params)
                data_frames.append(params_df)
                
            # 输出结果
            outputs_df = pd.DataFrame(self.results.get('outputs', {}))
            data_frames.append(outputs_df)
            
            # 合并
            combined_df = pd.concat(data_frames, axis=1)
            combined_df.to_csv(filename, index=False)
            
        elif format == 'pickle':
            import pickle
            
            data = {
                'distributions': self.distributions,
                'results': self.results,
                'raw_params': getattr(self, 'raw_params', None),
                'raw_outputs': getattr(self, 'raw_outputs', None)
            }
            
            with open(filename, 'wb') as f:
                pickle.dump(data, f)
                
        else:
            raise ValueError(f"不支持的导出格式: {format}")
            
        print(f"蒙特卡洛分析结果已导出至: {filename}")