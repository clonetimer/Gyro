"""
数学工具
=========

实现激光陀螺仿真所需的数学工具函数和类，包括矩阵运算、优化算法、特殊函数等。
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CoordinateSystem(Enum):
    """坐标系枚举"""
    CARTESIAN = "cartesian"      # 笛卡尔坐标系
    POLAR = "polar"              # 极坐标系
    SPHERICAL = "spherical"      # 球坐标系
    CYLINDRICAL = "cylindrical"  # 柱坐标系
    OTHER = "other"              # 其他坐标系

class RotationOrder(Enum):
    """旋转顺序枚举"""
    XYZ = "xyz"                  # X-Y-Z 旋转
    XZY = "xzy"                  # X-Z-Y 旋转
    YXZ = "yxz"                  # Y-X-Z 旋转
    YZX = "yzx"                  # Y-Z-X 旋转
    ZXY = "zxy"                  # Z-X-Y 旋转
    ZYX = "zyx"                  # Z-Y-X 旋转（常用欧拉角）

@dataclass
class Matrix3x3:
    """3x3矩阵数据类"""
    data: np.ndarray  # 3x3矩阵数据
    
    def __post_init__(self):
        """初始化后检查矩阵大小"""
        if self.data.shape != (3, 3):
            raise ValueError(f"矩阵大小必须是3x3，当前是{self.data.shape}")
    
    def __matmul__(self, other: Any) -> Any:
        """矩阵乘法"""
        if isinstance(other, Matrix3x3):
            return Matrix3x3(self.data @ other.data)
        elif isinstance(other, Vector3):
            return Vector3(self.data @ other.data)
        elif isinstance(other, np.ndarray):
            return Matrix3x3(self.data @ other)
        else:
            raise TypeError(f"不支持的矩阵乘法类型: {type(other)}")
    
    def transpose(self) -> 'Matrix3x3':
        """矩阵转置"""
        return Matrix3x3(self.data.T)
    
    def inverse(self) -> 'Matrix3x3':
        """矩阵求逆"""
        return Matrix3x3(np.linalg.inv(self.data))
    
    def determinant(self) -> float:
        """矩阵行列式"""
        return np.linalg.det(self.data)
    
    def trace(self) -> float:
        """矩阵迹"""
        return np.trace(self.data)
    
    @classmethod
    def identity(cls) -> 'Matrix3x3':
        """创建单位矩阵"""
        return cls(np.eye(3))
    
    @classmethod
    def zero(cls) -> 'Matrix3x3':
        """创建零矩阵"""
        return cls(np.zeros((3, 3)))

@dataclass
class Vector3:
    """三维向量数据类"""
    data: np.ndarray  # 三维向量数据
    
    def __post_init__(self):
        """初始化后检查向量大小"""
        if self.data.shape != (3,):
            raise ValueError(f"向量大小必须是3，当前是{self.data.shape}")
    
    def __add__(self, other: 'Vector3') -> 'Vector3':
        """向量加法"""
        return Vector3(self.data + other.data)
    
    def __sub__(self, other: 'Vector3') -> 'Vector3':
        """向量减法"""
        return Vector3(self.data - other.data)
    
    def __mul__(self, scalar: float) -> 'Vector3':
        """向量数乘"""
        return Vector3(self.data * scalar)
    
    def __rmul__(self, scalar: float) -> 'Vector3':
        """向量数乘（右乘）"""
        return self.__mul__(scalar)
    
    def __matmul__(self, other: 'Matrix3x3') -> 'Vector3':
        """向量与矩阵乘法"""
        return Vector3(self.data @ other.data)
    
    def dot(self, other: 'Vector3') -> float:
        """向量点积"""
        return np.dot(self.data, other.data)
    
    def cross(self, other: 'Vector3') -> 'Vector3':
        """向量叉积"""
        return Vector3(np.cross(self.data, other.data))
    
    def magnitude(self) -> float:
        """向量模长"""
        return np.linalg.norm(self.data)
    
    def normalize(self) -> 'Vector3':
        """向量归一化"""
        mag = self.magnitude()
        if mag == 0:
            raise ValueError("零向量无法归一化")
        return Vector3(self.data / mag)
    
    def angle_between(self, other: 'Vector3') -> float:
        """计算两向量之间的夹角（弧度）"""
        dot_product = self.dot(other)
        mag_product = self.magnitude() * other.magnitude()
        if mag_product == 0:
            raise ValueError("零向量无法计算夹角")
        # 防止数值误差导致acos参数超出[-1, 1]范围
        cos_theta = np.clip(dot_product / mag_product, -1.0, 1.0)
        return np.arccos(cos_theta)
    
    @classmethod
    def zero(cls) -> 'Vector3':
        """创建零向量"""
        return cls(np.zeros(3))
    
    @classmethod
    def x_axis(cls) -> 'Vector3':
        """创建X轴单位向量"""
        return cls(np.array([1.0, 0.0, 0.0]))
    
    @classmethod
    def y_axis(cls) -> 'Vector3':
        """创建Y轴单位向量"""
        return cls(np.array([0.0, 1.0, 0.0]))
    
    @classmethod
    def z_axis(cls) -> 'Vector3':
        """创建Z轴单位向量"""
        return cls(np.array([0.0, 0.0, 1.0]))

def rotation_matrix_x(theta: float) -> Matrix3x3:
    """
    绕X轴旋转的旋转矩阵
    
    Args:
        theta: 旋转角度（弧度）
        
    Returns:
        rotation_matrix: 3x3旋转矩阵
    """
    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    
    return Matrix3x3(np.array([
        [1.0, 0.0, 0.0],
        [0.0, cos_theta, -sin_theta],
        [0.0, sin_theta, cos_theta]
    ]))

def rotation_matrix_y(theta: float) -> Matrix3x3:
    """
    绕Y轴旋转的旋转矩阵
    
    Args:
        theta: 旋转角度（弧度）
        
    Returns:
        rotation_matrix: 3x3旋转矩阵
    """
    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    
    return Matrix3x3(np.array([
        [cos_theta, 0.0, sin_theta],
        [0.0, 1.0, 0.0],
        [-sin_theta, 0.0, cos_theta]
    ]))

def rotation_matrix_z(theta: float) -> Matrix3x3:
    """
    绕Z轴旋转的旋转矩阵
    
    Args:
        theta: 旋转角度（弧度）
        
    Returns:
        rotation_matrix: 3x3旋转矩阵
    """
    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    
    return Matrix3x3(np.array([
        [cos_theta, -sin_theta, 0.0],
        [sin_theta, cos_theta, 0.0],
        [0.0, 0.0, 1.0]
    ]))

def euler_to_rotation_matrix(roll: float, pitch: float, yaw: float, order: RotationOrder = RotationOrder.ZYX) -> Matrix3x3:
    """
    将欧拉角转换为旋转矩阵
    
    Args:
        roll: 滚动角（绕X轴旋转，弧度）
        pitch: 俯仰角（绕Y轴旋转，弧度）
        yaw: 偏航角（绕Z轴旋转，弧度）
        order: 旋转顺序
        
    Returns:
        rotation_matrix: 3x3旋转矩阵
    """
    # 创建各轴的旋转矩阵
    Rx = rotation_matrix_x(roll)
    Ry = rotation_matrix_y(pitch)
    Rz = rotation_matrix_z(yaw)
    
    # 根据旋转顺序组合旋转矩阵
    if order == RotationOrder.XYZ:
        return Rx @ Ry @ Rz
    elif order == RotationOrder.XZY:
        return Rx @ Rz @ Ry
    elif order == RotationOrder.YXZ:
        return Ry @ Rx @ Rz
    elif order == RotationOrder.YZX:
        return Ry @ Rz @ Rx
    elif order == RotationOrder.ZXY:
        return Rz @ Rx @ Ry
    elif order == RotationOrder.ZYX:
        return Rz @ Ry @ Rx
    else:
        raise ValueError(f"不支持的旋转顺序: {order}")

def rotation_matrix_to_euler(rotation_matrix: Matrix3x3, order: RotationOrder = RotationOrder.ZYX) -> Tuple[float, float, float]:
    """
    将旋转矩阵转换为欧拉角
    
    Args:
        rotation_matrix: 3x3旋转矩阵
        order: 旋转顺序
        
    Returns:
        roll, pitch, yaw: 欧拉角（弧度）
    """
    # 提取旋转矩阵元素
    r = rotation_matrix.data
    
    if order == RotationOrder.ZYX:
        # Z-Y-X 旋转顺序
        # 计算yaw（绕Z轴）
        if np.abs(r[0, 0]) > np.abs(r[1, 0]):
            yaw = np.arctan2(r[1, 0], r[0, 0])
        else:
            yaw = np.arctan2(-r[0, 1], r[1, 1])
        
        # 计算pitch（绕Y轴）
        sin_pitch = -r[2, 0]
        # 防止数值误差导致sin_pitch超出[-1, 1]范围
        sin_pitch = np.clip(sin_pitch, -1.0, 1.0)
        pitch = np.arcsin(sin_pitch)
        
        # 计算roll（绕X轴）
        cos_pitch = np.cos(pitch)
        if np.abs(cos_pitch) > 1e-6:
            roll = np.arctan2(r[2, 1], r[2, 2])
        else:
            # 当pitch接近±90度时，roll无法唯一确定，设为0
            roll = 0.0
        
        return roll, pitch, yaw
    
    # 其他旋转顺序的实现可以根据需要添加
    raise NotImplementedError(f"旋转矩阵到欧拉角的转换暂不支持该旋转顺序: {order}")

def quaternion_to_rotation_matrix(w: float, x: float, y: float, z: float) -> Matrix3x3:
    """
    将四元数转换为旋转矩阵
    
    Args:
        w: 四元数实部
        x: 四元数x分量
        y: 四元数y分量
        z: 四元数z分量
        
    Returns:
        rotation_matrix: 3x3旋转矩阵
    """
    # 归一化四元数
    norm = np.sqrt(w**2 + x**2 + y**2 + z**2)
    if norm == 0:
        raise ValueError("零四元数无法转换为旋转矩阵")
    
    w /= norm
    x /= norm
    y /= norm
    z /= norm
    
    # 计算旋转矩阵元素
    r11 = 1 - 2*y**2 - 2*z**2
    r12 = 2*x*y - 2*w*z
    r13 = 2*x*z + 2*w*y
    
    r21 = 2*x*y + 2*w*z
    r22 = 1 - 2*x**2 - 2*z**2
    r23 = 2*y*z - 2*w*x
    
    r31 = 2*x*z - 2*w*y
    r32 = 2*y*z + 2*w*x
    r33 = 1 - 2*x**2 - 2*y**2
    
    return Matrix3x3(np.array([
        [r11, r12, r13],
        [r21, r22, r23],
        [r31, r32, r33]
    ]))

def cartesian_to_polar(x: float, y: float) -> Tuple[float, float]:
    """
    笛卡尔坐标系到极坐标系转换
    
    Args:
        x: X坐标
        y: Y坐标
        
    Returns:
        r, theta: 极径和极角（弧度）
    """
    r = np.sqrt(x**2 + y**2)
    theta = np.arctan2(y, x)
    return r, theta

def polar_to_cartesian(r: float, theta: float) -> Tuple[float, float]:
    """
    极坐标系到笛卡尔坐标系转换
    
    Args:
        r: 极径
        theta: 极角（弧度）
        
    Returns:
        x, y: X和Y坐标
    """
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    return x, y

def cartesian_to_spherical(x: float, y: float, z: float) -> Tuple[float, float, float]:
    """
    笛卡尔坐标系到球坐标系转换
    
    Args:
        x: X坐标
        y: Y坐标
        z: Z坐标
        
    Returns:
        r, theta, phi: 球径、极角和方位角（弧度）
    """
    r = np.sqrt(x**2 + y**2 + z**2)
    theta = np.arctan2(np.sqrt(x**2 + y**2), z)  # 极角（0到π）
    phi = np.arctan2(y, x)  # 方位角（-π到π）
    return r, theta, phi

def spherical_to_cartesian(r: float, theta: float, phi: float) -> Tuple[float, float, float]:
    """
    球坐标系到笛卡尔坐标系转换
    
    Args:
        r: 球径
        theta: 极角（弧度，0到π）
        phi: 方位角（弧度，-π到π）
        
    Returns:
        x, y, z: X、Y和Z坐标
    """
    x = r * np.sin(theta) * np.cos(phi)
    y = r * np.sin(theta) * np.sin(phi)
    z = r * np.cos(theta)
    return x, y, z

def gaussian(x: np.ndarray, mu: float = 0.0, sigma: float = 1.0) -> np.ndarray:
    """
    高斯函数
    
    Args:
        x: 输入变量
        mu: 均值
        sigma: 标准差
        
    Returns:
        y: 高斯函数值
    """
    return (1.0 / (sigma * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - mu) / sigma)**2)

def sinc(x: np.ndarray) -> np.ndarray:
    """
    sinc函数（sin(x)/x）
    
    Args:
        x: 输入变量（弧度）
        
    Returns:
        y: sinc函数值
    """
    # 处理x=0的情况，避免除零错误
    return np.where(x == 0, 1.0, np.sin(x) / x)

def bessel_j0(x: np.ndarray) -> np.ndarray:
    """
    零阶第一类贝塞尔函数
    
    Args:
        x: 输入变量
        
    Returns:
        y: 贝塞尔函数值
    """
    return np.sin(x) / x

def bessel_j1(x: np.ndarray) -> np.ndarray:
    """
    一阶第一类贝塞尔函数
    
    Args:
        x: 输入变量
        
    Returns:
        y: 贝塞尔函数值
    """
    return np.sin(x) / x**2 - np.cos(x) / x

def least_squares_fit(x: np.ndarray, y: np.ndarray, degree: int = 1) -> Tuple[np.ndarray, float]:
    """
    最小二乘法拟合
    
    Args:
        x: 自变量数据
        y: 因变量数据
        degree: 多项式次数
        
    Returns:
        coefficients: 拟合系数（从低次到高次）
        r_squared: 决定系数R²
    """
    # 使用numpy的polyfit进行最小二乘法拟合
    coefficients = np.polyfit(x, y, degree)
    
    # 计算拟合值
    y_fit = np.polyval(coefficients, x)
    
    # 计算决定系数R²
    ss_res = np.sum((y - y_fit)**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r_squared = 1 - (ss_res / ss_tot)
    
    return coefficients, r_squared

def linear_interpolation(x: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """
    线性插值
    
    Args:
        x: 要插值的点
        x1, y1: 第一个已知点
        x2, y2: 第二个已知点
        
    Returns:
        y: 插值结果
    """
    if x1 == x2:
        return y1
    return y1 + (x - x1) * (y2 - y1) / (x2 - x1)

def bilinear_interpolation(x: float, y: float, x1: float, y1: float, x2: float, y2: float, z11: float, z12: float, z21: float, z22: float) -> float:
    """
    双线性插值
    
    Args:
        x, y: 要插值的点
        x1, y1, x2, y2: 已知点的坐标（形成矩形）
        z11, z12, z21, z22: 四个已知点的值
        
    Returns:
        z: 插值结果
    """
    # 在x方向上插值
    z1 = linear_interpolation(x, x1, z11, x2, z21)
    z2 = linear_interpolation(x, x1, z12, x2, z22)
    
    # 在y方向上插值
    z = linear_interpolation(y, y1, z1, y2, z2)
    
    return z

def newton_raphson(f: callable, df: callable, x0: float, tol: float = 1e-6, max_iter: int = 100) -> float:
    """
    牛顿-拉夫森法求解方程f(x)=0
    
    Args:
        f: 目标函数
        df: 目标函数的导数
        x0: 初始猜测值
        tol: 收敛 tolerance
        max_iter: 最大迭代次数
        
    Returns:
        x: 方程的根
    """
    x = x0
    
    for i in range(max_iter):
        fx = f(x)
        dfx = df(x)
        
        if dfx == 0:
            raise ValueError("导数为零，牛顿-拉夫森法无法收敛")
        
        # 计算下一个迭代点
        x_new = x - fx / dfx
        
        # 检查收敛性
        if np.abs(x_new - x) < tol:
            return x_new
        
        x = x_new
    
    raise ValueError(f"牛顿-拉夫森法在{max_iter}次迭代后未收敛")

def golden_section_search(f: callable, a: float, b: float, tol: float = 1e-6, max_iter: int = 100) -> Tuple[float, float]:
    """
    黄金分割法寻找单峰函数的最小值
    
    Args:
        f: 目标函数（单峰函数）
        a: 搜索区间左端点
        b: 搜索区间右端点
        tol: 收敛 tolerance
        max_iter: 最大迭代次数
        
    Returns:
        x_min, f_min: 最小值点和最小值
    """
    # 黄金分割比例
    phi = (1 + np.sqrt(5)) / 2
    
    # 初始化
    c = b - (b - a) / phi
    d = a + (b - a) / phi
    fc = f(c)
    fd = f(d)
    
    for i in range(max_iter):
        if np.abs(b - a) < tol:
            x_min = (a + b) / 2
            return x_min, f(x_min)
        
        if fc < fd:
            b = d
            d = c
            fd = fc
            c = b - (b - a) / phi
            fc = f(c)
        else:
            a = c
            c = d
            fc = fd
            d = a + (b - a) / phi
            fd = f(d)
    
    x_min = (a + b) / 2
    return x_min, f(x_min)

def numerical_derivative(f: callable, x: float, h: float = 1e-6) -> float:
    """
    数值微分（中心差分法）
    
    Args:
        f: 目标函数
        x: 求导点
        h: 步长
        
    Returns:
        df_dx: 导数近似值
    """
    return (f(x + h) - f(x - h)) / (2 * h)

def numerical_integral(f: callable, a: float, b: float, n: int = 1000) -> float:
    """
    数值积分（梯形法则）
    
    Args:
        f: 被积函数
        a: 积分下限
        b: 积分上限
        n: 梯形数量
        
    Returns:
        integral: 积分近似值
    """
    # 计算步长
    h = (b - a) / n
    
    # 计算梯形面积之和
    integral = 0.5 * (f(a) + f(b))
    for i in range(1, n):
        x = a + i * h
        integral += f(x)
    integral *= h
    
    return integral

def matrix_condition_number(matrix: np.ndarray) -> float:
    """
    计算矩阵的条件数
    
    Args:
        matrix: 输入矩阵
        
    Returns:
        cond_num: 条件数
    """
    return np.linalg.cond(matrix)

def eigenvalue_decomposition(matrix: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    矩阵特征值分解
    
    Args:
        matrix: 输入矩阵
        
    Returns:
        eigenvalues: 特征值数组
        eigenvectors: 特征向量矩阵（每列是一个特征向量）
    """
    eigenvalues, eigenvectors = np.linalg.eig(matrix)
    return eigenvalues, eigenvectors

def singular_value_decomposition(matrix: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    矩阵奇异值分解
    
    Args:
        matrix: 输入矩阵
        
    Returns:
        u, s, vt: 奇异值分解结果
    """
    return np.linalg.svd(matrix)

def complex_to_db(complex_val: np.ndarray) -> np.ndarray:
    """
    将复数转换为分贝（dB）
    
    Args:
        complex_val: 复数数组
        
    Returns:
        db: 分贝值数组
    """
    return 20 * np.log10(np.abs(complex_val))

def db_to_complex(db: np.ndarray, phase: np.ndarray = None) -> np.ndarray:
    """
    将分贝（dB）转换为复数
    
    Args:
        db: 分贝值数组
        phase: 相位数组（弧度），如果为None则假设相位为0
        
    Returns:
        complex_val: 复数数组
    """
    magnitude = 10 ** (db / 20)
    if phase is None:
        phase = np.zeros_like(db)
    return magnitude * np.exp(1j * phase)

def wrap_angle(angle: float) -> float:
    """
    将角度包装到[-π, π]范围
    
    Args:
        angle: 输入角度（弧度）
        
    Returns:
        wrapped_angle: 包装后的角度（弧度，范围[-π, π]）
    """
    return (angle + np.pi) % (2 * np.pi) - np.pi

def angle_difference(angle1: float, angle2: float) -> float:
    """
    计算两个角度之间的最小差值
    
    Args:
        angle1, angle2: 输入角度（弧度）
        
    Returns:
        diff: 角度差值（弧度，范围[-π, π]）
    """
    return wrap_angle(angle1 - angle2)

def mean_squared_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    计算均方误差（MSE）
    
    Args:
        y_true: 真实值数组
        y_pred: 预测值数组
        
    Returns:
        mse: 均方误差
    """
    return np.mean((y_true - y_pred)**2)

def root_mean_squared_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    计算均方根误差（RMSE）
    
    Args:
        y_true: 真实值数组
        y_pred: 预测值数组
        
    Returns:
        rmse: 均方根误差
    """
    return np.sqrt(mean_squared_error(y_true, y_pred))

def mean_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    计算平均绝对误差（MAE）
    
    Args:
        y_true: 真实值数组
        y_pred: 预测值数组
        
    Returns:
        mae: 平均绝对误差
    """
    return np.mean(np.abs(y_true - y_pred))

def covariance(x: np.ndarray, y: np.ndarray) -> float:
    """
    计算两个数组的协方差
    
    Args:
        x, y: 输入数组
        
    Returns:
        cov: 协方差
    """
    n = len(x)
    if n != len(y):
        raise ValueError("输入数组长度必须相等")
    
    mean_x = np.mean(x)
    mean_y = np.mean(y)
    
    return np.sum((x - mean_x) * (y - mean_y)) / (n - 1)

def correlation(x: np.ndarray, y: np.ndarray) -> float:
    """
    计算两个数组的相关系数
    
    Args:
        x, y: 输入数组
        
    Returns:
        corr: 相关系数（范围[-1, 1]）
    """
    cov = covariance(x, y)
    std_x = np.std(x, ddof=1)
    std_y = np.std(y, ddof=1)
    
    if std_x == 0 or std_y == 0:
        return 0.0
    
    return cov / (std_x * std_y)

# 示例用法
if __name__ == "__main__":
    print("数学工具示例")
    
    # 测试向量操作
    v1 = Vector3(np.array([1.0, 2.0, 3.0]))
    v2 = Vector3(np.array([4.0, 5.0, 6.0]))
    print(f"向量v1: {v1.data}")
    print(f"向量v2: {v2.data}")
    print(f"v1 + v2: {(v1 + v2).data}")
    print(f"v1 · v2: {v1.dot(v2)}")
    print(f"v1 × v2: {v1.cross(v2).data}")
    print(f"v1的模长: {v1.magnitude()}")
    print(f"v1归一化: {v1.normalize().data}")
    
    # 测试旋转矩阵
    rotation_mat = euler_to_rotation_matrix(np.pi/4, np.pi/6, np.pi/3)
    print(f"\n旋转矩阵（roll=π/4, pitch=π/6, yaw=π/3）:")
    print(rotation_mat.data)
    
    # 测试欧拉角转换
    roll, pitch, yaw = rotation_matrix_to_euler(rotation_mat)
    print(f"\n旋转矩阵转换为欧拉角:")
    print(f"roll: {roll:.4f}, pitch: {pitch:.4f}, yaw: {yaw:.4f}")
    
    # 测试数学函数
    x = np.linspace(-5, 5, 100)
    gaussian_y = gaussian(x, mu=0, sigma=1)
    sinc_y = sinc(x)
    print(f"\n高斯函数在x=0处的值: {gaussian(0):.4f}")
    print(f"sinc函数在x=0处的值: {sinc(0):.4f}")
    print(f"sinc函数在x=π处的值: {sinc(np.pi):.4f}")
    
    # 测试最小二乘法
    x_data = np.array([0, 1, 2, 3, 4, 5])
    y_data = np.array([0.1, 0.9, 2.2, 2.8, 4.1, 5.2])
    coeffs, r_squared = least_squares_fit(x_data, y_data, degree=1)
    print(f"\n线性拟合结果:")
    print(f"系数: {coeffs}")
    print(f"R²: {r_squared:.4f}")
    
    # 测试角度包装
    angle = 3 * np.pi  # 超过π的角度
    wrapped_angle = wrap_angle(angle)
    print(f"\n角度包装示例:")
    print(f"原始角度: {angle:.4f} rad")
    print(f"包装后角度: {wrapped_angle:.4f} rad")
    
    # 测试分贝转换
    complex_val = 1 + 1j  # 复数
    db_val = complex_to_db(complex_val)
    complex_val_reconstructed = db_to_complex(db_val)
    print(f"\n复数到分贝转换示例:")
    print(f"原始复数: {complex_val}")
    print(f"分贝值: {db_val:.4f} dB")
    print(f"重建复数: {complex_val_reconstructed}")
    
    print("\n数学工具示例结束")
