# Source and dependency notices

The unchanged vendor/linear_di.py comes from Maini and colleagues’ [llm_dataset_inference](https://github.com/pratyushmaini/llm_dataset_inference), commit 6f25d41f133c94b1272341f11224ae6f628c7b5e. Its MIT license is retained in vendor/LICENSE. Only two NumPy function definitions and one isolated call statement execute; importing the original model-training module is deliberately avoided.

The paper is Maini, Jia, Papernot and Dziedzic, *LLM Dataset Inference: Did you train on my dataset?*, NeurIPS 2024. Paper figures and full text are not redistributed here. See READING.md for the selected version and reading scope.

NumPy 2.4.4 is installed through its official package, not redistributed as source or a browser bundle. Its package retains its BSD license and bundled third-party notices. The application has no third-party runtime JavaScript, font or analytics dependency.
