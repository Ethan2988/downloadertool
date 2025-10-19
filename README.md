# File Downloader

A feature-rich file downloader with multi-threaded downloading, progress tracking, download history management，and MCP server support


## Features

- ✅ Multi-threaded concurrent downloads
- ✅ Resume support for interrupted downloads
- ✅ Real-time progress display
- ✅ Download history management
- ✅ Pause/Resume downloads
- ✅ Error retry mechanism
- ✅ Disk space checking
- ✅ Automatic filename conflict resolution
- ✅ Database records match actual downloaded files
- ✅ Complete command-line help system
- ✅ MCP server support

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Download

```bash
python3 main.py download https://example.com/file.zip
```

### Specify Output Path

```bash
python3 main.py download https://example.com/file.zip --output /path/to/save/file.zip
```

### View Download History

```bash
# View all records
python3 main.py list

# View records with specific status
python3 main.py list --status completed
```

### Manage Download Tasks

```bash
# Check download status
python3 main.py status <record_id>

# Pause download
python3 main.py pause <record_id>

# Resume download
python3 main.py resume <record_id>

# Cancel download
python3 main.py cancel <record_id>
```

### View Active Downloads

```bash
python3 main.py active
```

### View Configuration

```bash
python3 main.py config
```

### Get Help

```bash
# View all commands
python3 main.py --help

# View specific command usage
python3 main.py download --help
python3 main.py list --help
python3 main.py status --help
```

## Configuration

The configuration file `config.json` is automatically created with the following settings:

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

### MCP Server Integration

#### Start MCP Server

```bash
python3 mcpserver.py
```

Server will listen at: `http://127.0.0.1:8001/sse`

#### MCP Tool Functions

After starting the MCP server, you can use the following download tools:
- `download_file` - Single file download
- `batch_download_files` - Download multiple files
- `get_download_status` - Check download status
- `list_downloads` - List all download records
- `pause_download` / `resume_download` / `cancel_download` - Download management

#### Health Check

```bash
curl http://127.0.0.1:8001/health
```

## Technology Stack

### Core Download Features
- **HTTP Requests**: requests
- **Database**: SQLite + SQLAlchemy
- **Concurrency**: threading + ThreadPoolExecutor
- **Progress Display**: tqdm
- **Command Line**: click
- **File Operations**: pathlib

### MCP Integration
- **MCP Framework**: fastmcp
- **Transport Protocol**: SSE (Server-Sent Events)
- **API Design**: Async/Sync hybrid architecture
- **Tool Registration**: Dynamic tool registration mechanism

### System Features
- **Cross-Platform**: Windows/Linux/macOS compatible
- **Resume Support**: Range request support
- **Error Handling**: Retry mechanism and detailed error reporting
- **Configuration Management**: JSON configuration files
- **Logging**: Built-in logging system

---

## Version Information

**Version**: V1.0.0
**Author**: Ethan

## License

This project is licensed under the [MIT License](LICENSE), which is one of the most permissive open-source licenses, allowing:

- ✅ **Commercial Use** - Any individual or enterprise can use it for commercial purposes
- ✅ **Modification and Distribution** - Freedom to modify code and distribute modified versions
- ✅ **Private Use** - Freedom to use in private projects
- ✅ **Sublicensing** - Can include code in proprietary software
- ✅ **No Warranty** - Software is provided "as is" without any warranty

The only requirement is that **the original copyright notice and MIT license text must be included in the software and documentation**.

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