"""测试运行脚本

该脚本用于运行interface模块的测试套件，
解决相对导入问题，确保测试能够正确导入模块。
"""

import sys
import os
import unittest

# 将src目录添加到Python路径
sys.path.insert(0, os.path.abspath('src'))

# 发现并运行测试
test_loader = unittest.TestLoader()
# 使用绝对路径
test_dir = os.path.join(os.path.abspath('src'), 'interface', 'tests')
test_suite = test_loader.discover(test_dir, pattern='test_*.py')

# 运行测试
result = unittest.TextTestRunner(verbosity=2).run(test_suite)

# 退出状态码
if result.wasSuccessful():
    sys.exit(0)
else:
    sys.exit(1)