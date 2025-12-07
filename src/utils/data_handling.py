"""
数据处理工具
=============

实现激光陀螺仿真所需的数据处理功能，包括数据读写、转换、处理和可视化等。
"""

import numpy as np
import pandas as pd
import json
import yaml
import h5py
from typing import Dict, List, Optional, Tuple, Any, Callable
from enum import Enum
from dataclasses import dataclass
import logging
import os
import matplotlib.pyplot as plt

# 中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FileFormat(Enum):
    """文件格式枚举"""
    CSV = "csv"                  # CSV格式
    JSON = "json"                # JSON格式
    YAML = "yaml"                # YAML格式
    HDF5 = "hdf5"                # HDF5格式
    TXT = "txt"                  # 文本格式
    NPY = "npy"                  # NumPy二进制格式
    NPZ = "npz"                  # NumPy压缩格式
    MAT = "mat"                  # MATLAB格式

class InterpolationMethod(Enum):
    """插值方法枚举"""
    LINEAR = "linear"            # 线性插值
    NEarest = "nearest"          # 最近邻插值
    CUBIC = "cubic"              # 三次插值
    SPLINE = "spline"            # 样条插值
    POLYNOMIAL = "polynomial"    # 多项式插值

@dataclass
class DataSeries:
    """数据序列数据类"""
    name: str                   # 数据序列名称
    x: np.ndarray              # X轴数据
    y: np.ndarray              # Y轴数据
    x_label: str = "X"          # X轴标签
    y_label: str = "Y"          # Y轴标签
    description: str = ""       # 数据描述
    units: Dict[str, str] = None  # 单位字典，键为'x'或'y'
    metadata: Dict[str, Any] = None  # 元数据
    
    def __post_init__(self):
        """初始化后检查数据长度"""
        if len(self.x) != len(self.y):
            raise ValueError(f"X和Y数据长度必须相等，当前X={len(self.x)}，Y={len(self.y)}")
        
        if self.units is None:
            self.units = {"x": "", "y": ""}
        
        if self.metadata is None:
            self.metadata = {}
    
    def __len__(self) -> int:
        """获取数据长度"""
        return len(self.x)
    
    def append(self, x_value: float, y_value: float):
        """添加数据点"""
        self.x = np.append(self.x, x_value)
        self.y = np.append(self.y, y_value)
    
    def slice(self, start_index: int, end_index: int) -> 'DataSeries':
        """切片数据序列"""
        return DataSeries(
            name=self.name,
            x=self.x[start_index:end_index],
            y=self.y[start_index:end_index],
            x_label=self.x_label,
            y_label=self.y_label,
            description=self.description,
            units=self.units,
            metadata=self.metadata
        )
    
    def filter(self, condition: Callable[[np.ndarray, np.ndarray], np.ndarray]) -> 'DataSeries':
        """根据条件过滤数据"""
        mask = condition(self.x, self.y)
        return DataSeries(
            name=self.name,
            x=self.x[mask],
            y=self.y[mask],
            x_label=self.x_label,
            y_label=self.y_label,
            description=self.description,
            units=self.units,
            metadata=self.metadata
        )
    
    def interpolate(self, new_x: np.ndarray, method: InterpolationMethod = InterpolationMethod.LINEAR) -> 'DataSeries':
        """数据插值"""
        from scipy.interpolate import interp1d
        
        if method == InterpolationMethod.LINEAR:
            interp_func = interp1d(self.x, self.y, kind='linear')
        elif method == InterpolationMethod.NEAREST:
            interp_func = interp1d(self.x, self.y, kind='nearest')
        elif method == InterpolationMethod.CUBIC:
            interp_func = interp1d(self.x, self.y, kind='cubic')
        elif method == InterpolationMethod.SPLINE:
            from scipy.interpolate import UnivariateSpline
            interp_func = UnivariateSpline(self.x, self.y, s=0)
        elif method == InterpolationMethod.POLYNOMIAL:
            # 使用多项式拟合，然后插值
            coeffs = np.polyfit(self.x, self.y, deg=min(5, len(self.x)-1))
            interp_func = np.poly1d(coeffs)
        else:
            raise ValueError(f"不支持的插值方法: {method}")
        
        new_y = interp_func(new_x)
        
        return DataSeries(
            name=self.name,
            x=new_x,
            y=new_y,
            x_label=self.x_label,
            y_label=self.y_label,
            description=f"{self.description}（插值后）",
            units=self.units,
            metadata=self.metadata
        )
    
    def resample(self, num_points: int) -> 'DataSeries':
        """重采样数据"""
        new_x = np.linspace(self.x.min(), self.x.max(), num_points)
        return self.interpolate(new_x)

class DataLoader:
    """数据加载器类"""
    
    @staticmethod
    def load_from_file(file_path: str, format: Optional[FileFormat] = None, **kwargs) -> Any:
        """
        从文件加载数据
        
        Args:
            file_path: 文件路径
            format: 文件格式，如果为None则从文件扩展名推断
            **kwargs: 传递给底层加载函数的额外参数
            
        Returns:
            data: 加载的数据
        """
        if format is None:
            # 从文件扩展名推断格式
            ext = os.path.splitext(file_path)[1].lower().lstrip('.')
            try:
                format = FileFormat(ext)
            except ValueError:
                raise ValueError(f"无法从扩展名 {ext} 推断文件格式")
        
        if format == FileFormat.CSV:
            return DataLoader._load_csv(file_path, **kwargs)
        elif format == FileFormat.JSON:
            return DataLoader._load_json(file_path, **kwargs)
        elif format == FileFormat.YAML:
            return DataLoader._load_yaml(file_path, **kwargs)
        elif format == FileFormat.HDF5:
            return DataLoader._load_hdf5(file_path, **kwargs)
        elif format == FileFormat.TXT:
            return DataLoader._load_txt(file_path, **kwargs)
        elif format == FileFormat.NPY:
            return DataLoader._load_npy(file_path, **kwargs)
        elif format == FileFormat.NPZ:
            return DataLoader._load_npz(file_path, **kwargs)
        elif format == FileFormat.MAT:
            return DataLoader._load_mat(file_path, **kwargs)
        else:
            raise ValueError(f"不支持的文件格式: {format}")
    
    @staticmethod
    def _load_csv(file_path: str, **kwargs) -> pd.DataFrame:
        """加载CSV文件"""
        return pd.read_csv(file_path, **kwargs)
    
    @staticmethod
    def _load_json(file_path: str, **kwargs) -> Any:
        """加载JSON文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f, **kwargs)
    
    @staticmethod
    def _load_yaml(file_path: str, **kwargs) -> Any:
        """加载YAML文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f, **kwargs)
    
    @staticmethod
    def _load_hdf5(file_path: str, **kwargs) -> Any:
        """加载HDF5文件"""
        with h5py.File(file_path, 'r') as f:
            # 递归加载所有数据集
            def recursively_load(group):
                result = {}
                for key, item in group.items():
                    if isinstance(item, h5py.Group):
                        result[key] = recursively_load(item)
                    elif isinstance(item, h5py.Dataset):
                        result[key] = item[()]
                return result
            return recursively_load(f)
    
    @staticmethod
    def _load_txt(file_path: str, **kwargs) -> np.ndarray:
        """加载文本文件"""
        return np.loadtxt(file_path, **kwargs)
    
    @staticmethod
    def _load_npy(file_path: str, **kwargs) -> np.ndarray:
        """加载NumPy二进制文件"""
        return np.load(file_path, **kwargs)
    
    @staticmethod
    def _load_npz(file_path: str, **kwargs) -> Any:
        """加载NumPy压缩文件"""
        return np.load(file_path, **kwargs)
    
    @staticmethod
    def _load_mat(file_path: str, **kwargs) -> Any:
        """加载MATLAB文件"""
        from scipy.io import loadmat
        return loadmat(file_path, **kwargs)
    
    @staticmethod
    def load_data_series(file_path: str, x_col: str = None, y_col: str = None, 
                        format: Optional[FileFormat] = None, **kwargs) -> List[DataSeries]:
        """
        从文件加载数据序列
        
        Args:
            file_path: 文件路径
            x_col: X轴数据列名或索引
            y_col: Y轴数据列名或索引
            format: 文件格式，如果为None则从文件扩展名推断
            **kwargs: 传递给底层加载函数的额外参数
            
        Returns:
            data_series_list: 数据序列列表
        """
        data = DataLoader.load_from_file(file_path, format, **kwargs)
        
        if isinstance(data, pd.DataFrame):
            # 从DataFrame加载
            return DataLoader._from_dataframe(data, x_col, y_col)
        elif isinstance(data, np.ndarray):
            # 从NumPy数组加载
            return DataLoader._from_numpy_array(data, x_col, y_col)
        elif isinstance(data, dict):
            # 从字典加载
            return DataLoader._from_dict(data)
        else:
            raise TypeError(f"不支持的数据类型: {type(data)}")
    
    @staticmethod
    def _from_dataframe(df: pd.DataFrame, x_col: str = None, y_col: str = None) -> List[DataSeries]:
        """从DataFrame加载数据序列"""
        if x_col is None:
            # 默认使用第一列作为X
            x_col = df.columns[0]
        
        if y_col is None:
            # 默认使用所有其他列作为Y
            y_cols = [col for col in df.columns if col != x_col]
        elif isinstance(y_col, str):
            y_cols = [y_col]
        else:
            y_cols = y_col
        
        data_series_list = []
        for y_col in y_cols:
            ds = DataSeries(
                name=y_col,
                x=df[x_col].values,
                y=df[y_col].values,
                x_label=x_col,
                y_label=y_col,
                description=f"数据来自DataFrame，X列={x_col}，Y列={y_col}"
            )
            data_series_list.append(ds)
        
        return data_series_list
    
    @staticmethod
    def _from_numpy_array(arr: np.ndarray, x_col: int = 0, y_col: int = 1) -> List[DataSeries]:
        """从NumPy数组加载数据序列"""
        if arr.ndim == 1:
            # 一维数组，将索引作为X
            x = np.arange(len(arr))
            y = arr
            ds = DataSeries(
                name="Data",
                x=x,
                y=y,
                description="一维数组数据"
            )
            return [ds]
        elif arr.ndim == 2:
            # 二维数组，使用指定列作为X和Y
            x = arr[:, x_col]
            y = arr[:, y_col]
            ds = DataSeries(
                name=f"Data_{y_col}",
                x=x,
                y=y,
                description=f"二维数组数据，X列={x_col}，Y列={y_col}"
            )
            return [ds]
        else:
            raise ValueError(f"不支持的数组维度: {arr.ndim}")
    
    @staticmethod
    def _from_dict(data_dict: Dict[str, Any]) -> List[DataSeries]:
        """从字典加载数据序列"""
        data_series_list = []
        
        # 尝试识别数据序列格式
        if "data_series" in data_dict:
            # 标准数据序列格式
            for ds_dict in data_dict["data_series"]:
                ds = DataSeries(**ds_dict)
                data_series_list.append(ds)
        else:
            # 尝试自动识别
            for key, value in data_dict.items():
                if isinstance(value, dict) and "x" in value and "y" in value:
                    # 字典包含x和y键
                    ds = DataSeries(
                        name=key,
                        x=np.array(value["x"]),
                        y=np.array(value["y"]),
                        x_label=value.get("x_label", "X"),
                        y_label=value.get("y_label", "Y"),
                        description=value.get("description", ""),
                        units=value.get("units", {"x": "", "y": ""}),
                        metadata=value.get("metadata", {})
                    )
                    data_series_list.append(ds)
        
        return data_series_list

class DataWriter:
    """数据写入器类"""
    
    @staticmethod
    def save_to_file(data: Any, file_path: str, format: Optional[FileFormat] = None, **kwargs):
        """
        将数据保存到文件
        
        Args:
            data: 要保存的数据
            file_path: 文件路径
            format: 文件格式，如果为None则从文件扩展名推断
            **kwargs: 传递给底层保存函数的额外参数
        """
        if format is None:
            # 从文件扩展名推断格式
            ext = os.path.splitext(file_path)[1].lower().lstrip('.')
            try:
                format = FileFormat(ext)
            except ValueError:
                raise ValueError(f"无法从扩展名 {ext} 推断文件格式")
        
        if format == FileFormat.CSV:
            DataWriter._save_csv(data, file_path, **kwargs)
        elif format == FileFormat.JSON:
            DataWriter._save_json(data, file_path, **kwargs)
        elif format == FileFormat.YAML:
            DataWriter._save_yaml(data, file_path, **kwargs)
        elif format == FileFormat.HDF5:
            DataWriter._save_hdf5(data, file_path, **kwargs)
        elif format == FileFormat.TXT:
            DataWriter._save_txt(data, file_path, **kwargs)
        elif format == FileFormat.NPY:
            DataWriter._save_npy(data, file_path, **kwargs)
        elif format == FileFormat.NPZ:
            DataWriter._save_npz(data, file_path, **kwargs)
        elif format == FileFormat.MAT:
            DataWriter._save_mat(data, file_path, **kwargs)
        else:
            raise ValueError(f"不支持的文件格式: {format}")
        
        logger.info(f"成功保存数据到文件: {file_path}")
    
    @staticmethod
    def _save_csv(data: Any, file_path: str, **kwargs):
        """保存为CSV文件"""
        if isinstance(data, pd.DataFrame):
            data.to_csv(file_path, **kwargs)
        elif isinstance(data, np.ndarray):
            np.savetxt(file_path, data, delimiter=',', **kwargs)
        elif isinstance(data, list) and all(isinstance(ds, DataSeries) for ds in data):
            # 保存多个数据序列到CSV
            df = pd.DataFrame()
            for i, ds in enumerate(data):
                if i == 0:
                    df[ds.x_label] = ds.x
                df[ds.y_label] = ds.y
            df.to_csv(file_path, **kwargs)
        else:
            raise TypeError(f"不支持的数据类型: {type(data)}")
    
    @staticmethod
    def _save_json(data: Any, file_path: str, **kwargs):
        """保存为JSON文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, **kwargs)
    
    @staticmethod
    def _save_yaml(data: Any, file_path: str, **kwargs):
        """保存为YAML文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True, **kwargs)
    
    @staticmethod
    def _save_hdf5(data: Any, file_path: str, **kwargs):
        """保存为HDF5文件"""
        with h5py.File(file_path, 'w') as f:
            # 递归保存数据
            def recursively_save(group, data_dict):
                for key, value in data_dict.items():
                    if isinstance(value, dict):
                        subgroup = group.create_group(key)
                        recursively_save(subgroup, value)
                    elif isinstance(value, np.ndarray):
                        group.create_dataset(key, data=value)
                    elif isinstance(value, (int, float, str, bool)):
                        group.attrs[key] = value
            
            if isinstance(data, dict):
                recursively_save(f, data)
            elif isinstance(data, np.ndarray):
                f.create_dataset("data", data=data)
            else:
                raise TypeError(f"不支持的数据类型: {type(data)}")
    
    @staticmethod
    def _save_txt(data: Any, file_path: str, **kwargs):
        """保存为文本文件"""
        if isinstance(data, np.ndarray):
            np.savetxt(file_path, data, **kwargs)
        else:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(str(data))
    
    @staticmethod
    def _save_npy(data: np.ndarray, file_path: str, **kwargs):
        """保存为NumPy二进制文件"""
        np.save(file_path, data, **kwargs)
    
    @staticmethod
    def _save_npz(data: Any, file_path: str, **kwargs):
        """保存为NumPy压缩文件"""
        np.savez(file_path, **data, **kwargs)
    
    @staticmethod
    def _save_mat(data: Any, file_path: str, **kwargs):
        """保存为MATLAB文件"""
        from scipy.io import savemat
        savemat(file_path, data, **kwargs)
    
    @staticmethod
    def save_data_series(data_series: List[DataSeries] | DataSeries, file_path: str, 
                        format: Optional[FileFormat] = None, **kwargs):
        """
        保存数据序列到文件
        
        Args:
            data_series: 数据序列或数据序列列表
            file_path: 文件路径
            format: 文件格式，如果为None则从文件扩展名推断
            **kwargs: 传递给底层保存函数的额外参数
        """
        if isinstance(data_series, DataSeries):
            data_series = [data_series]
        
        # 转换为可保存的格式
        if format in [FileFormat.CSV, FileFormat.TXT]:
            # 保存为CSV或TXT
            df = pd.DataFrame()
            for i, ds in enumerate(data_series):
                if i == 0:
                    df[ds.x_label] = ds.x
                df[ds.y_label] = ds.y
            DataWriter.save_to_file(df, file_path, format, **kwargs)
        else:
            # 保存为其他格式
            data_dict = {
                "data_series": [
                    {
                        "name": ds.name,
                        "x": ds.x.tolist(),
                        "y": ds.y.tolist(),
                        "x_label": ds.x_label,
                        "y_label": ds.y_label,
                        "description": ds.description,
                        "units": ds.units,
                        "metadata": ds.metadata
                    }
                    for ds in data_series
                ]
            }
            DataWriter.save_to_file(data_dict, file_path, format, **kwargs)

class DataProcessor:
    """数据处理器类"""
    
    @staticmethod
    def moving_average(data: np.ndarray, window_size: int) -> np.ndarray:
        """
        移动平均滤波
        
        Args:
            data: 输入数据
            window_size: 窗口大小
            
        Returns:
            filtered_data: 滤波后的数据
        """
        if window_size < 1:
            raise ValueError(f"窗口大小必须大于0，当前为{window_size}")
        
        # 使用卷积计算移动平均
        window = np.ones(window_size) / window_size
        filtered_data = np.convolve(data, window, mode='same')
        
        return filtered_data
    
    @staticmethod
    def remove_outliers(data: np.ndarray, threshold: float = 3.0) -> np.ndarray:
        """
        移除异常值
        
        Args:
            data: 输入数据
            threshold: 标准差阈值
            
        Returns:
            filtered_data: 移除异常值后的数据
        """
        mean = np.mean(data)
        std = np.std(data)
        mask = np.abs(data - mean) < threshold * std
        return data[mask]
    
    @staticmethod
    def normalize(data: np.ndarray, target_min: float = 0.0, target_max: float = 1.0) -> np.ndarray:
        """
        数据归一化
        
        Args:
            data: 输入数据
            target_min: 目标最小值
            target_max: 目标最大值
            
        Returns:
            normalized_data: 归一化后的数据
        """
        data_min = np.min(data)
        data_max = np.max(data)
        
        if data_max == data_min:
            return np.full_like(data, target_min)
        
        normalized_data = target_min + (data - data_min) * (target_max - target_min) / (data_max - data_min)
        return normalized_data
    
    @staticmethod
    def standardize(data: np.ndarray) -> np.ndarray:
        """
        数据标准化（零均值，单位方差）
        
        Args:
            data: 输入数据
            
        Returns:
            standardized_data: 标准化后的数据
        """
        mean = np.mean(data)
        std = np.std(data)
        
        if std == 0:
            return np.zeros_like(data)
        
        standardized_data = (data - mean) / std
        return standardized_data
    
    @staticmethod
    def detrend(data: np.ndarray, order: int = 1) -> np.ndarray:
        """
        去除数据趋势
        
        Args:
            data: 输入数据
            order: 多项式阶数
            
        Returns:
            detrended_data: 去除趋势后的数据
        """
        from scipy.signal import detrend
        return detrend(data, type='poly', bp=0, order=order)
    
    @staticmethod
    def interpolate(x: np.ndarray, y: np.ndarray, new_x: np.ndarray, 
                   method: InterpolationMethod = InterpolationMethod.LINEAR) -> np.ndarray:
        """
        数据插值
        
        Args:
            x: 原始X数据
            y: 原始Y数据
            new_x: 新的X数据
            method: 插值方法
            
        Returns:
            new_y: 插值后的Y数据
        """
        from scipy.interpolate import interp1d
        
        if method == InterpolationMethod.LINEAR:
            interp_func = interp1d(x, y, kind='linear')
        elif method == InterpolationMethod.NEAREST:
            interp_func = interp1d(x, y, kind='nearest')
        elif method == InterpolationMethod.CUBIC:
            interp_func = interp1d(x, y, kind='cubic')
        elif method == InterpolationMethod.SPLINE:
            from scipy.interpolate import UnivariateSpline
            interp_func = UnivariateSpline(x, y, s=0)
        elif method == InterpolationMethod.POLYNOMIAL:
            # 使用多项式拟合
            coeffs = np.polyfit(x, y, deg=min(order, len(x)-1))
            interp_func = np.poly1d(coeffs)
        else:
            raise ValueError(f"不支持的插值方法: {method}")
        
        return interp_func(new_x)
    
    @staticmethod
    def resample(x: np.ndarray, y: np.ndarray, num_points: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        数据重采样
        
        Args:
            x: 原始X数据
            y: 原始Y数据
            num_points: 新的采样点数
            
        Returns:
            new_x, new_y: 重采样后的X和Y数据
        """
        new_x = np.linspace(x.min(), x.max(), num_points)
        new_y = DataProcessor.interpolate(x, y, new_x)
        return new_x, new_y
    
    @staticmethod
    def calculate_statistics(data: np.ndarray) -> Dict[str, float]:
        """
        计算数据统计信息
        
        Args:
            data: 输入数据
            
        Returns:
            stats: 统计信息字典
        """
        stats = {
            "mean": np.mean(data),
            "median": np.median(data),
            "std": np.std(data),
            "var": np.var(data),
            "min": np.min(data),
            "max": np.max(data),
            "range": np.max(data) - np.min(data),
            "skew": np.mean((data - np.mean(data))**3) / (np.std(data)**3),
            "kurtosis": np.mean((data - np.mean(data))**4) / (np.std(data)**4) - 3,
            "count": len(data)
        }
        
        return stats
    
    @staticmethod
    def correlation(data1: np.ndarray, data2: np.ndarray) -> float:
        """
        计算两个数据序列的相关系数
        
        Args:
            data1: 第一个数据序列
            data2: 第二个数据序列
            
        Returns:
            corr: 相关系数
        """
        if len(data1) != len(data2):
            raise ValueError(f"两个数据序列长度必须相等，当前data1={len(data1)}，data2={len(data2)}")
        
        return np.corrcoef(data1, data2)[0, 1]
    
    @staticmethod
    def cross_correlation(data1: np.ndarray, data2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算两个数据序列的互相关
        
        Args:
            data1: 第一个数据序列
            data2: 第二个数据序列
            
        Returns:
            lags, corr: 延迟数组和互相关系数数组
        """
        corr = np.correlate(data1, data2, mode='full')
        lags = np.arange(-len(data2) + 1, len(data1))
        return lags, corr
    
    @staticmethod
    def align_data(data1: DataSeries, data2: DataSeries, 
                  method: InterpolationMethod = InterpolationMethod.LINEAR) -> Tuple[DataSeries, DataSeries]:
        """
        对齐两个数据序列
        
        Args:
            data1: 第一个数据序列
            data2: 第二个数据序列
            method: 插值方法
            
        Returns:
            aligned_data1, aligned_data2: 对齐后的两个数据序列
        """
        # 计算公共X范围
        min_x = max(data1.x.min(), data2.x.min())
        max_x = min(data1.x.max(), data2.x.max())
        
        # 生成公共X轴
        num_points = min(len(data1), len(data2))
        common_x = np.linspace(min_x, max_x, num_points)
        
        # 插值两个数据序列到公共X轴
        aligned_data1 = data1.interpolate(common_x, method)
        aligned_data2 = data2.interpolate(common_x, method)
        
        return aligned_data1, aligned_data2

class DataVisualizer:
    """数据可视化类"""
    
    @staticmethod
    def plot_data_series(data_series: List[DataSeries] | DataSeries, 
                        title: str = "Data Plot", 
                        figsize: Tuple[int, int] = (10, 6), 
                        grid: bool = True, 
                        legend: bool = True, 
                        save_path: Optional[str] = None, 
                        show: bool = True):
        """
        绘制数据序列
        
        Args:
            data_series: 数据序列或数据序列列表
            title: 图表标题
            figsize: 图表大小
            grid: 是否显示网格
            legend: 是否显示图例
            save_path: 保存路径，如果为None则不保存
            show: 是否显示图表
        """
        if isinstance(data_series, DataSeries):
            data_series = [data_series]
        
        # 创建图表
        fig, ax = plt.subplots(figsize=figsize)
        
        # 绘制每个数据序列
        for ds in data_series:
            ax.plot(ds.x, ds.y, label=ds.name)
        
        # 设置图表属性
        ax.set_title(title)
        ax.set_xlabel(f"{data_series[0].x_label} [{data_series[0].units['x']}]")
        ax.set_ylabel(f"{data_series[0].y_label} [{data_series[0].units['y']}]")
        
        if grid:
            ax.grid(True, alpha=0.3)
        
        if legend and len(data_series) > 1:
            ax.legend()
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"成功保存图表到文件: {save_path}")
        
        # 显示图表
        if show:
            plt.show()
        
        return fig, ax
    
    @staticmethod
    def plot_histogram(data: np.ndarray, bins: int = 50, 
                      title: str = "Histogram", 
                      x_label: str = "Value", 
                      y_label: str = "Frequency", 
                      figsize: Tuple[int, int] = (10, 6), 
                      grid: bool = True, 
                      save_path: Optional[str] = None, 
                      show: bool = True):
        """
        绘制直方图
        
        Args:
            data: 输入数据
            bins: 直方图 bins 数量
            title: 图表标题
            x_label: X轴标签
            y_label: Y轴标签
            figsize: 图表大小
            grid: 是否显示网格
            save_path: 保存路径，如果为None则不保存
            show: 是否显示图表
        """
        # 创建图表
        fig, ax = plt.subplots(figsize=figsize)
        
        # 绘制直方图
        ax.hist(data, bins=bins, alpha=0.7, color='blue', edgecolor='black')
        
        # 设置图表属性
        ax.set_title(title)
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        
        if grid:
            ax.grid(True, alpha=0.3)
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"成功保存直方图到文件: {save_path}")
        
        # 显示图表
        if show:
            plt.show()
        
        return fig, ax
    
    @staticmethod
    def plot_scatter(data_series: List[DataSeries] | DataSeries, 
                    title: str = "Scatter Plot", 
                    figsize: Tuple[int, int] = (10, 6), 
                    grid: bool = True, 
                    legend: bool = True, 
                    save_path: Optional[str] = None, 
                    show: bool = True):
        """
        绘制散点图
        
        Args:
            data_series: 数据序列或数据序列列表
            title: 图表标题
            figsize: 图表大小
            grid: 是否显示网格
            legend: 是否显示图例
            save_path: 保存路径，如果为None则不保存
            show: 是否显示图表
        """
        if isinstance(data_series, DataSeries):
            data_series = [data_series]
        
        # 创建图表
        fig, ax = plt.subplots(figsize=figsize)
        
        # 绘制每个数据序列
        for ds in data_series:
            ax.scatter(ds.x, ds.y, label=ds.name, alpha=0.7, s=50)
        
        # 设置图表属性
        ax.set_title(title)
        ax.set_xlabel(f"{data_series[0].x_label} [{data_series[0].units['x']}]")
        ax.set_ylabel(f"{data_series[0].y_label} [{data_series[0].units['y']}]")
        
        if grid:
            ax.grid(True, alpha=0.3)
        
        if legend and len(data_series) > 1:
            ax.legend()
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"成功保存散点图到文件: {save_path}")
        
        # 显示图表
        if show:
            plt.show()
        
        return fig, ax
    
    @staticmethod
    def plot_fft(data_series: DataSeries, 
                n_fft: int = 1024, 
                title: str = "FFT Plot", 
                figsize: Tuple[int, int] = (10, 6), 
                grid: bool = True, 
                save_path: Optional[str] = None, 
                show: bool = True):
        """
        绘制FFT频谱
        
        Args:
            data_series: 数据序列
            n_fft: FFT点数
            title: 图表标题
            figsize: 图表大小
            grid: 是否显示网格
            save_path: 保存路径，如果为None则不保存
            show: 是否显示图表
        """
        # 计算FFT
        from src.utils.signal_processing import FFTAnalyzer, TimeDomainSignal
        
        # 创建时域信号对象
        time_signal = TimeDomainSignal(
            time=data_series.x,
            amplitude=data_series.y,
            sample_rate=1.0 / (data_series.x[1] - data_series.x[0])
        )
        
        # 计算FFT
        fft_analyzer = FFTAnalyzer()
        fft_result = fft_analyzer.compute_fft(time_signal, n_fft=n_fft)
        
        # 创建图表
        fig, ax = plt.subplots(figsize=figsize)
        
        # 绘制幅度谱
        ax.semilogx(fft_result.frequencies, 20 * np.log10(fft_result.magnitude), color='blue')
        
        # 设置图表属性
        ax.set_title(title)
        ax.set_xlabel(f"Frequency [Hz]")
        ax.set_ylabel(f"Magnitude [dB]")
        
        if grid:
            ax.grid(True, alpha=0.3, which='both', axis='both')
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"成功保存FFT图到文件: {save_path}")
        
        # 显示图表
        if show:
            plt.show()
        
        return fig, ax

# 示例用法
if __name__ == "__main__":
    print("数据处理工具示例")
    
    # 生成测试数据
    x = np.linspace(0, 10, 1000)
    y1 = np.sin(x) + 0.1 * np.random.randn(len(x))
    y2 = np.cos(x) + 0.1 * np.random.randn(len(x))
    
    # 创建数据序列
    ds1 = DataSeries(
        name="Sine Wave",
        x=x,
        y=y1,
        x_label="Time",
        y_label="Amplitude",
        description="带噪声的正弦波",
        units={"x": "s", "y": "V"},
        metadata={"frequency": 1.0, "amplitude": 1.0, "noise_level": 0.1}
    )
    
    ds2 = DataSeries(
        name="Cosine Wave",
        x=x,
        y=y2,
        x_label="Time",
        y_label="Amplitude",
        description="带噪声的余弦波",
        units={"x": "s", "y": "V"},
        metadata={"frequency": 1.0, "amplitude": 1.0, "noise_level": 0.1}
    )
    
    print(f"创建的数据序列1：{ds1.name}")
    print(f"数据长度：{len(ds1)}")
    print(f"X范围：{ds1.x.min():.2f} 到 {ds1.x.max():.2f} {ds1.units['x']}")
    print(f"Y范围：{ds1.y.min():.2f} 到 {ds1.y.max():.2f} {ds1.units['y']}")
    print(f"元数据：{ds1.metadata}")
    
    # 数据处理示例
    processor = DataProcessor()
    filtered_y1 = processor.moving_average(ds1.y, window_size=10)
    normalized_y1 = processor.normalize(ds1.y)
    standardized_y1 = processor.standardize(ds1.y)
    
    print(f"\n数据处理结果：")
    print(f"原始数据均值：{np.mean(ds1.y):.4f}")
    print(f"移动平均后均值：{np.mean(filtered_y1):.4f}")
    print(f"归一化后均值：{np.mean(normalized_y1):.4f}")
    print(f"标准化后均值：{np.mean(standardized_y1):.4f}")
    print(f"标准化后方差：{np.var(standardized_y1):.4f}")
    
    # 计算统计信息
    stats = processor.calculate_statistics(ds1.y)
    print(f"\n统计信息：")
    for key, value in stats.items():
        print(f"{key}: {value:.4f}")
    
    # 计算相关系数
    corr = processor.correlation(ds1.y, ds2.y)
    print(f"\n两个数据序列的相关系数：{corr:.4f}")
    
    # 数据可视化示例
    print("\n数据可视化示例：")
    print("将绘制数据序列、直方图和FFT图")
    
    # 保存数据序列到文件
    writer = DataWriter()
    writer.save_data_series([ds1, ds2], "test_data.csv", format=FileFormat.CSV)
    writer.save_data_series([ds1, ds2], "test_data.json", format=FileFormat.JSON)
    
    # 从文件加载数据序列
    loader = DataLoader()
    loaded_series = loader.load_data_series("test_data.csv")
    print(f"\n从CSV文件加载的数据序列数量：{len(loaded_series)}")
    print(f"第一个加载的数据序列名称：{loaded_series[0].name}")
    print(f"第一个加载的数据序列长度：{len(loaded_series[0])}")
    
    # 清理测试文件
    import os
    os.remove("test_data.csv")
    os.remove("test_data.json")
    print("\n测试文件已清理")
    
    print("\n数据处理工具示例结束")
