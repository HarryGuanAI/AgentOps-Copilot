# 脚本目录

本目录用于保存初始化、Demo 数据和开发辅助脚本。

- `seed_demo_data.py`：幂等写入 RAG / Workflow Demo 数据，支持 `--reset-demo` 重建演示数据。
- `verify_copilot_model_real.py`：手动验证 `diagnoser=model_real` 真实模型诊断路径，输出诊断结论、证据引用数量和建议动作状态；缺少 `MODEL_API_KEY` 时会给出明确提示并退出。
