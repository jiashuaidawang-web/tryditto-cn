# Ditto V5 / B04-C02.2 — Windows Embedding 部署证据

采集时间：2026-12-01 00:23–00:33（Asia/Shanghai）  
主机：REDACTED_HOST  
性质：只读取证。未重新部署、未改权重、未停 HTTP 服务、未停 Cloudflare 隧道、未轮换密钥。本报告和配套 JSON **不含 API Key**。

结构化数据见同目录 `WINDOWS-EMBEDDING-MODEL-IDENTITY.json`。原始附件在 `artifacts/`。

---

## 1. L1 实际模型身份

| 字段 | 实测值 | 依据 |
| --- | --- | --- |
| repositoryId | `Qwen/Qwen3-Embedding-0.6B` | 运行中的本地目录，且关键文件 SHA-256 与该仓库官方 revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` 一致。本地目录没有 git remotes / commit 指针。 |
| apiModelId | `qwen3-embedding-0.6b` | `server.py` 的 MODEL_SPECS；`/health` 与 `/v1/embeddings` 实测返回 |
| loadedModelPath | `<local>\embedding-models\Qwen3-Embedding-0.6B` | 启动日志：`[load] qwen3-embedding-0.6b from <local>\embedding-models\Qwen3-Embedding-0.6B device=cuda dtype=torch.float16` |
| resolvedRevision | **UNVERIFIED** | 目录中无 `.git`、无 refs/hash、无 ModelScope snapshot 指针；ModelScope API 只返回 `Revision=master`，没有 commit SHA。内容对照见第 4 节。 |
| 加载类 | `sentence_transformers.SentenceTransformer` | `server.py` |
| 权重文件 | 仅 `model.safetensors`（1,191,586,416 字节） | 目录列举与哈希 |
| Tokenizer 文件 | `tokenizer.json`、`tokenizer_config.json`、`merges.txt`、`vocab.json` | 目录列举与哈希 |
| config.json SHA-256 | `b5bf1f51fc45be473a54718cef92448d90a1be001bf9b9a44b8c7f10a19feaa9` | Windows 本地复算 |
| device | cuda | 启动日志与 `/health` |
| 实际加载精度 | `torch.float16` | 启动日志与 `server.py`。本地 `config.json` 里的 `torch_dtype=bfloat16` 只是文件元数据，不是本次运行时加载精度。 |
| 实测输出维度 | 1024 | 本机与公网 `/v1/embeddings` 对返回向量 `len()` |
| poolingMethod | lasttoken | 被加载的 `1_Pooling/config.json`：`pooling_mode_lasttoken=true` |
| normalizeEmbeddings | true | `encode(..., normalize_embeddings=True)`，且 `modules.json` 含 Normalize 模块 |
| maxInputTokens | 8192 | `server.py` 将 `model.max_seq_length` 设为 8192。文件中的 `model_max_length=131072` / `max_position_embeddings=32768` 不是服务端运行时上限。 |
| truncationPolicy | **UNVERIFIED**（作为命名策略）；观测到的机制是 `max_seq_length=8192` | venv 中 SentenceTransformer 6.3.0 的 `encode()` 没有 `truncate` 参数；服务也没有另传截断开关。超长输入行为未单独实测。 |
| quantization | 未观测到量化 | 加载参数只有 `torch_dtype=float16`，没有 bitsandbytes / AWQ / GPTQ / GGUF |

`modules.json` 实际模块链为 Transformer → Pooling → Normalize。

---

## 2. L2 实际模型身份

| 字段 | 实测值 | 依据 |
| --- | --- | --- |
| repositoryId | `BAAI/bge-m3` | 运行中的本地目录，且 `pytorch_model.bin`、tokenizer 及其他官方文件 SHA-256 与 Hugging Face `BAAI/bge-m3` revision `5617a9f61b028005a4858fdac845db406aefb181` 一致。本地目录没有 commit 指针。 |
| apiModelId | `bge-m3` | `server.py`；`/health` 与 `/v1/embeddings` 实测返回 |
| loadedModelPath | `<local>\embedding-models\bge-m3` | 启动日志：`[load] bge-m3 from <local>\embedding-models\bge-m3 device=cuda dtype=torch.float16` |
| resolvedRevision | **UNVERIFIED** | 与 L1 相同：本地无 revision 指针；ModelScope 只报 `master`。内容对照见第 4 节。 |
| 加载类 | `sentence_transformers.SentenceTransformer` | 与 L1 同一进程、同一加载函数 |
| 服务实际加载的权重 | `pytorch_model.bin`（2,271,145,830 字节） | SentenceTransformer Transformer 模块加载该文件 |
| 目录中有、但未进入加载模块图的权重 | `colbert_linear.pt`、`sparse_linear.pt` | 存在于磁盘，但 `modules.json` 未引用 |
| 目录中有、当前服务未加载的 ONNX | `onnx/` 整树（含约 2.27GB 的 `model.onnx_data`） | 当前加载路径不是 ONNX |
| Tokenizer 文件 | `tokenizer.json`、`tokenizer_config.json`、`sentencepiece.bpe.model`、`special_tokens_map.json` | 目录列举与哈希 |
| config.json SHA-256 | `26159e7ad065073448460117eb24b7a4572f6f4e78eadff65dc0a11c052449fa` | Windows 本地复算 |
| device / 加载精度 | cuda / `torch.float16` | 启动日志。本地 `config.json` 的 `torch_dtype=float32` 不是运行时加载精度。 |
| 实测输出维度 | 1024 | 本机与公网调用 `len(embedding)` |
| poolingMethod | cls_token | `1_Pooling/config.json`：`pooling_mode_cls_token=true` |
| normalizeEmbeddings | true | 与 L1 相同的 `encode(..., normalize_embeddings=True)` |
| maxInputTokens | 8192 | 服务端赋值 `model.max_seq_length=8192` |
| truncationPolicy | **UNVERIFIED**（同 L1） | 未单独做超长输入实验 |
| quantization | 未观测到量化 | 同 L1 |

### 仅输出 Dense Embedding 的判断

结论：当前 `/v1/embeddings` **只返回 Dense 浮点向量**，没有把 Sparse 或 ColBERT 混进这 1024 维向量。

依据（代码 + 一次真实响应，不是模型卡表述）：

1. 本地 `modules.json` 只有 Transformer、Pooling、Normalize，没有 ColBERT / sparse 模块。
2. `server.py` 调用 `SentenceTransformer.encode` 后，把 `data[].embedding` 写成 float 列表返回。
3. 实测响应字段为 `object`、`data`、`model`、`usage`、`elapsed_ms`、`id`；`data[]` 只有 `object`、`index`、`embedding`。向量长度 1024。
4. `colbert_linear.pt` 和 `sparse_linear.pt` 在磁盘上，但未被 `modules.json` 引用。
5. 服务 venv 中 **没有安装 FlagEmbedding**。
6. `onnx/` 目录未被这条加载路径使用。

---

## 3. 实际文件 Hash

哈希均在 Windows 上对本地文件做 SHA-256 复算（小写 hex）。完整清单见 `artifacts/file-hashes.json` 与 JSON 中的 `fileInventory`。

### L1 关键文件（windowsLocalSha256）

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| model.safetensors | 1,191,586,416 | `0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd` |
| tokenizer.json | 11,423,705 | `def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a` |
| config.json | 727 | `b5bf1f51fc45be473a54718cef92448d90a1be001bf9b9a44b8c7f10a19feaa9` |
| tokenizer_config.json | 9,706 | `253153d0738ceb4c668d2eff957714dd2bea0b56de772a9fdccd96cbf517e6a0` |
| merges.txt | 1,671,853 | `8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5` |
| vocab.json | 2,776,833 | `ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910` |
| .gitattributes | 2,127 | `f33c26d5a2361ddd22d41239e071765bb571b615526a27c245616a1363ce2e87` |
| configuration.json | 73 | `f888421726665e8a84b738eed42a64875aed79de8be7daade851ac8bf4c0cef9` |

### L2 关键文件（windowsLocalSha256）

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| pytorch_model.bin | 2,271,145,830 | `b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38` |
| tokenizer.json | 17,098,108 | `21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08` |
| sentencepiece.bpe.model | 5,069,051 | `cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865` |
| config.json | 687 | `26159e7ad065073448460117eb24b7a4572f6f4e78eadff65dc0a11c052449fa` |
| colbert_linear.pt | 2,100,674 | `19bfbae397c2b7524158c919d0e9b19393c5639d098f0a66932c91ed8f5f9abb` |
| sparse_linear.pt | 3,516 | `45c93804d2142b8f6d7ec6914ae23a1eee9c6a1d27d83d908a20d2afb3595ad9` |
| onnx/model.onnx_data | 2,266,820,608 | `1eebfb28493f67bba03ce0ef64bfdc7fc5a3bd9d7493f818bb1d78cd798416b4` |
| configuration.json | 77 | `007c616ed9187f4f3d6096ed2d55cece33c3f48866dbd7bc6afefcb9645a37c1` |

---

## 4. 官方目标对照

官方 Hash 与 Windows 本地复算已分开记录：`officialPublishedSha256` / `windowsLocalSha256` / `match`。

### L1 目标对照

- 目标仓库：`Qwen/Qwen3-Embedding-0.6B`
- 目标 revision：`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`（采集时该仓库 HF 头部也是这个 SHA）
- 目标 `model.safetensors`：`0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd`
- 目标 `tokenizer.json`：`def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a`

官方来源：

- https://huggingface.co/api/models/Qwen/Qwen3-Embedding-0.6B
- https://huggingface.co/api/models/Qwen/Qwen3-Embedding-0.6B/tree/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3?recursive=1 （LFS 文件的 `lfs.oid` 即为内容 SHA-256）
- https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/resolve/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3/&lt;path&gt;（非 LFS 文件在本采集主机上计算 SHA-256）

对照结果：

| 对象 | match |
| --- | --- |
| model.safetensors | **true** |
| tokenizer.json | **true** |
| config.json、modules.json、1_Pooling/config.json、tokenizer_config.json、merges.txt、vocab.json、generation_config.json、config_sentence_transformers.json | **true** |
| .gitattributes | **false**（本地 2127 字节 / `f33c26d5…`，官方该 revision 为 1570 字节 / `34448b82…`） |
| configuration.json | **UNVERIFIED**（官方 HF 树中无此文件，属 ModelScope 额外元数据） |

未因 `.gitattributes` 不一致而改动或重下任何文件。

### L2 官方对照

本地 revision 元数据无法确认。用于对照的官方 revision 是采集时 Hugging Face `BAAI/bge-m3` 的当前 `main` SHA：

`5617a9f61b028005a4858fdac845db406aefb181`（`lastModified=2024-07-03T14:50:10.000Z`）

官方来源：

- https://huggingface.co/api/models/BAAI/bge-m3
- https://huggingface.co/api/models/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181?recursive=1
- https://huggingface.co/BAAI/bge-m3/resolve/5617a9f61b028005a4858fdac845db406aefb181/&lt;path&gt;
- https://huggingface.co/api/models/BAAI/bge-m3/commits/main

对照结果：

| 对象 | match |
| --- | --- |
| pytorch_model.bin | **true** |
| tokenizer.json、sentencepiece.bpe.model、config.json、pooling/config、tokenizer_config.json、special_tokens_map.json、.gitattributes | **true** |
| colbert_linear.pt、sparse_linear.pt | **true**（磁盘上有，但当前服务未把它们接入 ST 模块图） |
| onnx/ 下已取官方 SHA 的文件，含 `model.onnx` 与 `model.onnx_data` | **true** |
| configuration.json | **UNVERIFIED**（官方 HF 树中无此文件） |

因此：L2 **本地 revision 字段仍为 UNVERIFIED**，但已检索到的官方发布 Hash 与 Windows 本地复算全部一致，内容与上述官方 revision 相符。

---

## 5. 推理框架及配置

实际运行服务（不是只看目录里有哪些脚本）：

- 监听：`127.0.0.1:8088`，进程 PID **26984**（父进程 / 启动器 PID **22540**，启动于 2026-11-30 23:42:27）
- 命令行：`...\venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8088 --app-dir <local>\embedding-server`
- 监听进程可执行文件路径为 venv 的 home 解释器 `<local>\Environment\Python\python-3.12\python.exe`。已从该进程加载的模块确认它使用 `<local>\embedding-server\venv\Lib\site-packages` 中的 torch 等库。
- 当前进程命令行 **没有** 出现 `.ps1`。磁盘上有 `start-local.ps1`（只起 HTTP）和 `start.ps1`（还会拉隧道）。已有 cloudflared PID 24056 时不应再跑 `start.ps1`。
- 代码：`<local>\embedding-server\server.py`
- 虚拟环境：`<local>\embedding-server\venv`（Python 3.12.10）
- 模型目录由代码默认根路径 `<local>\embedding-models` 加上模型子目录解析；启动日志确认了实际路径。
- 缓存：`SentenceTransformer()` 未传 `cache_folder`；权重来自上述显式目录。用户 ModelScope 缓存下未见这两套模型的副本。活进程的 `HF_HOME` / `TRANSFORMERS_CACHE` **UNVERIFIED**（未读取进程环境块）。

venv 中实际 import 到的版本（与监听进程同一套 site-packages）：

- Python 3.12.10
- PyTorch 2.6.0+cu124（编译 CUDA 12.4，`torch.cuda.is_available()` 为 true，设备名 NVIDIA GeForce RTX 3070）
- Transformers 5.24.1
- SentenceTransformers 6.3.0
- FlagEmbedding：**未安装**
- FastAPI 0.165.0，uvicorn 0.55.0

两个模型在同一 FastAPI 进程里加载，用 `model` 字段路由。公网隧道（采集时仍有效）：

`https://operation-deluxe-exceed-beijing.trycloudflare.com`

对应进程：cloudflared PID **24056**，命令 `tunnel --no-autoupdate --url http://127.0.0.1:8088`，可执行文件 `<local>\Tool\cloudflared-windows-amd64.exe`。本次采集未停止该进程。cloudflared 精确版本字符串本次未重新验证（UNVERIFIED）。

未新增 `/research/model-info` 接口，以免重启服务。采集期间公网对该路径的 GET 返回 404，与当前代码相符。

---

## 6. GPU 证据

`nvidia-smi` 全文见 `artifacts/nvidia-smi-full.txt`，采集时刻为 2026-12-01 00:23:33。

- GPU：NVIDIA GeForce RTX 3070
- 驱动：617.42
- nvidia-smi 报告的 CUDA UMD：13.4
- PyTorch 编译 CUDA：12.4（不要与驱动 UMD 混为同一个“CUDA 版本”）
- 驱动模型：WDDM
- 总显存：8192 MiB
- 当时整卡已用：5423 MiB（含桌面及其它 C+G 进程，不只是嵌入服务）
- 服务进程 PID 26984 在 nvidia-smi 中为计算进程（Type C），但 **used GPU memory 为 N/A**（本机 WDDM 限制）。该项记为 UNVERIFIED。
- 服务进程级显存改用 `/health` 中的 PyTorch 计数：allocated **2.175 GiB**，reserved **2.201 GiB**。

L1 与 L2 **共用同一个 Python 进程**，上述显存是进程合计，**不能拆成两个模型各自的显存**。

---

## 7. API 当前状态

采集结束时服务仍在运行，`/health` 为 ok，`device=cuda`，models 为 `qwen3-embedding-0.6b` 与 `bge-m3`。

本机（`curl.exe --noproxy "*"` / 本地 urllib）：

| 检查 | 结果 |
| --- | --- |
| 无密钥 POST `/v1/embeddings` | 401 |
| 错误密钥 | 401 |
| 有效密钥调用 L1 | 200，维度 1024 |
| 有效密钥调用 L2 | 200，维度 1024 |
| 不存在的 model 名 | 404，提示仅允许上述两个名字；模型目录 mtime 未变 |

公网 `https://operation-deluxe-exceed-beijing.trycloudflare.com`：

| 检查 | 结果 |
| --- | --- |
| GET `/health` | 200，两个模型都在列表中 |
| 无密钥 / 错误密钥 | 401 |
| 有效密钥 L1 / L2 | 200，维度均为 1024 |

安全相关：

- `server.py` 不把 Authorization 写入日志。对 `server.out.log` / `server.err.log` 检索 Authorization、Bearer、密钥材料，命中数为 0。访问日志只有客户端、方法、路径、状态码。
- 未知模型不会触发下载：请求路径只查已加载的 `MODELS` 并 404，不会调用 `snapshot_download` 或按任意 repo id 构造 `SentenceTransformer`。
- 应用代码和启动命令 **没有** 配置请求体大小、并发或超时限制。uvicorn 的默认数值未单独实测（UNVERIFIED）。
- 本次按任务要求 **没有轮换密钥**，也未在任何交付文件中写出密钥。

---

## 8. 缺失或无法验证的字段

1. **L1 / L2 的本地 `resolvedRevision`**：没有 git 或 ModelScope 快照指针。只能通过与官方文件 Hash 对照来说明内容一致的 revision。
2. **活进程环境变量取值**（`EMBEDDING_*`、`HF_HOME`、`TRANSFORMERS_CACHE`）：未读取进程环境块。行为与 `server.py` 默认值一致，但不能把默认值写成“已从进程环境读到”。
3. **nvidia-smi 的服务进程显存字节数**：WDDM 下为 N/A。已改用 `/health` 的 PyTorch allocated/reserved，并标明这是双模型共享进程合计。
4. **截断策略的精确行为**：只观测到 `max_seq_length=8192`，没有做超长输入实验。
5. **uvicorn 默认的请求大小 / 超时 / 并发数值**：代码和命令行未设置，默认值未测。
6. **两个目录里的 `configuration.json`**：官方 Hugging Face 树中不存在，无法做官方 SHA 对照。
7. **cloudflared 精确版本与父进程**：本次窗口未重新执行 `--version`，父进程 PID 1108 未解析成功。
8. **本轮未新增 `/research/model-info`**：身份证据以本报告和 JSON 交付，避免重启服务。

---

## 附件

- `artifacts/file-hashes.json` — Windows 本地 SHA-256
- `artifacts/official-published-sha256-non-lfs.json`、`official-published-sha256-l2-onnx-sidecars.json` — 官方非 LFS 文件在采集主机上计算的 SHA-256
- `artifacts/nvidia-smi-full.txt`
- `artifacts/process-snapshot.txt`
- `artifacts/venv-versions.json`
- `artifacts/security-probe-local.json`、`security-probe-public.json`（无密钥）
- `artifacts/server.py`、`server.out.log`、`server.err.log`
