# 文件下载器 (Downloader)

一个功能完整的文件下载器，支持多线程下载、进度显示和下载记录管理,以及mcp服务

## 功能特性

- ✅ 多线程并发下载
- ✅ 断点续传支持
- ✅ 实时进度显示
- ✅ 下载记录管理
- ✅ 暂停/恢复下载
- ✅ 错误重试机制
- ✅ 磁盘空间检查
- ✅ 文件名冲突自动重命名
- ✅ 数据库记录与实际文件一一对应
- ✅ 完整的命令行帮助系统
- ✅ 支持mcp

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本下载

```bash
python3 main.py download https://example.com/file.zip
```

### 指定输出路径

```bash
python3 main.py download https://example.com/file.zip --output /path/to/save/file.zip
```
### 查看下载记录

```bash
# 查看所有记录
python3 main.py list

# 查看特定状态的记录
python3 main.py list --status completed
```

### 管理下载任务

```bash
# 查看下载状态
python3 main.py status <record_id>

# 暂停下载
python3 main.py pause <record_id>

# 恢复下载
python3 main.py resume <record_id>

# 取消下载
python3 main.py cancel <record_id>
```

### 查看活跃下载

```bash
python3 main.py active
```

### 查看配置

```bash
python3 main.py config
```

### 获取帮助

```bash
# 查看所有命令
python3 main.py --help

# 查看具体命令用法
python3 main.py download --help
python3 main.py list --help
python3 main.py status --help
```

## 配置说明

配置文件 `config.json` 会自动创建，包含以下配置项：

```json
{
  "download_dir": "downloads",
  "max_concurrent_downloads": 3,
  "timeout": 30,
  "retry_count": 3,
  "retry_delay": 5,
  "chunk_size": 8192,
  "enable_progress_bar": true
}
```

### MCP服务器集成

#### 启动MCP服务器

```bash
python3 mcpserver.py
```

服务器启动后将监听：`http://127.0.0.1:8001/sse`

#### MCP工具功能

启动MCP服务器后，可以使用以下下载工具：
- `download_file` - 单文件下载
- `batch_download_files` - 批量下载多个文件
- `get_download_status` - 查看下载状态
- `list_downloads` - 列出所有下载记录
- `pause_download` / `resume_download` / `cancel_download` - 下载管理

#### 健康检查

```bash
curl http://127.0.0.1:8001/health
```


## 技术栈

### 核心下载功能
- **HTTP请求**: requests
- **数据库**: SQLite + SQLAlchemy
- **并发**: threading + ThreadPoolExecutor
- **进度显示**: tqdm
- **命令行**: click
- **文件操作**: pathlib

### MCP集成
- **MCP框架**: fastmcp
- **传输协议**: SSE (Server-Sent Events)
- **API设计**: 异步/同步混合架构
- **工具注册**: 动态工具注册机制

### 系统特性
- **跨平台**: Windows/Linux/macOS兼容
- **断点续传**: Range请求支持
- **错误处理**: 重试机制和详细错误报告
- **配置管理**: JSON配置文件
- **日志记录**: 内置日志系统

---

## 版本信息

**版本**: V1.0.0
**作者**: Ethan

## 开源协议

本项目采用 [MIT License](LICENSE) 开源协议，这是最开放的一种许可证，允许：

- ✅ **商业用途** - 任何个人和企业都可以用于商业目的
- ✅ **修改和分发** - 可以自由修改代码并分发修改后的版本
- ✅ **私人使用** - 可以自由用于私人项目
- ✅ **子许可证** - 可以将代码包含在专有软件中
- ✅ **无担保** - 软件按"原样"提供，不提供任何担保

唯一的条件是**必须在软件和文档中包含原始版权声明和MIT许可证文本**。

```
MIT License

Copyright (c) 2025 Ethan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

