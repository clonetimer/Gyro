"""
参数扫描
======

实现系统参数扫描分析，用于探索参数空间。
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
import warnings
from dataclasses import dataclass
import itertools
from concurrent.futures import ProcessPoolExecutor, as_completed
import pandas as pd

@dataclass
class SweepParameter:
    """扫描参数定义"""
    name: str
    values: List[float]
    logarithmic: bool = False
    
    def __post_init__(self):
        if not self.values:
            raise ValueError(f"参数 {self.name} 必须有值列表")
            
        if self.logarithmic:
            # 确保所有值都为正数
            if any(v <= 0 for v in self.values):
                raise ValueError(f"对数扫描时参数 {self.name} 的所有值必须为正数")

class ParameterSweep:
    """参数扫描分析器"""
    
    def __init__(self, parameters: List[SweepParameter]):
        self.parameters = parameters
        self.param_names = [p.name for p in parameters]
        self.results = {}
        
    def sweep(self, 
              model_func: Callable[[Dict[str, float]], Dict[str, float]],
              output_names: List[str],
              parallel: bool = True,
              max_workers: Optional[int] = None) -> Dict:
        """
        执行参数扫描
        
        Args:
            model_func: 模型函数，接收参数字典，返回输出字典
            output_names: 输出名称列表
            parallel: 是否并行执行
            max_workers: 最大工作进程数
            
        Returns:
            扫描结果
        """
        print("开始参数扫描...")
        
        # 生成参数组合
        param_combinations = self._generate_combinations()
        n_combinations = len(param_combinations)
        
        print(f"参数组合总数: {n_combinations}")
        
        # 执行扫描
        if parallel:
            results = self._run_parallel(model_func, param_combinations, 
                                        output_names, max_workers)
        else:
            results = self._run_serial(model_func, param_combinations, output_names)
            
        # 处理结果
        processed_results = self._process_results(results, param_combinations)
        
        print("参数扫描完成")
        return processed_results
        
    def _generate_combinations(self) -> List[Dict[str, float]]:
        """生成参数组合"""
        # 获取每个参数的值列表
        param_values = [p.values for p in self.parameters]
        
        # 生成所有组合
        combinations = list(itertools.product(*param_values))
        
        # 转换为字典列表
        param_combinations = []
        for combo in combinations:
            params = {}
            for i, name in enumerate(self.param_names):
                params[name] = combo[i]
            param_combinations.append(params)
            
        return param_combinations
        
    def _run_serial(self, 
                   model_func: Callable,
                   param_combinations: List[Dict[str, float]],
                   output_names: List[str]) -> List[Dict[str, Any]]:
        """串行执行扫描"""
        results = []
        n_total = len(param_combinations)
        
        for i, params in enumerate(param_combinations):
            if i % max(1, n_total // 10) == 0:
                print(f"进度: {i}/{n_total} ({i/n_total*100:.1f}%)")
                
            try:
                outputs = model_func(params)
                result = {'params': params.copy()}
                
                for name in output_names:
                    if name in outputs:
                        # 尝试转换为标量
                        val = outputs[name]
                        if isinstance(val, (np.ndarray, list)):
                            if len(val) > 0:
                                result[name] = float(val[-1])  # 取最后一个值
                            else:
                                result[name] = np.nan
                        else:
                            result[name] = float(val)
                    else:
                        result[name] = np.nan
                        
                results.append(result)
                
            except Exception as e:
                warnings.warn(f"参数组合 {params} 执行失败: {e}")
                result = {'params': params.copy()}
                for name in output_names:
                    result[name] = np.nan
                results.append(result)
                
        return results
        
    def _run_parallel(self, 
                     model_func: Callable,
                     param_combinations: List[Dict[str, float]],
                     output_names: List[str],
                     max_workers: Optional[int]) -> List[Dict[str, Any]]:
        """并行执行扫描"""
        results = []
        n_total = len(param_combinations)
        
        # 准备任务
        tasks = [(model_func, params, output_names) for params in param_combinations]
        
        # 使用进程池
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_index = {
                executor.submit(self._evaluate_single, task): i 
                for i, task in enumerate(tasks)
            }
            
            # 收集结果
            completed = 0
            for future in as_completed(future_to_index):
                i = future_to_index[future]
                completed += 1
                
                if completed % max(1, n_total // 10) == 0:
                    print(f"进度: {completed}/{n_total} ({completed/n_total*100:.1f}%)")
                    
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    warnings.warn(f"任务 {i} 执行失败: {e}")
                    # 创建空结果
                    result = {'params': param_combinations[i].copy()}
                    for name in output_names:
                        result[name] = np.nan
                    results.append(result)
                    
        # 按原始顺序排序
        results.sort(key=lambda x: next((i for i, p in enumerate(param_combinations) 
                                        if p == x['params']), 0))
        
        return results
        
    @staticmethod
    def _evaluate_single(task: Tuple) -> Dict[str, Any]:
        """评估单个参数组合（用于并行）"""
        model_func, params, output_names = task
        
        try:
            outputs = model_func(params)
            result = {'params': params.copy()}
            
            for name in output_names:
                if name in outputs:
                    val = outputs[name]
                    if isinstance(val, (np.ndarray, list)):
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
            raise RuntimeError(f"模型执行失败: {e}")
            
    def _process_results(self, 
                        results: List[Dict[str, Any]],
                        param_combinations: List[Dict[str, float]]) -> Dict:
        """处理扫描结果"""
        # 创建DataFrame
        data = []
        
        for result in results:
            row = result['params'].copy()
            for key in result:
                if key != 'params':
                    row[key] = result[key]
            data.append(row)
            
        df = pd.DataFrame(data)
        
        # 提取统计信息
        stats = {}
        output_columns = [col for col in df.columns if col not in self.param_names]
        
        for output in output_columns:
            if output in df.columns:
                stats[output] = {
                    'mean': df[output].mean(),
                    'std': df[output].std(),
                    'min': df[output].min(),
                    'max': df[output].max(),
                    'median': df[output].median(),
                    'success_rate': 1 - df[output].isna().sum() / len(df)
                }
                
        # 识别最佳参数组合
        best_combinations = {}
        
        for output in output_columns:
            if output in df.columns and df[output].notna().any():
                # 找到最小值（假设最小化）
                best_idx = df[output].idxmin()
                best_combinations[output] = {
                    'params': param_combinations[int(best_idx)],
                    'value': df[output].iloc[best_idx]
                }
                
        self.results = {
            'dataframe': df,
            'statistics': stats,
            'best_combinations': best_combinations,
            'n_combinations': len(param_combinations),
            'n_successful': len(df) - df[output_columns].isna().all(axis=1).sum(),
            'parameters': self.param_names,
            'outputs': output_columns
        }
        
        return self.results
        
    def plot_surface(self, 
                    param_x: str,
                    param_y: str,
                    output: str,
                    log_x: bool = False,
                    log_y: bool = False):
        """绘制参数表面图"""
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d import Axes3D
        
        if not self.results:
            print("未找到扫描结果")
            return
            
        df = self.results['dataframe']
        
        if param_x not in df.columns or param_y not in df.columns or output not in df.columns:
            print(f"缺少所需列: {param_x}, {param_y}, {output}")
            return
            
        # 提取数据
        x_vals = df[param_x].unique()
        y_vals = df[param_y].unique()
        
        if len(x_vals) <= 1 or len(y_vals) <= 1:
            print("需要至少两个不同的值来创建表面图")
            return
            
        # 创建网格
        X, Y = np.meshgrid(sorted(x_vals), sorted(y_vals))
        Z = np.zeros_like(X)
        
        # 填充Z值
        for i, x in enumerate(sorted(x_vals)):
            for j, y in enumerate(sorted(y_vals)):
                mask = (df[param_x] == x) & (df[param_y] == y)
                if mask.any():
                    Z[j, i] = df.loc[mask, output].iloc[0]
                else:
                    Z[j, i] = np.nan
                    
        # 创建图形
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        # 绘制表面
        surf = ax.plot_surface(X, Y, Z, cmap='viridis', alpha=0.8, 
                              linewidth=0.5, antialiased=True)
        
        # 标记最佳点
        if output in self.results['best_combinations']:
            best = self.results['best_combinations'][output]
            best_x = best['params'][param_x]
            best_y = best['params'][param_y]
            best_z = best['value']
            
            ax.scatter([best_x], [best_y], [best_z], 
                      color='red', s=200, marker='*', 
                      label=f'最佳: {best_z:.3e}')
            
        ax.set_xlabel(param_x)
        ax.set_ylabel(param_y)
        ax.set_zlabel(output)
        ax.set_title(f'{output} vs {param_x} 和 {param_y}')
        
        if log_x:
            ax.set_xscale('log')
        if log_y:
            ax.set_yscale('log')
            
        ax.legend()
        fig.colorbar(surf, ax=ax, shrink=0.5, aspect=5)
        
        plt.show()
        return fig, ax
        
    def plot_contour(self, 
                    param_x: str,
                    param_y: str,
                    output: str,
                    log_x: bool = False,
                    log_y: bool = False):
        """绘制等高线图"""
        import matplotlib.pyplot as plt
        
        if not self.results:
            print("未找到扫描结果")
            return
            
        df = self.results['dataframe']
        
        if param_x not in df.columns or param_y not in df.columns or output not in df.columns:
            print(f"缺少所需列: {param_x}, {param_y}, {output}")
            return
            
        # 提取数据
        x_vals = df[param_x].unique()
        y_vals = df[param_y].unique()
        
        if len(x_vals) <= 1 or len(y_vals) <= 1:
            print("需要至少两个不同的值来创建等高线图")
            return
            
        # 创建网格
        X, Y = np.meshgrid(sorted(x_vals), sorted(y_vals))
        Z = np.zeros_like(X)
        
        # 填充Z值
        for i, x in enumerate(sorted(x_vals)):
            for j, y in enumerate(sorted(y_vals)):
                mask = (df[param_x] == x) & (df[param_y] == y)
                if mask.any():
                    Z[j, i] = df.loc[mask, output].iloc[0]
                else:
                    Z[j, i] = np.nan
                    
        # 创建图形
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # 绘制等高线
        contour = ax.contour(X, Y, Z, levels=20, cmap='viridis', linewidths=1)
        ax.clabel(contour, inline=True, fontsize=8)
        
        # 填充等高线
        contourf = ax.contourf(X, Y, Z, levels=50, cmap='viridis', alpha=0.7)
        
        # 标记最佳点
        if output in self.results['best_combinations']:
            best = self.results['best_combinations'][output]
            best_x = best['params'][param_x]
            best_y = best['params'][param_y]
            
            ax.scatter(best_x, best_y, color='red', s=200, marker='*',
                      label=f'最佳点: ({best_x:.3e}, {best_y:.3e})')
            
        ax.set_xlabel(param_x)
        ax.set_ylabel(param_y)
        ax.set_title(f'{output} 等高线图')
        
        if log_x:
            ax.set_xscale('log')
        if log_y:
            ax.set_yscale('log')
            
        ax.legend()
        fig.colorbar(contourf, ax=ax)
        
        plt.show()
        return fig, ax
        
    def plot_slice(self, 
                  param: str,
                  output: str,
                  fixed_params: Optional[Dict[str, float]] = None,
                  log_x: bool = False,
                  log_y: bool = False):
        """绘制参数切片图"""
        import matplotlib.pyplot as plt
        
        if not self.results:
            print("未找到扫描结果")
            return
            
        df = self.results['dataframe']
        
        if param not in df.columns or output not in df.columns:
            print(f"缺少所需列: {param}, {output}")
            return
            
        # 固定其他参数
        if fixed_params:
            mask = np.ones(len(df), dtype=bool)
            for fixed_param, value in fixed_params.items():
                if fixed_param in df.columns:
                    mask = mask & (df[fixed_param] == value)
                    
            df_slice = df[mask].copy()
        else:
            df_slice = df.copy()
            
        if len(df_slice) == 0:
            print("没有满足固定参数条件的数据")
            return
            
        # 按参数排序
        df_slice = df_slice.sort_values(param)
        
        # 创建图形
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # 绘制曲线
        ax.plot(df_slice[param], df_slice[output], 'b-o', linewidth=2, 
               markersize=6, alpha=0.8, label=output)
        
        # 标记最佳点
        if output in self.results['best_combinations']:
            best = self.results['best_combinations'][output]
            best_x = best['params'][param]
            best_y = best['value']
            
            ax.scatter(best_x, best_y, color='red', s=150, marker='*',
                      label=f'最佳点: {best_y:.3e}')
            
        ax.set_xlabel(param)
        ax.set_ylabel(output)
        
        # 创建标题
        title = f'{output} vs {param}'
        if fixed_params:
            fixed_str = ', '.join([f'{k}={v:.3e}' for k, v in fixed_params.items()])
            title += f' ({fixed_str}固定)'
        ax.set_title(title)
        
        if log_x:
            ax.set_xscale('log')
        if log_y:
            ax.set_yscale('log')
            
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        plt.show()
        return fig, ax
        
    def export_results(self, filename: str, format: str = 'csv'):
        """导出结果"""
        if not self.results:
            print("未找到扫描结果")
            return
            
        if format == 'csv':
            self.results['dataframe'].to_csv(filename, index=False)
            print(f"结果已导出至 CSV: {filename}")
            
        elif format == 'excel':
            self.results['dataframe'].to_excel(filename, index=False)
            print(f"结果已导出至 Excel: {filename}")
            
        elif format == 'h5':
            import h5py
            
            with h5py.File(filename, 'w') as f:
                # 保存数据
                df_group = f.create_group('data')
                df = self.results['dataframe']
                
                for col in df.columns:
                    df_group.create_dataset(col, data=df[col].values)
                    
                # 保存元数据
                meta_group = f.create_group('metadata')
                meta_group.attrs['n_combinations'] = self.results['n_combinations']
                meta_group.attrs['n_successful'] = self.results['n_successful']
                
            print(f"结果已导出至 HDF5: {filename}")
            
        else:
            raise ValueError(f"不支持的导出格式: {format}")

class GridSearch(ParameterSweep):
    """网格搜索优化器"""
    
    def __init__(self, parameters: List[SweepParameter]):
        super().__init__(parameters)
        
    def find_optimal(self, 
                    model_func: Callable,
                    objective_name: str,
                    minimize: bool = True,
                    constraints: Optional[List[Callable]] = None,
                    parallel: bool = True) -> Dict:
        """
        使用网格搜索寻找最优参数
        
        Args:
            model_func: 模型函数
            objective_name: 目标函数名称
            minimize: 是否最小化目标
            constraints: 约束函数列表，返回布尔值
            parallel: 是否并行
            
        Returns:
            最优参数和结果
        """
        print("开始网格搜索优化...")
        
        # 执行参数扫描
        results = self.sweep(model_func, [objective_name], parallel)
        
        df = results['dataframe']
        
        # 应用约束
        if constraints:
            mask = np.ones(len(df), dtype=bool)
            for constraint_func in constraints:
                # 约束函数应接收DataFrame行并返回布尔值
                mask = mask & df.apply(constraint_func, axis=1)
            df_constrained = df[mask].copy()
        else:
            df_constrained = df.copy()
            
        if len(df_constrained) == 0:
            print("没有满足约束的解")
            return {}
            
        # 找到最优解
        if minimize:
            best_idx = df_constrained[objective_name].idxmin()
        else:
            best_idx = df_constrained[objective_name].idxmax()
            
        best_row = df_constrained.loc[best_idx]
        
        # 提取最优参数
        optimal_params = {}
        for param in self.param_names:
            optimal_params[param] = best_row[param]
            
        optimal_value = best_row[objective_name]
        
        print(f"网格搜索完成，最优值: {optimal_value:.3e}")
        
        return {
            'optimal_params': optimal_params,
            'optimal_value': optimal_value,
            'all_results': results,
            'constrained': constraints is not None,
            'n_feasible': len(df_constrained),
            'n_total': len(df)
        }