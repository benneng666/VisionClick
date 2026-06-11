import rapidocr_onnxruntime
import os
pkg_dir = os.path.dirname(os.path.abspath(rapidocr_onnxruntime.__file__))
print(f"RapidOCR 包目录: {pkg_dir}")
print("\n目录内容:")
for item in os.listdir(pkg_dir):
    print(f"  {item}")

# 检查 config.yaml 是否存在
config_path = os.path.join(pkg_dir, 'config.yaml')
print(f"\nconfig.yaml 存在: {os.path.isfile(config_path)}")

# 列出 models 目录
models_dir = os.path.join(pkg_dir, 'models')
if os.path.isdir(models_dir):
    print(f"\nmodels 目录内容:")
    for item in os.listdir(models_dir):
        item_path = os.path.join(models_dir, item)
        if os.path.isfile(item_path):
            size = os.path.getsize(item_path) / 1024 / 1024
            print(f"  {item} ({size:.1f} MB)")