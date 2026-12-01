const e=[{path:"README.md",group:"guides",pairId:"docs-home",lang:null,title:"ProFiles Documentation",label:"Documentation home",content:`# ProFiles Documentation\r
\r
> 🏠 **Documentation Home** | \r
> 📦 **[Installation](./installation-guide.en.md)** | \r
> ⚙️ **[Configuration](./configuration-profile.en.md)** | \r
> 🔧 **[Hooks](./hooks-guide.en.md)** | \r
> 📊 **[Dynamic Columns](./columns-guide.en.md)** | \r
> ⚡ **[Performance Metrics](./performance-metrics-guide.md)** | \r
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)**\r
\r
---\r
\r
Welcome to the ProFiles documentation. This documentation is available in **English** and **French**.\r
\r
## 📚 Documentation Index\r
\r
### Configuration\r
\r
- **English**: [.profiles Configuration](./configuration-profile.en.md)\r
- **Français**: [Configuration .profiles](./configuration-profile.fr.md)\r
\r
### Installation\r
\r
- **English**: [Installation Guide](./installation-guide.en.md)\r
- **Français**: [Guide d'installation](./installation-guide.fr.md)\r
\r
Complete installation procedures:\r
- Interactive wizard installation\r
- Manual installation steps\r
- Development environment setup\r
- Post-installation configuration\r
- Troubleshooting guide\r
\r
### Advanced\r
\r
- **English**: [Advanced Guide](./advanced/advanced-guide.en.md)\r
- **Français**: [Guide Avancé](./advanced/guide-avance.fr.md)\r
\r
Covers headless automation, programmatic API usage, custom front-ends (CLI/Web), performance tuning, and integration patterns.\r
\r
### Dynamic Columns\r
\r
- **Column Library** (English): [Ready-to-use configurations](./column-library.md)\r
  - **50+ pre-configured columns** for common use cases\r
  - Production, Development, Multi-site combinations\r
  - Selection guide and examples\r
\r
- **Technical Guide** (English): [Dynamic Column Configuration](./columns-guide.en.md)\r
  - Architecture and data flow\r
  - Column construction logic\r
  - Runtime extraction process\r
  - GUI integration details\r
\r
- **Usage Guide** (French): [Guide d'utilisation des colonnes dynamiques](./columns-guide.fr.md)\r
  - Extract device names, project codes, versions, etc.\r
  - Configure extraction rules without coding\r
  - Customize column widths and default values\r
  - Regex patterns and examples\r
  - Troubleshooting guide\r
\r
### Performance Monitoring\r
\r
- **Metrics Guide** (English): [Performance Metrics Reference](./performance-metrics-guide.md)\r
  - Enable scan performance monitoring\r
  - Understand metrics output (duration, throughput)\r
  - Optimize scan configuration\r
  - Benchmark and troubleshoot performance\r
\r
### Network Server\r
\r
- **English**: [Network Server Guide](./network-server-guide.en.md)\r
- **Français**: [Guide du serveur réseau](./network-server-guide.fr.md)\r
\r
  - Start ProFiles with the built-in FastAPI server (\`--server-only\`, port 8088)\r
  - Access the web UI from any browser on the network\r
  - Firewall, static IP and troubleshooting guidance\r
\r
### Log Format\r
\r
- **English**: [Log File Format](./operations/log-format.md)\r
\r
  - Structure of \`profiles.log\` event lines (source, timestamps)\r
  - Telemetry events and the built-in log viewer modal\r
\r
### Barcode Scanner\r
\r
- **English**: [Barcode Scanner Mode](./barcode-scanner.en.md)\r
  - Enable/disable barcode mode (UI button or \`Ctrl+B\`)\r
  - Barcode payload format (\`key=value;key=value\` pairs)\r
  - Auto-apply values and trigger scan\r
  - UI indicators and toast notifications\r
  - Technical architecture and troubleshooting\r
\r
---\r
## 🚀 Quick Start\r
\r
### First Launch\r
\r
\`\`\`bash\r
# Run the installer\r
python install.py\r
\r
# Or install manually\r
pip install -e .\r
\r
# Launch the app (web backend by default: FastAPI server + PyWebView shell)\r
python -m profiles\r
\`\`\`\r
\r
### Generate Configuration\r
\r
\`\`\`bash\r
# Create starter configuration file\r
python -m profiles --init\r
\`\`\`\r
\r
---\r
## 📖 Documentation Overview\r
\r
### For Users\r
\r
1. **Installation** — Follow the installation guide for your language\r
2. **Configuration** — Learn how to customize \`.profiles\`\r
3. **Usage** — Launch ProFiles in web mode (default), browser mode, or headless mode\r
\r
### For Developers\r
\r
1. **Installation** — Use development mode: \`pip install -e ".[dev]"\`\r
2. **Code Quality** — Run \`ruff format .\` and \`ruff check .\`\r
3. **Testing** — Execute \`pytest\` for unit tests\r
4. **Architecture** — See \`AGENTS.md\` for layered architecture details\r
5. **Advanced Guide** — See [advanced-guide.en.md](./advanced/advanced-guide.en.md) for CLI automation and custom front-ends\r
\r
---\r
## 🔧 Available Commands\r
\r
| Command                                | Description                                    |\r
| -------------------------------------- | ---------------------------------------------- |\r
| \`python -m profiles\`                   | Launch the web UI in a PyWebView desktop shell (default) |\r
| \`python -m profiles --server-only\`     | Run the FastAPI server only (browser/PWA use)  |\r
| \`python -m profiles --headless\`        | Run in CLI mode                                |\r
| \`python -m profiles --headless FILE\`   | Launch specific file (no GUI)                  |\r
| \`python -m profiles --init\`            | Generate configuration file                    |\r
| \`python -m profiles --config PATH\`     | Use specific configuration file                |\r
| \`ProFiles\`                             | Console script (same as above)                 |\r
| \`python install.py\`                    | Run installation wizard                        |\r
\r
---\r
## 📁 Project Structure\r
\r
\`\`\`\r
ProFiles/\r
├── src/profiles/\r
│   ├── core/               # Domain logic: config, environment/hooks, processing, telemetry\r
│   ├── server/             # FastAPI backend — REST API, workflow & scan sessions\r
│   ├── web/                # React + TypeScript + Vite PWA frontend (src/, dist/, build.py)\r
│   ├── desktop/            # PyWebView desktop shell & background server lifecycle\r
│   ├── launch/             # Launch-time resolution: *.profiles handoff & config selection\r
│   ├── utils/              # Stateless utility functions\r
│   ├── app.py              # Application lifecycle (web desktop, server-only, headless)\r
│   └── config.py           # Convenience re-exports for config API\r
├── tests/                  # Unit tests\r
├── docs/                   # This documentation\r
├── img/                    # Logos and assets\r
├── install.py              # Installation wizard\r
├── create_shortcut.py      # Desktop shortcut generator\r
├── pyproject.toml          # Package configuration\r
└── .profiles               # User configuration (created on demand)\r
\`\`\`\r
\r
---\r
## 🌐 Language Selection\r
\r
Choose your preferred language for documentation:\r
\r
| Topic         | English                                                        | Français                                                       |\r
| ------------- | -------------------------------------------------------------- | -------------------------------------------------------------- |\r
| Configuration | [configuration-profile.en.md](./configuration-profile.en.md)    | [configuration-profile.fr.md](./configuration-profile.fr.md)   |\r
| Installation  | [installation-guide.en.md](./installation-guide.en.md)         | [installation-guide.fr.md](./installation-guide.fr.md)         |\r
| Advanced      | [advanced-guide.en.md](./advanced/advanced-guide.en.md)        | [guide-avance.fr.md](./advanced/guide-avance.fr.md)            |\r
| Hooks         | [hooks-guide.en.md](./hooks-guide.en.md)                       | [hooks-guide.fr.md](./hooks-guide.fr.md)                       |\r
| Network       | [network-server-guide.en.md](./network-server-guide.en.md)     | [network-server-guide.fr.md](./network-server-guide.fr.md)     |\r
| Barcode       | [barcode-scanner.en.md](./barcode-scanner.en.md)               | [barcode-scanner.fr.md](./barcode-scanner.fr.md)               |\r
\r
---\r
## 📞 Support\r
\r
For additional support:\r
\r
- Review the [README.md](../README.md) at project root\r
- Check source code documentation in \`src/profiles/\`\r
- Run tests with \`pytest\` to verify installation\r
- Use \`--help\` flag: \`python -m profiles --help\`\r
\r
---\r
## 🔄 Version Information\r
\r
- **Python**: 3.11+\r
- **Interface**: Web UI (React + TypeScript + Vite PWA) served by FastAPI, desktop shell via PyWebView\r
- **License**: See \`LICENCE\` file\r
\r
---\r
\r
*Last updated: 2026-11-04*\r
`},{path:"installation-guide.en.md",group:"guides",pairId:"installation-guide",lang:"en",title:"ProFiles Installation Guide",content:`# ProFiles Installation Guide

> 🏠 **[Documentation Home](./README.md)** | 
> 📦 **Installation** | 
> ⚙️ **[Configuration](./configuration-profile.en.md)** | 
> 🔧 **[Hooks](./hooks-guide.en.md)** | 
> 📊 **[Dynamic Columns](./columns-guide.en.md)** | 
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)** | 
> 🇫🇷 **[Version Française](./installation-guide.fr.md)**

---

## Prerequisites

- **Python**: Version 3.11 or higher
- **Operating System**: Windows, Linux, or macOS
- **Permissions**: Write permissions in project directory

## Method 1: Native Installer (Recommended — no Python required)

Download the installer for your platform from the
[Releases](../../releases) page and double-click it:

- **Windows**: \`ProFiles-<version>.msi\` — run it; if SmartScreen warns,
  click **More info → Run anyway**. A Start Menu entry and desktop
  shortcut are created.
- **macOS**: \`ProFiles-<version>.dmg\` — open it and drag \`ProFiles.app\`
  to \`/Applications\`. First launch: right-click → **Open** (builds are
  not signed).
- **Linux**: \`profiles_<version>_amd64.deb\`
  (\`sudo dpkg -i ... && sudo apt-get install -f\`). No AppImage is
  shipped — the AppImage backend is currently broken upstream in
  Briefcase (see the CHANGELOG).

Launch ProFiles from your Start Menu (Windows), \`/Applications\` (macOS),
or your application launcher (Linux). No Python installation is needed.

### Windows installer options

The MSI wizard walks through: **license → install scope → install folder →
install options → install**.

- **Install scope** — the wizard asks whether to install *per-user* (no
  admin rights, just for you) or *per-machine* (all users, requires local
  Administrator privileges).
- **Add ProFiles to PATH** — checked by default. Lets you run
  \`profiles --headless\` (and the other CLI modes) from any *new* terminal
  window, out of the box. Uncheck it if you prefer not to modify PATH.
  A Start Menu entry **and a desktop shortcut** are always created.
- **Finish page** — a checked *Launch ProFiles* box plus links to the
  [documentation](../README.md) and the [what's new](../CHANGELOG.md) page.

Silent installs keep working and add ProFiles to PATH by default:

\`\`\`bat
:: quiet install (PATH included by default)
msiexec /i ProFiles-<version>.msi /qn

:: quiet install without the PATH modification
msiexec /i ProFiles-<version>.msi /qn OPTION_ADD_TO_PATH=0
\`\`\`

Uninstalling (from *Settings → Apps* or \`msiexec /x\`) removes the PATH
entry the installer added and both shortcuts — your \`.profiles\`
configurations and logs are left untouched.

## Method 2: One-Line Install (Developers)

Requires Python 3.11+ on the machine.

\`\`\`bash
# Variant A — from a GitHub release wheel (primary: not on PyPI yet)
uv tool install profiles-app --from <url-to-profiles_app-<version>-py3-none-any.whl>

# pipx equivalent
pipx install <url-to-profiles_app-<version>-py3-none-any.whl>

# Variant B — from PyPI (when published)
uv tool install profiles-app
\`\`\`

Upgrade with \`uv tool upgrade profiles-app\`. The \`profiles\` and
\`ProFiles\` commands land on your PATH automatically.

## Method 3: Installation with Wizard

ProFiles includes an interactive installation wizard that guides users through the process.

### Steps

1. **Launch the wizard**

   \`\`\`bash
   python install.py
   \`\`\`

2. **Choose installation target**

   The wizard offers two options:

   - **[1] New Virtual Environment (.venv)** — Isolated environment (recommended)
   - **[2] System Python** — Global system installation (requires permissions)

   \`\`\`
   Select your preference: 1
   \`\`\`

3. **Choose workflow mode**

   - **[1] Standard** — Ready-to-use installation
   - **[2] Development** — Editable install + full development suite

   \`\`\`
   Select your workflow: 1
   \`\`\`

4. **Confirm installation**

   \`\`\`
   Ready to proceed? (y/n): y
   \`\`\`

5. **Create desktop shortcut (Windows)**

   \`\`\`
   Create a desktop shortcut for quick access? (y/n): y
   \`\`\`

### Result

The wizard displays quick start commands:

\`\`\`
✨ ProFiles successfully installed!

Quick Start:
1. Activate venv:    .venv\\Scripts\\activate
2. Launch app:       profiles          (web UI in a desktop window)
3. Headless mode:    profiles --headless
4. Run as module:    python -m profiles
\`\`\`

---

## Method 4: Manual Installation

### 1. Create a virtual environment (recommended)

\`\`\`bash
python -m venv .venv
\`\`\`

### 2. Activate the virtual environment

**Windows:**

\`\`\`bash
.venv\\Scripts\\activate
\`\`\`

**Linux/macOS:**

\`\`\`bash
source .venv/bin/activate
\`\`\`

### 3. Install dependencies

**Standard Mode:**

\`\`\`bash
pip install -e .
\`\`\`

**Development Mode:**

\`\`\`bash
pip install -e ".[dev]"
\`\`\`

### 4. Verify installation

\`\`\`bash
python -m profiles --help
\`\`\`

---

## Dependencies

### Main Dependencies

- \`pywebview\` + \`fastapi\`/\`uvicorn\` — web GUI backend (default)

These are declared in \`pyproject.toml\` and installed automatically with \`pip install .\`.

### Development Dependencies (optional)

Development dependencies are installed with \`pip install -e ".[dev]"\`:

- \`ruff\` — Python formatter and linter
- \`pylint\` — Static code analysis
- \`pytest\` — Testing framework
- \`pytest-cov\` — Code coverage
- \`pre-commit\` — Pre-commit hooks

---

## Development Commands

### Code Formatting

\`\`\`bash
ruff format .
\`\`\`

### Linting Check

\`\`\`bash
ruff check .
ruff check --fix .
\`\`\`

### Pylint Analysis

\`\`\`bash
pylint src/profiles
\`\`\`

### Running Tests

\`\`\`bash
pytest
pytest --cov=src/profiles --cov-report=term-missing
\`\`\`

### Pre-commit Hooks

\`\`\`bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
\`\`\`

---

## Post-Installation Configuration

### 1. Generate configuration file

\`\`\`bash
python -m profiles --init
\`\`\`

This creates a \`.profiles\` file in the current directory with default settings.

You can also skip this step: on the **first launch from the Start Menu** (or
any launcher that runs without a project folder), ProFiles proposes to create
the configuration at \`~/.profiles/.profiles\` — the same folder as
\`profiles.log\` — and every later launch loads that per-user default
automatically. Launches from a terminal inside a project keep proposing the
project-local \`.profiles\`.

On macOS, Finder and Dock launches inherit no working directory, so ProFiles
adopts the **front Finder window's folder** as the launch folder: open a
project folder before launching to propose its \`.profiles\`, and when that
folder carries no launch information (a mounted DMG volume, \`/Applications\`,
the home folder…), the per-user proposal applies instead. With an unrelated
but ordinary folder frontmost, that folder is proposed — close the window or
use the picker's **Home** button to target \`~/.profiles\`.

### 2. Customize configuration

Edit the \`.profiles\` file to adapt:

- Search directory
- File extensions
- Search filters
- Row colors
- Per-machine settings

See [Configuration .profiles](./configuration-profile.en.md) for details.

---

## Usage Modes

### Web Mode (default)

\`\`\`bash
python -m profiles
\`\`\`

or

\`\`\`bash
profiles
\`\`\`

Starts the FastAPI server and opens the React web UI in a PyWebView desktop window.

### Browser / Server-only Mode

\`\`\`bash
python -m profiles --server-only
\`\`\`

Runs the FastAPI server without the desktop window — open \`http://<host>:8088\` from any browser.

### Headless Mode (CLI)

\`\`\`bash
python -m profiles --headless
\`\`\`

### Specify Configuration File

\`\`\`bash
python -m profiles --config /path/to/.profiles
\`\`\`

### Regenerate Configuration File

\`\`\`bash
python -m profiles --init
\`\`\`

---

## Best Practices

### Development Workflow

1. **Always use a virtual environment** for isolation
2. **Install in editable mode** for development: \`pip install -e ".[dev]"\`
3. **Run pre-commit hooks** before each commit: \`pre-commit run --all-files\`
4. **Maintain code quality**: Keep Pylint score above 8.0
5. **Write tests** for new functionality: Aim for >85% coverage

### Production Deployment

1. **Use standard installation**: \`pip install -e .\`
2. **Test in isolated environment** before deployment
3. **Document configuration** in \`.profiles\` file
4. **Create desktop shortcut** for easy access
5. **Verify headless mode** works for automated scripts

### Code Quality Checklist

Before committing changes:

- [ ] Run \`ruff format .\` to format code
- [ ] Run \`ruff check --fix .\` to fix linting issues
- [ ] Run \`pylint src/profiles\` and verify score > 8.0
- [ ] Run \`pytest\` to ensure all tests pass
- [ ] Check test coverage: \`pytest --cov=src/profiles\`
- [ ] Remove any \`TODO\` comments or document them
- [ ] Add type hints for new public functions
- [ ] Add docstrings for public APIs

---

## Advanced Usage

### Headless Mode for Automation

ProFiles can run without GUI for automated workflows:

\`\`\`bash
# Basic headless mode
python -m profiles --headless

# With specific configuration
python -m profiles --headless --config /path/to/.profiles

# Programmatic usage
from profiles.core.scanner import scan_and_process
from profiles.core.actions import launch_selected_file

# Scan directory
results = scan_and_process(
    directory="/path/to/dir",
    extension=".lnk",
    recursive=True,
    filter_text=""
)

# Launch first result
if results:
    result = launch_selected_file(
        directory="/path/to/dir",
        filename=results[0].filename,
        release="v1.0",
        username="automation"
    )
    print(f"Launch status: {result.status}")
\`\`\`

### Custom Front-Ends

ProFiles's core layer is GUI-independent. You can create custom front-ends:

\`\`\`python
# CLI example
from profiles.core import config_service, scanner, actions

# Auto-select configuration
config_dir = config_service.auto_select_directory(None, "my-hostname")

# Scan files
results = scanner.scan_and_process(
    directory=config_dir, extension=".lnk", recursive=True, filter_text=""
)

# Display results
for file in results:
    print(f"{file.filename} - {file.version}")
\`\`\`

See [AGENTS.md](../AGENTS.md) for architecture details.

---

## Troubleshooting

### Issue: Wizard fails to install dependencies

**Symptoms**: Installation stops with a dependency installation error.

**Diagnosis**:
- Network connectivity issues
- pip cache corruption
- Permission problems

**Solution**:
\`\`\`bash
# Clear pip cache
pip cache purge

# Install dependencies directly
pip install -e .

# Run installer again
python install.py

# Or install with verbose output
pip install -v -e .
\`\`\`

### Issue: \`profiles\` command not found

**Symptoms**: Command not recognized after installation.

**Diagnosis**:
- Virtual environment not activated
- Script not in PATH
- Installation failed silently

**Solution**:
\`\`\`bash
# Verify installation
pip show profiles

# Check script location
# Windows:
.venv\\Scripts\\profiles.exe --help

# Linux/macOS:
.venv/bin/profiles --help

# Add to PATH (Linux/macOS)
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
\`\`\`

### Issue: Permission denied on system installation

**Symptoms**: Permission errors when installing without virtual environment.

**Diagnosis**:
- Writing to system Python requires admin privileges
- User doesn't have write permissions

**Solution**:

**Option 1: Use virtual environment (recommended)**
\`\`\`bash
python -m venv .venv
.venv\\Scripts\\activate  # Windows
source .venv/bin/activate  # Linux/macOS
pip install -e .
\`\`\`

**Option 2: Use user installation**
\`\`\`bash
pip install --user -e .
\`\`\`

**Option 3: Use administrator privileges**
\`\`\`bash
# Windows (Run as Administrator)
pip install -e .

# Linux/macOS
sudo pip install -e .
\`\`\`

### Issue: GUI not displaying

**Symptoms**: Application starts but no window appears, or a PyWebView error.

**Diagnosis**:
- The **web** backend needs PyWebView plus an installed web runtime (Edge WebView2 on Windows)
- Display environment not set (Linux remote sessions)
- X11 forwarding not enabled

**Solution**:

**Windows**: PyWebView uses the Edge WebView2 runtime, bundled with Windows 10/11. Reinstall Python/WebView2 if needed.

**Linux** (PyWebView/WebKit dependencies):
\`\`\`bash
# Ubuntu/Debian
sudo apt-get install libwebkit2gtk-4.1-dev   # PyWebView shell
\`\`\`

See the [pywebview installation guide](https://pywebview.readthedocs.io/guide/installation.html) for other distributions.

**Remote SSH**: Prefer \`ProFiles --server-only\` and a browser on your machine instead of X11 forwarding:
\`\`\`bash
ssh user@host
ProFiles --server-only   # then open http://<host>:8088 locally
\`\`\`

### Issue: Configuration file not found

**Symptoms**: ProFiles uses defaults instead of custom configuration.

**Diagnosis**:
- \`.profiles\` file in wrong location
- File name incorrect (case-sensitive on Unix)
- File permissions issue

**Solution**:
\`\`\`bash
# Check current directory
pwd  # Linux/macOS
cd   # Windows

# Verify file exists
ls -la .profiles  # Linux/macOS
dir .profiles     # Windows

# Use explicit path
python -m profiles --config /full/path/to/.profiles
\`\`\`

### Issue: Slow scanning on large directories

**Symptoms**: GUI freezes or takes minutes to scan.

**Diagnosis**:
- Recursive scan on very large directory tree
- No exclusion patterns configured
- Network drive latency

**Solution**:
\`\`\`yaml
# In .profiles file
defaults:
  # Exclude common large directories
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj, Debug, Release]

  # Limit extensions
  extensions: [.lnk, .pdf]

  # Or limit the depth initially (1 = selected directory only)
  max_search_depth: 1
\`\`\`

---

## Performance Optimization

### For Large Projects (>10,000 files)

1. **Limit the scan depth (1 = selected directory only)**:
   \`\`\`ini
   max_search_depth = 1
   \`\`\`

2. **Exclude unnecessary directories**:
   \`\`\`ini
   search_exclude_dirs = .git, __pycache__, node_modules, build, dist
   \`\`\`

3. **Limit file extensions**:
   \`\`\`ini
   extensions = .lnk  # Only scan specific types
   \`\`\`

4. **Use specific search directory**:
   \`\`\`ini
   search_dir = /path/to/production/specific_folder  # Narrower scope
   \`\`\`

### Memory Usage

ProFiles uses chunked insertion for large file lists. If you experience memory issues:

- Reduce recursive depth
- Increase chunk size in code (advanced)
- Use filter patterns to limit results

---

## Uninstallation

### Complete Removal

**1. Uninstall package**:
\`\`\`bash
pip uninstall profiles-app
\`\`\`

**2. Remove virtual environment**:
\`\`\`bash
# Windows
rmdir /s .venv

# Linux/macOS
rm -rf .venv
\`\`\`

**3. Remove configuration file**:
\`\`\`bash
# Windows
del .profiles

# Linux/macOS
rm .profiles
\`\`\`

**4. Remove desktop shortcut** (Windows):
- Right-click shortcut on desktop
- Select "Delete"

**5. Remove installed files** (system installation):
\`\`\`bash
pip uninstall profiles-app
# Manually remove if needed
rm -rf ~/.local/lib/python3.11/site-packages/profiles*
\`\`\`

---

## Verification & Testing

### Post-Installation Verification

After installation, verify everything works:

\`\`\`bash
# 1. Check package installation
pip show profiles

# 2. Verify GUI launch
python -m profiles --help

# 3. Test headless mode
python -m profiles --headless

# 4. Run unit tests
pytest

# 5. Check code quality
pylint src/profiles
ruff check .
\`\`\`

### Expected Output

**\`pip show profiles\`**:
\`\`\`
Name: profiles
Version: 2026.7.0
Summary: ProFiles - A modern GUI launcher for production test programs
Location: c:\\Git\\GitLab-ST\\profiles\\src
Editable: true
\`\`\`

**\`python -m profiles --help\`**:
\`\`\`
usage: profiles [-h] [--config CONFIG] [--headless] [--init] [file]

ProFiles - Python MuTool Project Launcher

positional arguments:
  file             File to launch (optional, headless mode only)

options:
  -h, --help       show this help message and exit
  --config CONFIG  Path to .profiles configuration file (default: auto-search folder tree)
  --headless       Run in headless mode (no GUI)
  --server-only    Run local FastAPI server only (no desktop window, for browser/PWA use)
  --init           Generate a default .profiles configuration file in the current directory

Examples:
  profiles                              Launch web UI (default; auto-search config)
  profiles --server-only                Run FastAPI server only (browser/PWA access)
  profiles --config /path/to/.profiles  Use explicit config file
  profiles --headless                   Headless: scan & launch all
  profiles --headless file.mttl         Headless: launch specific file
  profiles --init                       Generate default .profiles in CWD
\`\`\`

---

## Support & Resources

### Documentation

- **Configuration**: [configuration-profile.en.md](./configuration-profile.en.md)
- **Architecture**: [AGENTS.md](../AGENTS.md)
- **README**: [README.md](../README.md)

### Development Resources

- **Source Code**: \`src/profiles/\`
- **Tests**: \`tests/\`
- **Examples**: See test files for usage examples

### Getting Help

1. **Check documentation** in \`docs/\` folder
2. **Review error logs** in application logs
3. **Run tests** to verify installation: \`pytest -v\`
4. **Check system info**: \`python -m profiles --headless\`

---

## Version Information

- **Python**: 3.11+
- **Web UI (default)**: React + TypeScript + Vite PWA, served by FastAPI (port 8088), desktop shell via PyWebView
- **Node.js/npm**: Optional — only needed to rebuild the frontend (\`python -m profiles.web.build --force\`)
- **License**: See \`LICENCE\` file

---

## Uninstallation

### With pip

\`\`\`bash
pip uninstall profiles-app
\`\`\`

### Remove virtual environment

\`\`\`bash
rmdir /s .venv        # Windows
rm -rf .venv          # Linux/macOS
\`\`\`

### Remove configuration file

\`\`\`bash
rm .profiles          # Linux/macOS
del .profiles         # Windows
\`\`\`

---

## Project Structure

\`\`\`
profiles/
├── src/
│   └── profiles/
│       ├── core/           # Shared business logic
│       ├── server/         # FastAPI backend (REST API)
│       ├── web/            # React + TypeScript + Vite PWA frontend
│       ├── desktop/        # PyWebView desktop shell & server lifecycle
│       ├── utils/          # Utility functions
│       ├── app.py          # Application lifecycle
│       └── config.py       # Configuration
├── tests/                  # Unit tests
├── docs/                   # Documentation
├── install.py              # Installation wizard
├── pyproject.toml          # Package configuration
└── .profiles               # User configuration
\`\`\`

---

## Support

For questions or issues, consult:

- Complete documentation in \`docs/\` folder
- \`README.md\` file at project root
- Source code in \`src/profiles/\`
`},{path:"installation-guide.fr.md",group:"guides",pairId:"installation-guide",lang:"fr",title:"Procédure d'Installation ProFiles",content:`# Procédure d'Installation ProFiles

> 🏠 **[Documentation Home](./README.md)** |
> 📦 **Installation** |
> ⚙️ **[Configuration](./configuration-profile.fr.md)** |
> 🔧 **[Hooks](./hooks-guide.en.md)** |
> 📊 **[Colonnes Dynamiques](./columns-guide.fr.md)** |
> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)** |
> 🇬🇧 **[English Version](./installation-guide.en.md)**

---

## Prérequis

- **Python** : Version 3.11 ou supérieure
- **Système d'exploitation** : Windows, Linux, ou macOS
- **Permissions** : Droits d'écriture dans le répertoire de projet

## Méthode 1 : Installateur Natif (Recommandé — sans Python)

Téléchargez l'installateur de votre plateforme depuis la page
[Releases](../../releases) et double-cliquez :

- **Windows** : \`ProFiles-<version>.msi\` — exécutez-le ; si SmartScreen
  vous alerte, cliquez sur **Plus d'infos → Exécuter quand même**.
- **macOS** : \`ProFiles-<version>.dmg\` — glissez \`ProFiles.app\` vers
  \`/Applications\`. Premier lancement : clic droit → **Ouvrir**.
- **Linux** : \`profiles_<version>_amd64.deb\`
  (\`sudo dpkg -i ... && sudo apt-get install -f\`). Aucune AppImage n'est
  publiée — le backend AppImage est cassé en amont dans Briefcase
  (voir le CHANGELOG).

Aucune installation de Python n'est requise.

### Options de l'installateur Windows

L'assistant MSI se parcourt ainsi : **licence → périmètre d'installation →
dossier → options d'installation → installation**.

- **Périmètre d'installation** — l'assistant demande une installation
  *par utilisateur* (aucun droit admin, que pour vous) ou *par machine*
  (tous les utilisateurs, nécessite les privilèges Administrateur locaux).
- **Ajouter ProFiles au PATH** — cochée par défaut. Permet de lancer
  \`profiles --headless\` (et les autres modes CLI) depuis n'importe quel
  *nouveau* terminal, sans configuration. Décochez-la si vous préférez ne
  pas modifier le PATH. Une entrée dans le menu Démarrer **et un
  raccourci bureau** sont toujours créés.
- **Page de fin** — une case *Launch ProFiles* cochée par défaut, plus des
  liens vers la [documentation](../README.md) et les
  [nouveautés](../CHANGELOG.md).

Les installations silencieuses continuent de fonctionner et ajoutent
ProFiles au PATH par défaut :

\`\`\`bat
:: installation silencieuse (PATH inclus par défaut)
msiexec /i ProFiles-<version>.msi /qn

:: installation silencieuse sans modification du PATH
msiexec /i ProFiles-<version>.msi /qn OPTION_ADD_TO_PATH=0
\`\`\`

La désinstallation (via *Paramètres → Applications* ou \`msiexec /x\`) retire
l'entrée de PATH ajoutée par l'installateur ainsi que les deux raccourcis —
vos configurations \`.profiles\` et vos journaux restent intacts.

## Méthode 2 : Installation en une ligne (Développeurs)

Nécessite Python 3.11+.

\`\`\`bash
# Variante A — depuis une wheel de release GitHub (prioritaire : pas encore sur PyPI)
uv tool install profiles-app --from <url-de-la-wheel>

# équivalent pipx
pipx install <url-de-la-wheel>

# Variante B — depuis PyPI (une fois publié)
uv tool install profiles-app
\`\`\`

Mise à jour : \`uv tool upgrade profiles-app\`.

## Méthode 3 : Installation avec l'Assistant

ProFiles inclut un assistant d'installation interactif qui guide l'utilisateur à travers le processus.

### Étapes

1. **Lancer l'assistant**

   \`\`\`bash
   python install.py
   \`\`\`

2. **Choisir la cible d'installation**

   L'assistant propose deux options :

   - **[1] New Virtual Environment (.venv)** — Environnement isolé (recommandé)
   - **[2] System Python** — Installation système globale (nécessite des permissions)

   \`\`\`
   Select your preference: 1
   \`\`\`

3. **Choisir le mode de travail**

   - **[1] Standard** — Installation prête à l'emploi
   - **[2] Development** — Install modifiable + suite complète de développement

   \`\`\`
   Select your workflow: 1
   \`\`\`

4. **Confirmer l'installation**

   \`\`\`
   Ready to proceed? (y/n): y
   \`\`\`

5. **Créer un raccourci bureau (Windows)**

   \`\`\`
   Create a desktop shortcut for quick access? (y/n): y
   \`\`\`

### Résultat

L'assistant affiche les commandes de démarrage rapide :

\`\`\`
✨ ProFiles successfully installed!

Quick Start:
1. Activate venv:    .venv\\Scripts\\activate
2. Lancer le logiciel : profiles        (interface web dans la fenêtre de bureau)
3. Headless mode:    profiles --headless
4. Run as module:    python -m profiles
\`\`\`

---

## Méthode 4 : Installation Manuelle

### 1. Créer un environnement virtuel (recommandé)

\`\`\`bash
python -m venv .venv
\`\`\`

### 2. Activer l'environnement virtuel

**Windows :**

\`\`\`bash
.venv\\Scripts\\activate
\`\`\`

**Linux/macOS :**

\`\`\`bash
source .venv/bin/activate
\`\`\`

### 3. Installer les dépendances

**Mode Standard :**

\`\`\`bash
pip install -e .
\`\`\`

**Mode Développement :**

\`\`\`bash
pip install -e ".[dev]"
\`\`\`

### 4. Vérifier l'installation

\`\`\`bash
python -m profiles --help
\`\`\`

---

## Build du Frontend Web

ProFiles inclut un frontend web React qui est automatiquement buildé lors de l'installation.

### Avec npm installé

Si Node.js et npm sont installés sur votre système, le frontend web sera build automatiquement :

\`\`\`bash
pip install .
# Building web frontend...
# SUCCESS: Web build successful.
\`\`\`

### Sans npm

Si npm n'est pas installé, ProFiles utilisera une version pré-buildée du frontend :

\`\`\`bash
pip install .
# WARNING: npm not found. Using pre-built web assets.
\`\`\`

Pour avoir la dernière version du frontend, installez Node.js depuis https://nodejs.org.

### Rebuild Manuel

Pour rebuild le frontend après des modifications :

\`\`\`bash
python -m profiles.web.build --force
\`\`\`

---

## Dépendances

### Dépendances principales

- \`pywebview\` + \`fastapi\`/\`uvicorn\` — backend web de l'interface graphique (par défaut)

Ces dépendances sont déclarées dans \`pyproject.toml\` et installées automatiquement avec \`pip install .\`.

### Dépendances de développement (optionnel)

Les dépendances de développement sont installées avec \`pip install -e ".[dev]"\` :

- \`ruff\` — Formater et linter Python
- \`pylint\` — Analyse statique du code
- \`pytest\` — Framework de test
- \`pytest-cov\` — Couverture de code
- \`pre-commit\` — Hooks pre-commit

---

## Commandes de Développement

### Formatage du code

\`\`\`bash
ruff format .
\`\`\`

### Vérification linting

\`\`\`bash
ruff check .
ruff check --fix .
\`\`\`

### Analyse Pylint

\`\`\`bash
pylint src/profiles
\`\`\`

### Exécution des tests

\`\`\`bash
pytest
pytest --cov=src/profiles --cov-report=term-missing
\`\`\`

### Hooks pre-commit

\`\`\`bash
# Installer les hooks
pre-commit install

# Exécuter manuellement
pre-commit run --all-files
\`\`\`

---

## Configuration Post-Installation

### 1. Générer le fichier de configuration

\`\`\`bash
python -m profiles --init
\`\`\`

Cela crée un fichier \`.profiles\` dans le répertoire courant avec les paramètres par défaut.

Vous pouvez aussi ignorer cette étape : au **premier lancement depuis le
menu Démarrer** (ou tout lanceur exécuté sans dossier de projet), ProFiles
propose de créer la configuration dans \`~/.profiles/.profiles\` — le même
dossier que \`profiles.log\` — et chaque lancement suivant charge
automatiquement ce défaut par utilisateur. Les lancements en terminal dans
un projet continuent de proposer le \`.profiles\` du projet.

Sur macOS, les lancements depuis le Finder ou le Dock n'héritent d'aucun
répertoire de travail : ProFiles adopte donc le **dossier de la fenêtre
Finder au premier plan** comme dossier de lancement. Ouvrez le dossier du
projet avant de lancer pour proposer son \`.profiles\` ; lorsque ce dossier ne
porte aucune information de lancement (volume DMG monté, \`/Applications\`,
dossier personnel…), la proposition par utilisateur s'applique. Avec un
dossier ordinaire sans rapport au premier plan, c'est ce dossier qui est
proposé — fermez la fenêtre ou utilisez le bouton **Home** du sélecteur
pour cibler \`~/.profiles\`.

### 2. Personnaliser la configuration

Éditez le fichier \`.profiles\` pour adapter :

- Répertoire de recherche
- Extensions de fichiers
- Filtres de recherche
- Couleurs de lignes
- Paramètres par machine

Voir [Configuration .profiles](./configuration-profile.fr.md) pour les détails.

---

## Modes d'Utilisation

### Mode Web (par défaut)

\`\`\`bash
python -m profiles
\`\`\`

ou

\`\`\`bash
profiles
\`\`\`

Démarre le serveur FastAPI et ouvre l'interface web React dans une fenêtre de bureau PyWebView.

### Mode Navigateur (serveur seul)

\`\`\`bash
python -m profiles --server-only
\`\`\`

Exécute le serveur FastAPI sans fenêtre de bureau — ouvrez \`http://<hôte>:8088\` depuis n'importe quel navigateur.

### Mode Sans Interface (CLI)

\`\`\`bash
python -m profiles --headless
\`\`\`

### Spécifier un fichier de configuration

\`\`\`bash
python -m profiles --config /chemin/vers/.profiles
\`\`\`

### Régénérer le fichier de configuration

\`\`\`bash
python -m profiles --init
\`\`\`

---

## Meilleures Pratiques

### Flux de Travail de Développement

1. **Toujours utiliser un environnement virtuel** pour l'isolation
2. **Installer en mode modifiable** pour le développement : \`pip install -e ".[dev]"\`
3. **Exécuter les hooks pre-commit** avant chaque commit : \`pre-commit run --all-files\`
4. **Maintenir la qualité du code** : Garder le score Pylint au-dessus de 8.0
5. **Écrire des tests** pour les nouvelles fonctionnalités : Viser >85% de couverture

### Déploiement en Production

1. **Utiliser l'installation standard** : \`pip install -e .\`
2. **Tester en environnement isolé** avant déploiement
3. **Documenter la configuration** dans le fichier \`.profiles\`
4. **Créer un raccourci bureau** pour un accès facile
5. **Vérifier le mode headless** fonctionne pour les scripts automatisés

### Checklist de Qualité du Code

Avant de commettre des modifications :

- [ ] Exécuter \`ruff format .\` pour formater le code
- [ ] Exécuter \`ruff check --fix .\` pour corriger les problèmes de linting
- [ ] Exécuter \`pylint src/profiles\` et vérifier le score > 8.0
- [ ] Exécuter \`pytest\` pour s'assurer que tous les tests passent
- [ ] Vérifier la couverture de test : \`pytest --cov=src/profiles\`
- [ ] Supprimer tous les commentaires \`TODO\` ou les documenter
- [ ] Ajouter des indices de type pour les nouvelles fonctions publiques
- [ ] Ajouter des docstrings pour les APIs publiques

---

## Utilisation Avancée

### Mode Headless pour l'Automatisation

ProFiles peut s'exécuter sans interface graphique pour les flux de travail automatisés :

\`\`\`bash
# Mode headless de base
python -m profiles --headless

# Avec configuration spécifique
python -m profiles --headless --config /chemin/vers/.profiles

# Utilisation programmatique
from profiles.core.scanner import scan_and_process
from profiles.core.actions import launch_selected_file

# Scanner un répertoire
results = scan_and_process(
    directory="/chemin/vers/rep",
    extension=".lnk",
    recursive=True,
    filter_text=""
)

# Lancer le premier résultat
if results:
    result = launch_selected_file(
        directory="/chemin/vers/rep",
        filename=results[0].filename,
        release="v1.0",
        username="automatisation"
    )
    print(f"Statut de lancement : {result.status}")
\`\`\`

### Interfaces Personnalisées

La couche principale de ProFiles est indépendante de l'interface graphique. Vous pouvez créer des interfaces personnalisées :

\`\`\`python
# Exemple CLI
from profiles.core import config_service, scanner, actions

# Sélection automatique de configuration
config_dir = config_service.auto_select_directory(None, "mon-ordinateur")

# Scanner les fichiers
results = scanner.scan_and_process(
    directory=config_dir, extension=".lnk", recursive=True, filter_text=""
)

# Afficher les résultats
for file in results:
    print(f"{file.filename} - {file.version}")
\`\`\`

Voir [AGENTS.md](../AGENTS.md) pour les détails de l'architecture.

---

## Guide de Dépannage Détaillé

### Problème : L'assistant échoue à installer les dépendances

**Symptômes** : L'installation s'arrête avec une erreur d'installation de dépendances.

**Diagnostic** :
- Problèmes de connectivité réseau
- Corruption du cache pip
- Problèmes de permissions

**Solution** :
\`\`\`bash
# Vider le cache pip
pip cache purge

# Installer les dépendances directement
pip install -e .

# Exécuter l'installateur à nouveau
python install.py

# Ou installer avec sortie détaillée
pip install -v -e .
\`\`\`

### Problème : Commande \`profiles\` non trouvée

**Symptômes** : La commande n'est pas reconnue après l'installation.

**Diagnostic** :
- Environnement virtuel non activé
- Script non dans le PATH
- Installation échouée silencieusement

**Solution** :
\`\`\`bash
# Vérifier l'installation
pip show profiles

# Vérifier l'emplacement du script
# Windows :
.venv\\Scripts\\profiles.exe --help

# Linux/macOS :
.venv/bin/profiles --help

# Ajouter au PATH (Linux/macOS)
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
\`\`\`

### Problème : Permission refusée sur installation système

**Symptômes** : Erreurs de permission lors de l'installation sans environnement virtuel.

**Diagnostic** :
- Écriture dans Python système nécessite des privilèges admin
- L'utilisateur n'a pas les permissions d'écriture

**Solution** :

**Option 1 : Utiliser un environnement virtuel (recommandé)**
\`\`\`bash
python -m venv .venv
.venv\\Scripts\\activate  # Windows
source .venv/bin/activate  # Linux/macOS
pip install -e .
\`\`\`

**Option 2 : Utiliser l'installation utilisateur**
\`\`\`bash
pip install --user -e .
\`\`\`

**Option 3 : Utiliser les privilèges administrateur**
\`\`\`bash
# Windows (Exécuter en tant qu'Administrateur)
pip install -e .

# Linux/macOS
sudo pip install -e .
\`\`\`

### Problème : Interface graphique ne s'affiche pas

**Symptômes** : L'application démarre mais aucune fenêtre n'apparaît, ou erreur PyWebView.

**Diagnostic** :
- Le backend **web** (par défaut) requiert PyWebView et un moteur web (Edge WebView2 sous Windows)
- Environnement d'affichage non défini (sessions distantes Linux)
- Transfert X11 non activé

**Solution** :

**Windows** : PyWebView utilise le moteur Edge WebView2, inclus avec Windows 10/11. Réinstallez Python/WebView2 si nécessaire.

**Linux** (dépendances PyWebView/WebKit) :
\`\`\`bash
# Ubuntu/Debian
sudo apt-get install libwebkit2gtk-4.1-dev      # fenêtre de bureau PyWebView
\`\`\`

Consultez le [guide d'installation pywebview](https://pywebview.readthedocs.io/guide/installation.html) pour les autres distributions.

**SSH à distance** : Préférez \`ProFiles --server-only\` et un navigateur sur votre machine au lieu du transfert X11 :
\`\`\`bash
ssh user@host
ProFiles --server-only   # puis ouvrez http://<hôte>:8088 en local
\`\`\`

### Problème : Fichier de configuration non trouvé

**Symptômes** : ProFiles utilise les valeurs par défaut au lieu de la configuration personnalisée.

**Diagnostic** :
- Fichier \`.profiles\` au mauvais emplacement
- Nom de fichier incorrect (sensible à la casse sur Unix)
- Problème de permissions de fichier

**Solution** :
\`\`\`bash
# Vérifier le répertoire courant
pwd  # Linux/macOS
cd   # Windows

# Vérifier si le fichier existe
ls -la .profiles  # Linux/macOS
dir .profiles     # Windows

# Utiliser le chemin explicite
python -m profiles --config /chemin/complet/vers/.profiles
\`\`\`

### Problème : Scan lent sur les grands répertoires

**Symptômes** : L'interface se fige ou prend plusieurs minutes pour scanner.

**Diagnostic** :
- Scan récursif sur une très grande arborescence de répertoires
- Aucun motif d'exclusion configuré
- Latence du lecteur réseau

**Solution** :
\`\`\`yaml
# Dans le fichier .profiles
defaults:
  # Exclure les répertoires courants volumineux
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj, Debug, Release]

  # Limiter les extensions
  extensions: [.lnk, .pdf]

  # Ou limiter la profondeur initialement (1 = répertoire sélectionné uniquement)
  max_search_depth: 1
\`\`\`

---

## Optimisation des Performances

### Pour les Grands Projets (>10 000 fichiers)

1. **Limiter la profondeur de scan (1 = répertoire sélectionné uniquement)** :
   \`\`\`ini
   max_search_depth = 1
   \`\`\`

2. **Exclure les répertoires inutiles** :
   \`\`\`ini
   search_exclude_dirs = .git, __pycache__, node_modules, build, dist
   \`\`\`

3. **Limiter les extensions de fichiers** :
   \`\`\`ini
   extensions = .lnk  # Scanner uniquement les types spécifiques
   \`\`\`

4. **Utiliser un répertoire de recherche spécifique** :
   \`\`\`ini
   search_dir = /chemin/vers/production/dossier_specifique  # Portée plus étroite
   \`\`\`

### Utilisation Mémoire

ProFiles utilise l'insertion par morceaux pour les grandes listes de fichiers. Si vous rencontrez des problèmes de mémoire :

- Réduire la profondeur récursive
- Augmenter la taille des morceaux dans le code (avancé)
- Utiliser des motifs de filtre pour limiter les résultats

---

## Désinstallation Complète

### Suppression Complète

**1. Désinstaller le package** :
\`\`\`bash
pip uninstall profiles-app
\`\`\`

**2. Supprimer l'environnement virtuel** :
\`\`\`bash
# Windows
rmdir /s .venv

# Linux/macOS
rm -rf .venv
\`\`\`

**3. Supprimer le fichier de configuration** :
\`\`\`bash
# Windows
del .profiles

# Linux/macOS
rm .profiles
\`\`\`

**4. Supprimer le raccourci bureau** (Windows) :
- Clic droit sur le raccourci sur le bureau
- Sélectionner "Supprimer"

**5. Supprimer les fichiers installés** (installation système) :
\`\`\`bash
pip uninstall profiles-app
# Supprimer manuellement si nécessaire
rm -rf ~/.local/lib/python3.11/site-packages/profiles*
\`\`\`

---

## Vérification et Tests

### Vérification Post-Installation

Après l'installation, vérifiez que tout fonctionne :

\`\`\`bash
# 1. Vérifier l'installation du package
pip show profiles

# 2. Vérifier le lancement GUI
python -m profiles --help

# 3. Tester le mode headless
python -m profiles --headless

# 4. Exécuter les tests unitaires
pytest

# 5. Vérifier la qualité du code
pylint src/profiles
ruff check .
\`\`\`

### Sortie Attendue

**\`pip show profiles\`** :
\`\`\`
Name: profiles
Version: 1.0.0
Summary: Python MuTool Project Launcher
Location: c:\\Git\\GitLab-ST\\profiles\\src
Editable: true
\`\`\`

**\`python -m profiles --help\`** :
\`\`\`
usage: profiles [-h] [--config CONFIG] [--headless] [--init] [--server-only]
                [--no-config-propose] [file]

ProFiles - Python MuTool Project Launcher

options:
  -h, --help       show this help message and exit
  --config CONFIG  Path to configuration file
  --headless       Run without GUI
  --server-only    Run local FastAPI server only (no desktop window, browser/PWA)
  --init           Generate starter configuration file
\`\`\`

---

## Support et Ressources

### Documentation

- **Configuration** : [configuration-profile.fr.md](./configuration-profile.fr.md)
- **Architecture** : [AGENTS.md](../AGENTS.md)
- **README** : [README.md](../README.md)

### Ressources de Développement

- **Code Source** : \`src/profiles/\`
- **Tests** : \`tests/\`
- **Exemples** : Voir les fichiers de test pour des exemples d'utilisation

### Obtenir de l'Aide

1. **Consulter la documentation** dans le dossier \`docs/\`
2. **Examiner les journaux d'erreur** dans les journaux de l'application
3. **Exécuter les tests** pour vérifier l'installation : \`pytest -v\`
4. **Vérifier les informations système** : \`python -m profiles --headless\`

---

## Informations de Version

- **Python** : 3.11+
- **Interface Web (par défaut)** : React + TypeScript + Vite PWA, servie par FastAPI (port 8088), fenêtre de bureau via PyWebView
- **Node.js/npm** : Optionnel — nécessaire uniquement pour reconstruire le frontend (\`python -m profiles.web.build --force\`)
- **Rich** : Requis pour l'assistant CLI
- **Licence** : Voir le fichier \`LICENCE\`

---

## Désinstallation

### Avec pip

\`\`\`bash
pip uninstall profiles-app
\`\`\`

### Supprimer l'environnement virtuel

\`\`\`bash
rmdir /s .venv        # Windows
rm -rf .venv          # Linux/macOS
\`\`\`

### Supprimer le fichier de configuration

\`\`\`bash
rm .profiles          # Linux/macOS
del .profiles         # Windows
\`\`\`

---

## Structure du Projet

\`\`\`
profiles/
├── src/
│   └── profiles/
│       ├── core/           # Logique métier partagée
│       ├── server/         # Backend FastAPI (API REST)
│       ├── web/            # Frontend React + TypeScript + Vite PWA
│       ├── desktop/        # Fenêtre de bureau PyWebView & cycle de vie serveur
│       ├── utils/          # Fonctions utilitaires
│       ├── app.py          # Cycle de vie application
│       └── config.py       # Configuration
├── tests/                  # Tests unitaires
├── docs/                   # Documentation
├── install.py              # Assistant d'installation
├── pyproject.toml          # Configuration package
└── .profiles               # Configuration utilisateur
\`\`\`

---

## Support

Pour toute question ou problème, consultez :

- Documentation complète dans le dossier \`docs/\`
- Fichier \`README.md\` à la racine du projet
- Code source dans \`src/profiles/\`
`},{path:"configuration-profile.en.md",group:"guides",pairId:"configuration-profile",lang:"en",title:".profiles Configuration File",content:`# .profiles Configuration File

> 🏠 **[Documentation Home](./README.md)** | 
> 📦 **[Installation](./installation-guide.en.md)** | 
> ⚙️ **Configuration** | 
> 🔧 **[Hooks](./hooks-guide.en.md)** | 
> 📊 **[Dynamic Columns](./columns-guide.en.md)** | 
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)** | 
> 🇫🇷 **[Version Française](./configuration-profile.fr.md)**

---

## Overview

The \`.profiles\` file is a **YAML-format** configuration file that customizes ProFiles's behavior. This file is searched for starting from the current working directory (CWD) and descending into subdirectories. The first match found is used. The CWD tree is skipped when the CWD carries no launch information — a Start-Menu/launcher start inherits \`System32\`, the home folder, the interpreter/app install directory, or a mounted-volume root (e.g. running the app from a macOS DMG) — and the per-user default \`~/.profiles/.profiles\` is loaded when it exists instead.

If no \`.profiles\` file is found:

- In interactive mode (web UI, desktop or browser): ProFiles proposes to create a default configuration file — in the project folder for a terminal launch, in \`~/.profiles\` for a launcher-style launch
- In headless mode: ProFiles uses default values identical to those presented in this document

## Creating the Configuration File

### Method 1: Automatic Proposal (Interactive Mode)

On first launch in interactive mode (web UI in the PyWebView shell or browser), if no \`.profiles\` file is found, ProFiles proposes to create a default configuration file in the current working directory. When that directory carries no launch information (a Start-Menu shortcut, a launcher with an empty "Start in" field, a Finder/dock launch), the proposal targets \`~/.profiles/.profiles\` instead — the same folder as \`profiles.log\` — so nothing is ever written into a system directory, and every later launch loads that per-user default automatically.

On macOS, Finder and Dock launches inherit no working directory, so ProFiles adopts the **front Finder window's folder** as the launch folder: with a project folder open, the proposal targets that project; with an unrelated but ordinary folder frontmost (for example the one holding the DMG installer), that folder is proposed instead. Close unrelated windows before launching, or click the picker's **Home** button to target \`~/.profiles\`.

### Method 2: Command Line

\`\`\`bash
python -m profiles --init
\`\`\`

This command creates a \`.profiles\` file with default values in the current working directory. The same starter content is also available in the web UI via the configuration editor's **New** button (see [Configuration Editor](#configuration-editor-web-ui)).

The generated starter substitutes two placeholders at creation time: \`{cwd}\` — the directory the file is created for — and \`{home}\` — the current user's home folder, written with forward slashes on every OS. Both become real absolute paths in the generated file.

### Method 3: Manual Creation

Create a file named \`.profiles\` in your working directory and copy the template content below into it.

## File Structure

The file uses standard **YAML format** with hierarchical keys. All keys are **case-insensitive**.

### Top-Level Keys

- \`version\` — Configuration schema version (currently \`1\`)
- \`defaults\` — Global configuration inherited by all machine-specific configs
- \`columns\` — Dynamic column definitions for filename metadata extraction
- \`hooks\` — Execution hooks for file launches (before/after/confirm/abort/instead)
- \`configs\` — Machine-specific configurations (named dictionary)

---

## \`defaults\` Section — Global Configuration

This section defines default parameters applicable to all machines.

### Parameters

| Key                   | Type               | Default              | Description                                                                                                                                                       |
| --------------------- | ------------------ | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| \`title\`               | string             | \`""\`                 | Custom title appended to main window                                                                                                                              |
| \`gui_auto_launch\`     | bool               | \`true\`               | Show GUI on \`python -m profiles\`                                                                                                                                |
| \`close_after_execute\` | bool               | \`false\`              | Close window after successful launch                                                                                                                              |
| \`theme\`               | enum               | \`"auto"\`             | UI theme: \`"light"\`, \`"dark"\`, or \`"auto"\` (Material Design 3; the web UI resolves \`"auto"\` and unknown values to dark)                                                                                                       |
| \`language\`            | enum               | \`"en"\`               | GUI language: \`"en"\` (English) or \`"fr"\` (French); toggled from the status-bar language button (cycles en → fr → en)                                                  |
| \`search_dir\`          | string             | \`""\`                 | Default search directory for Directory field                                                                                                                      |
| \`extensions\`          | array of strings   | \`[All, .lnk]\`        | Extension combobox presets — merged with per-config \`extensions\` (per-config items first)                                                                         |
| \`filters\`             | array of strings   | \`["", PROD, DEV]\` | Filter combobox presets ("" = show all files)                                                                                                                     |
| \`row_colors\`          | array of objects   | \`[]\`                 | Generic row-coloring rules applied to ALL configurations. Each object has \`pattern\` (string) and \`color\` (#RRGGBB)                                                |
| \`search_exclude_dirs\` | array of strings   | \`[.git]\`             | Directory basenames (case-insensitive glob patterns) skipped during recursive scan. Supports \`*\`, \`?\`, \`[seq]\` wildcards (\`*tmp\`, \`node_modules\`, \`Debug*\`, etc.). Per-config entries are merged (per-config first). |
| \`search_exclude_files\` | array of strings | \`[]\`                 | File basenames (case-insensitive glob patterns) skipped during scan. Applies to recursive AND non-recursive scans. Same wildcard syntax as \`search_exclude_dirs\` (\`*backup*\`, \`~$*\`, \`*.tmp\`). Per-config entries are merged (per-config first). |
| \`max_search_depth\`    | integer            | \`10\`                 | Maximum scan depth (1 = selected directory only; N = N levels below the root; ∞ = unlimited). Drives the UI Depth dropdown (options 1 to max(configured, 25), plus ∞) |
| \`verbose\`             | enum               | \`"INFO"\`             | Logging verbosity: \`"DEBUG"\` | \`"INFO"\` | \`"WARNING"\` | \`"ERROR"\` | \`"CRITICAL"\`                                              |
| \`scan_metrics\`        | bool               | \`false\`              | Log performance metrics after each scan                                                                                                                           |

### Accepted Boolean Values

YAML standard: \`true\` / \`false\` / \`yes\` / \`no\` / \`1\` / \`0\` / \`on\` / \`off\`

### Example \`defaults\` Configuration

\`\`\`yaml
defaults:
  title: "My Project"
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  language: en
  search_dir: "C:/Users/YourName/Workspace"
  extensions: [All, .lnk, .pdf, .docx]
  filters: ["", PROD, DEV, DEV]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, __pycache__, node_modules]
  search_exclude_files: ["*backup*", "~$*", "*.tmp"]
  verbose: INFO
  scan_metrics: false
\`\`\`

### Glob Exclusion (\`search_exclude_dirs\` / \`search_exclude_files\`)

Both keys accept case-insensitive glob patterns with \`*\`, \`?\`, \`[seq]\` wildcards (via Python's \`fnmatch\`).

| Key | Scope | Default | Example |
| --- | --- | --- | --- |
| \`search_exclude_dirs\` | Directory basenames skipped during **recursive** scan | \`.git\` | \`node_modules\`, \`Debug*\`, \`*tmp\` |
| \`search_exclude_files\` | File basenames skipped during scan (**recursive and non-recursive**) | \`""\` | \`*backup*\`, \`~$*\`, \`*.tmp\` |

> **⚠️ Always quote globs in YAML** : an unquoted list item starting with \`*\` (e.g. \`[*backup*, *.tmp]\`) is parsed as a YAML **alias**, not a string — the file fails to load with \`found undefined alias 'backup*'\`. Write \`["*backup*", "*.tmp"]\` instead. The same rule applies to any value starting with \`*\`.

**Per-configuration merging**: both keys merge with their \`defaults\` list — per-config patterns come first, then default patterns not already present, so both sets apply.

---

## \`configs\` Section — Per-Machine Configurations

This section is a dictionary where each key is a named configuration. ProFiles auto-selects the configuration whose \`match\` criteria matches the local runtime environment. All three criteria participate in selection — whenever a configuration file is launched or loaded into the running instance, not only at process startup: hostname, IP, and path (see the [\`match\` field](#match-field) below).

Matching uses **OR logic**: if any pattern in any \`match\` field matches, the configuration is selected. Patterns support glob wildcards (\`*\`, \`?\`, \`[seq]\`) and regex (prefix with \`re:\`). Matching is case-insensitive.

A configuration with \`match.hostname: ["*"]\` matches every machine — place it **LAST** so it doesn't shadow specific hostnames. A configuration with **no** \`match\` block never matches; it is the fallback when no other configuration matches, and only if it is **FIRST**.

Configurations can \`extend\` another configuration to inherit settings. Lists are merged: local items first, then inherited items not already present.

### Parameters

| Key           | Type               | Required | Description                                                       |
| ------------- | ------------------ | -------- | ----------------------------------------------------------------- |
| \`extends\`     | string             | No       | Name of another config to inherit from                           |
| \`match\`       | object             | No       | Auto-selection criteria (see below)                              |
| \`scan\`        | string or array    | No       | Directory path(s) to scan for this machine. Single string is auto-coerced to a list. A list with more than one folder appears as a group entry in the Directory field (see [Multi-Folder Configurations in the Directory Field](#multi-folder-configurations-in-the-directory-field)). |
| \`extensions\`  | array of strings   | No       | Per-station Extension presets — merged with \`defaults.extensions\` (per-config items first)  |
| \`filters\`     | array of strings   | No       | Per-station Filter presets — merged with \`defaults.filters\` (per-config items first)        |
| \`row_colors\`  | array of objects   | No       | Configuration-specific coloring rules. APPENDED to \`defaults.row_colors\` and checked first |
| \`search_exclude_files\` | array of strings | No | Per-station file exclusion patterns. Merged with \`defaults.search_exclude_files\` (per-config items first). Same wildcard syntax. |
| \`search_exclude_dirs\` | array of strings | No | Per-station directory exclusion patterns (merged with \`defaults.search_exclude_dirs\`, per-config items first). |
| \`max_search_depth\`    | integer            | No       | Per-station maximum scan depth override (1 = selected directory only; N = N levels below it; default 10). For a home-folder root keep it at 2 and exclude \`AppData\` (Windows) / \`Library\` (macOS). Drives the UI Depth dropdown. |

### \`match\` Field

The \`match\` field is an object with three optional list properties. Any single match in any field is sufficient (OR logic):

| Sub-key   | Type           | Description                                                                 |
| --------- | -------------- | --------------------------------------------------------------------------- |
| \`hostname\` | list of strings | Glob/regex patterns matched against the machine's hostname (case-insensitive) |
| \`ip\`       | list of strings | Glob/regex patterns matched against the machine's outbound IP address (case-insensitive). The IP is probed only when some configuration declares an \`ip\` criterion |
| \`path\`     | list of strings | Glob/regex patterns for paths that must exist on the machine — matched against the configured scan folders, \`search_dir\` and the working directory (cross-platform normalized). Also matched against the directory being selected in the UI |

**Pattern syntax:**
- **Glob**: \`WORKSTATION-*\`, \`10.0.0.*\`, \`/projects/*\` — uses \`fnmatch\` with case-insensitive matching
- **Regex**: Prefix with \`re:\` — e.g. \`re:^192\\.168\\.\\d+\\.\\d+$\`, \`re:^/projects/.*$\`
- **Path normalization**: Paths are normalized via \`os.path.normpath\` + \`os.path.expanduser\`, with backslashes converted to forward slashes for cross-platform matching

> **\`path\` at selection time**: a \`path\` criterion matches when one of its patterns matches a path that actually exists on this machine — one of the configuration's scan folders, \`search_dir\`, or the working directory. This lets a per-machine config select itself on the machine where its folders exist, even when hostnames are not distinctive.

### Example Per-Machine Configuration

\`\`\`yaml
configs:
  base:
    match:
      hostname: ["*"]
    scan: "C:/Users/YourName/Workspace"
    extensions: [All, .lnk]
    filters: ["", PROD]
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"

  production:
    extends: base
    match:
      hostname: ["WORKSTATION-01", "re:^WORKSTATION-\\\\d+$"]
      ip: ["192.168.1.100", "10.0.0.*"]
      path: ["/projects/engineering", "re:^/data/.*$"]
    scan:
      - "Z:/Projects/Engineering/station1"
      - "Z:/Projects/Shared"
    extensions: [.pdf, .docx, .lnk, .xlsx]
    filters: [tmp, dev, prod]
    row_colors:
      - pattern: PROD
        color: "#1565C0"
      - pattern: DEV
        color: "#757575"
    search_exclude_files: ["*draft*", "*.bak"]
\`\`\`

### Multi-Folder Configurations in the Directory Field

The web UI's Directory field lists one entry per scan root, plus a **group entry** for every configuration whose \`scan:\` list holds more than one folder:

- **Group entry** — displayed as \`📁 <name> — N folders\` (e.g. \`📁 production — 2 folders\` for the example above). Selecting it commits the configuration name and scans **all its folders in one merged pass**, with duplicate rows deduplicated across folders.
- **Missing folders** are named, never silent: if some of the folders do not exist, the scan runs on the existing ones and a warning lists the missing ones (\`2 of 5 folders do not exist: Z:/gone, ...\`). If **none** of the folders exists, the scan is refused with an explicit error (\`None of the 5 folders exists: ...\`).
- **Watch follows all folders**: enabling watch mode starts one watcher per existing folder of the selection. A folder that disappears degrades the watch with a warning naming it, while the remaining folders keep watching.
- **Individual folders stay selectable**: every folder of a group is also offered as its own 📄 path entry, so a single folder can still be scanned or watched alone.

At startup, a machine matching a multi-folder configuration lands on the group entry.

---

## Search Operators

The **Extension** and **Filter** fields are editable and accept Google-style expressions:

### Syntax

| Operator     | Symbol  | Example              | Description                       |
| ------------ | ------- | -------------------- | --------------------------------- |
| NOT          | \`-\`     | \`Prod -backup\`       | Rejects files containing "backup" |
| include      | \`+\`     | \`+Prod\`              | Explicit inclusion (= plain)      |
| OR           | \`OR\`    | \`Prod OR Dev\`        | Accepts either term               |
| exact phrase | \`"..."\` | \`"V2026.7"\`          | Literal substring in quotes       |
| implicit AND | space   | \`Production Program\` | Both terms must match             |

### Precedence (highest to lowest)

1. Quoted phrases → one literal term
2. \`-\` or \`+\` prefix → binds to immediately following term
3. Space (AND) → all terms in a group must match
4. OR → separates alternative groups

### Usage Examples

\`\`\`
# Files containing "Prod" but not "backup"
Prod -backup

# Files containing "Prod" or "Dev"
Prod OR Dev

# Files containing exactly "V2026.7"
"V2026.7"

# Files containing "Production" AND "Program"
Production Program
\`\`\`

### Attribute Operators (size, modified, created)

In the **Filter** field (and the web UI filter bar), a token shaped \`key:value\` with
a known key and a parseable value is evaluated against the file's \`stat\` snapshot.
Keys are \`size\`, \`size_bytes\` (aliases — same bytes), \`modified\` and \`created\`;
keys and units are **case-insensitive**. There is deliberately no \`path\` key: plain
terms already substring-match the display path. The **Extension** field matches
suffixes and has no attribute data, so an attribute-shaped term there is treated as
a literal substring. Quoted phrases (\`"size:>10mb"\`) are always literal, never
operators.

| Expression               | Meaning                                                                        |
| ------------------------ | ------------------------------------------------------------------------------ |
| \`size:>10mb\`             | Size strictly greater than 10 MB (binary units, 1 KB = 1024 B)                 |
| \`size:<500kb\`            | Size strictly less than 500 KB                                                 |
| \`size:1048576\`           | Size equal to the operand (bare magnitude = equality)                          |
| \`size:1kb..1mb\`          | Size range — inclusive on both ends                                            |
| \`modified:>2026-11-01\`   | Modified on or after the local midnight of that date (Nov 1 files match)       |
| \`modified:<2026-11-01\`   | Modified strictly before that local midnight (the whole day is excluded)       |
| \`modified:2026-11-01\`    | Modified during that local day (bare date)                                     |
| \`modified:today\`         | Modified during the local day of evaluation                                    |
| \`modified:<7d\`           | Modified **within the last 7 days** (recent files)                             |
| \`modified:>7d\`           | Modified **more than 7 days ago** (older files)                                |
| \`modified:1d..7d\`        | File age between 1 and 7 days — inclusive                                      |
| \`created:…\`              | Same grammar as \`modified\`, applied to the creation time (on Linux: inode-change time) |
| \`-size:>10mb\`            | Negation — flips the operator's outcome                                        |

> **⚠️ Duration reading (GNU-find style)** — a duration bounds the file's **age**,
> not its timestamp:
>
> - \`modified:<7d\` = age **less** than 7 days = modified **within the last 7 days** (recent files)
> - \`modified:>7d\` = age **greater** than 7 days = modified **more than 7 days ago** (old files)

**Operands** — sizes use binary units \`b\` \`kb\` \`mb\` \`gb\` \`tb\` (a plain number is
bytes; decimals floored to whole bytes), durations use units \`s\` \`m\` \`h\` \`d\` \`w\`
(decimals floored, e.g. \`<0.5d\` = 12 hours), dates are \`YYYY-MM-DD\` in local time
(a date denotes its local midnight; \`today\` anchors to the local midnight of
evaluation). Ranges \`a..b\` (no spaces) are inclusive at the named granularity;
each side resolves independently by its own kind.

**Fallback and composition** — malformed operators (\`size:abc\`, \`modified:>10mb\`,
a bare duration \`modified:7d\`, a broken range \`1..2..3\`) are not errors: they fall
back to literal substring matching. Composition follows the Google-style grammar
above (space = AND, \`OR\`, \`-term\`, \`+term\`), and date/duration comparisons read
the clock **at evaluation time**, so \`today\` and \`<7d\` stay honest in a long-lived
session. The web UI filter bar implements the identical grammar.

> **Performance** — a filter carrying at least one attribute operator makes each
> scan perform one \`stat\` per candidate file (executed in the parallel worker
> pool). A scan is fully stat-free only when the filter has no attribute operator
> **and** the \`columns:\` block has no attribute keyword — see
> [Dynamic Columns](./columns-guide.en.md).

---

## Row Coloring (\`row_colors\`)

Row coloring allows highlighting files based on their name.

### Syntax

\`\`\`
row_colors = PATTERN1:#HEX1, PATTERN2:#HEX2, ...
\`\`\`

- \`PATTERN\`: Substring to search for in filename (case-insensitive)
- \`#HEX\`: Hex color code in RRGGBB format

### Priority Rules

1. \`defaults\` rules are applied first (base)
2. \`configs\` rules are **appended** after
3. Per-config rules have priority (checked first)

### Example

\`\`\`yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"
      - pattern: PROD
        color: "#00FF00"
\`\`\`

In this example:

- Files containing "SPECIFIC" will be red (#FF0000) — priority
- Files containing "PROD" will be green (#00FF00) — priority
- Files containing "DEV" will be gray (#757575) — base

---

## CLI Command Lines

\`\`\`bash
# Interactive mode (reads .profiles)
python -m profiles

# Explicit configuration file
python -m profiles --config PATH/.profiles

# Headless mode (no GUI)
python -m profiles --headless

# Regenerate starter configuration file
python -m profiles --init
\`\`\`

The starter content written by \`--init\` is also available from the web UI: open the configuration editor (**Config** button in the status bar) and click **New** — see [Configuration Editor](#configuration-editor-web-ui).

---

## Configuration Editor (Web UI)

The web UI includes a built-in **YAML configuration editor** — no external editor required.

### Opening the Editor

Click the **Config** button in the status bar (bottom of the window). The editor opens fullscreen with the active configuration file's content.

> The editor header also carries an **Open in OS** button that hands the file to your system's default editor, if you prefer your own tooling.

### Toolbar

| Button       | Action                                                                                                                                              |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| **New**      | Load the starter configuration template (the same content \`--init\` writes to disk) into the editor. Unsaved edits are confirmed first.                |
| **Test**     | Validate the editor content in memory; any issues are listed without touching the session or the disk.                                               |
| **Revert**   | Discard edits and reload the file from disk (confirmed first when the editor is dirty).                                                              |
| **Save**     | Write the editor content to the active configuration file on disk. Hidden while the session runs a trial config with no file behind it.               |
| **Save As**  | Write the content to a **new** file (see below) — this also anchors the session to that file.                                                        |
| **Apply**    | Trial the editor content as the **session configuration** — in-memory only, nothing is written to disk.                                               |

Keyboard: \`Ctrl/Cmd+S\` saves when the file is anchored to disk; otherwise it falls back to **Apply**.

### The Two-Step Model: Apply vs Save

- **Apply** is a *session trial*: the text is parsed and becomes the live configuration immediately (directory, extensions, filters and theme are re-derived), but nothing is written to disk. The trial disappears on restart, and a **Reload** returns to the file on disk.
- **Save** (and **Save As**) *anchor* the text to a file: the file is written and the session switches to it. What you see in the editor is what the next launch will read.

### Compliance Gate (Save & Save As)

Saving runs a validation first. If issues are found, a dialog lists them and blocks the write until you choose:

- **Go back and fix** — returns to the editor with the issues listed above it;
- **Force save anyway** — writes the file despite the issues (the file will load with default values until they are fixed).

### Save As

- Allowed extensions: **\`.profiles\`** and **\`.profiles.yaml\`** (case-insensitive).
- If a file with the same name already exists in the chosen directory, a **Replace** confirmation is required before overwriting it.

---

## Advanced Configuration Examples

### Complete Multi-Machine Setup

\`\`\`yaml
defaults:
  title: Production Launch System
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  search_dir: /path/to/production/root
  extensions: [All, .lnk, .pdf, .docx, .xlsx]
  filters: ["", PROD, DEV, DEV, TMP]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
    - pattern: TEST
      color: "#FF6F00"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, Backup]

# Dynamic columns — a TOP-LEVEL \`columns:\` mapping, NOT a \`defaults:\` key
# (the defaults block ignores unknown keys, so \`columns:\`/\`column_widths:\`
# placed there would silently do nothing).
columns:
  File:
    name: File
    width: 500
    stretch: true
    match: ".*"
  Version:
    match: "[-_]V(\\\\d+(?:\\\\.\\\\d+)*)"
    width: 120
  Classification:
    match: type
    width: 150
  Date:
    match: date
    width: 100

configs:
  configuration_1:
    match:
      hostname: ["WORKSTATION-PROD-01"]
    scan: /path/to/production/station1
    extensions: [.lnk, .pdf]
    filters: ["", prod, specific]
    row_colors:
      - pattern: CRITICAL
        color: "#B71C1C"
      - pattern: PROD
        color: "#0D47A1"

  configuration_2:
    match:
      hostname: ["WORKSTATION-ENG-05"]
    scan: /path/to/engineering/tests
    extensions: [.lnk, .txt, .log]
    filters: ["", dev, test, debug]
    row_colors:
      - pattern: DEV
        color: "#4A148C"
      - pattern: TEST
        color: "#E65100"
      - pattern: DEBUG
        color: "#006064"

  configuration_3:
    match:
      hostname: ["*"]
    scan: /path/to/production
    extensions: [.lnk]
    filters: ["", PROD]
    row_colors: []
\`\`\`

### Minimal Production Setup

\`\`\`yaml
defaults:
  theme: dark
  row_colors:
    - pattern: PROD
      color: "#1565C0"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /path/to/production
    extensions: [.lnk]
\`\`\`

### Development Environment with Color Coding

\`\`\`yaml
defaults:
  theme: light
  row_colors:
    - pattern: DEV
      color: "#757575"
    - pattern: TEST
      color: "#FF6F00"
    - pattern: TMP
      color: "#BAC015"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /path/to/development/project
    extensions: [.lnk, .py, .sh]
    filters: ["", dev, test, tmp]
    row_colors:
      - pattern: FEATURE
        color: "#2E7D32"
      - pattern: BUG
        color: "#C62828"
      - pattern: REFACTOR
        color: "#6A1B9A"
\`\`\`

---

## Search Operator Deep Dive

### Complex Search Expressions

\`\`\`yaml
# Find production files, exclude backups, include specific version
  extensions: [.lnk]
  filters: ["Prod -backup +V2026.7"]

# Multiple alternatives with exact phrases
  filters: ['"Production Program" OR "Test Suite" -deprecated']

# Combine AND and OR logic
  filters: ['(Prod OR Dev) -tmp "V2026.*"']
\`\`\`

### Operator Precedence Examples

| Expression     | Meaning             | Matches                                                   |
| -------------- | ------------------- | --------------------------------------------------------- |
| \`Prod -backup\` | Prod AND NOT backup | \`prod_file.lnk\` ✅, \`prod_backup.lnk\` ❌                  |
| \`Prod OR Dev\`  | Prod OR Dev         | \`prod_file.lnk\` ✅, \`dev_file.lnk\` ✅, \`test_file.lnk\` ❌ |
| \`"V2026.7"\`    | Exact phrase        | \`file_V2026.7.lnk\` ✅, \`V2026.7_test.lnk\` ✅              |
| \`Prod Program\` | Prod AND Program    | \`prod_program.lnk\` ✅, \`prod_file.lnk\` ❌                 |

---

## Row Coloring Best Practices

### Color Palette Recommendations

| Category        | Hex Code          | Use Case            | Example Pattern      |
| --------------- | ----------------- | ------------------- | -------------------- |
| **Production**  | \`#1565C0\` (Blue)  | Production files    | \`PROD\`, \`PROD_\`      |
| **Development** | \`#757575\` (Gray)  | Development files   | \`DEV\`, \`DEV_\`        |
| **Testing**     | \`#FF6F00\` (Amber) | Test files          | \`TEST\`, \`TEST_\`      |
| **Temporary**   | \`#BAC015\` (Olive) | Temporary files     | \`TMP\`, \`TEMP\`        |
| **Critical**    | \`#B71C1C\` (Red)   | Critical production | \`CRITICAL\`, \`URGENT\` |
| **Feature**     | \`#2E7D32\` (Green) | Feature branches    | \`FEATURE\`, \`FEAT\`    |
| **Bug Fix**     | \`#C62828\` (Red)   | Bug fixes           | \`BUG\`, \`FIX\`         |

### Priority Resolution Example

\`\`\`yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: PROD
        color: "#0D47A1"
      - pattern: SPECIFIC
        color: "#FF0000"
\`\`\`

**Resolution order for file \`PROD_test.lnk\`:**

1. Check \`configs\` rules first → \`PROD:#0D47A1\` (darker blue) ✅
2. If no match, check \`defaults\` rules → \`PROD:#1565C0\` (standard blue)
3. Final: \`SPECIFIC:#FF0000\` (red) for files containing "SPECIFIC"

---

## Troubleshooting

### Issue: Configuration not applied

**Symptoms**: GUI shows default values instead of configured values.

**Diagnosis**:

1. Verify file location: \`.profiles\` must be in CWD or parent directories
2. Check file name: Must be exactly \`.profiles\` (hidden file on Unix)
3. Use explicit path: \`python -m profiles --config /path/to/.profiles\`

**Solution**:

\`\`\`bash
# Check if file exists
ls -la .profiles          # Linux/macOS
dir .profiles            # Windows

# Use explicit configuration
python -m profiles --config C:\\path\\to\\.profiles
\`\`\`

### Issue: Colors not applied correctly

**Symptoms**: Files appear with default colors instead of configured colors.

**Diagnosis**:

1. Check hex format: Must be \`#RRGGBB\` (7 characters including #)
2. Verify pattern matching: Pattern is case-insensitive substring match
3. Check priority: Per-config rules override global rules

**Solution**:

\`\`\`yaml
# ✅ CORRECT format
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

# ❌ WRONG formats (will be ignored)
  row_colors:
    - pattern: PROD
      color: "#1565C"
    - pattern: DEV
      color: "#75757  # Too short"
  row_colors:
    - pattern: PROD
      color: "1565C0"
    - pattern: DEV
      color: "757575  # Missing #"
  row_colors:
\`\`\`

### Issue: Extensions not matching

**Symptoms**: Files with expected extensions don't appear in results.

**Diagnosis**:

1. Extension field matches **full suffix** (no leading dot required)
2. Comparison is case-insensitive
3. "All" option shows all file types

**Solution**:

\`\`\`yaml
# Match .lnk files (both .lnk and .LNK — all equivalent)
  extensions: [All, .lnk, .LNK]

# Match multiple extensions
  extensions: [All, .lnk, .pdf, .docx, .xlsx]

# To match ALL files regardless of extension
  extensions: [All]
\`\`\`

### Issue: Recursive search too slow

**Symptoms**: Scanning takes a long time on large directory trees.

**Solution**:

\`\`\`yaml
defaults:
# Exclude common large directories
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj, Debug, Release, tmp]

# Or scan the selected directory only for the initial scan (Depth 1)
  max_search_depth: 1
\`\`\`

---

## Performance Tips

### Optimize Scan Speed

1. **Exclude unnecessary directories**:

   \`\`\`yaml
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj]
\`\`\`

2. **Limit file extensions**:

\`\`\`yaml
  extensions: [.lnk, .pdf]  # Only scan these types
\`\`\`

3. **Use specific search directory**:
\`\`\`yaml
  search_dir: /path/to/production/specific_folder  # Narrower scope
\`\`\`

### Memory Optimization

For very large directories (>10,000 files):

- Start with a shallow depth (Depth 1 — selected directory only)
- Use filter patterns to narrow results
- Consider splitting into multiple configuration sections

---

## FAQ

**Q: Can I have multiple \`.profiles\` files?**  
A: Yes, but only the first one found (from CWD upward) is used. Use \`--config\` for explicit selection.

**Q: How do I test a configuration without launching?**  
A: Use \`--headless\` mode: \`python -m profiles --headless --config path/.profiles\`

**Q: Can I use environment variables?**  
A: Not currently supported. Use absolute paths or configure per-machine sections.

**Q: What happens if two sections match?**  
A: The first matching section (by order in the \`configs\` dictionary) is used. The catch-all (\`match.hostname: ["*"]\`) should be last.

**Q: How do I reset to defaults?**  
A: Delete \`.profiles\` or run \`python -m profiles --init\` to regenerate. The same starter template can also be loaded into the web UI editor with **New**.

---

## Changelog

### Version 1.0 (Current)

- Full YAML-format configuration support
- Per-machine \`configs\` sections
- Row coloring with pattern matching
- Advanced search operators (-, +, OR, quotes)
- CLI flags for explicit configuration

### Planned Features

- Environment variable substitution
- Configuration validation tool
- Configuration import/export
`},{path:"configuration-profile.fr.md",group:"guides",pairId:"configuration-profile",lang:"fr",title:"Configuration .profiles",content:`# Configuration .profiles

> 🏠 **[Documentation Home](./README.md)** |
> 📦 **[Installation](./installation-guide.fr.md)** |
> ⚙️ **Configuration** |
> 🔧 **[Hooks](./hooks-guide.en.md)** |
> 📊 **[Colonnes Dynamiques](./columns-guide.fr.md)** |
> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)** |
> 🇬🇧 **[English Version](./configuration-profile.en.md)**

---

## Vue d'ensemble

Le fichier \`.profiles\` est un fichier de configuration au format **YAML** qui personnalise le comportement de ProFiles. Ce fichier est recherché en commençant depuis le répertoire courant (CWD) et en descendant dans les sous-répertoires. Le premier fichier trouvé est utilisé. La recherche dans l'arborescence du CWD est ignorée lorsque le CWD ne porte aucune information de lancement — un démarrage via le menu Démarrer/ lanceur hérite de \`System32\`, du dossier personnel, du répertoire d'installation de l'interpréteur/application ou de la racine d'un volume monté (par ex. l'application lancée depuis une image DMG macOS) — et le défaut par utilisateur \`~/.profiles/.profiles\` est chargé s'il existe.

Si aucun fichier \`.profiles\` n'est trouvé :
- En mode interactif (interface web, bureau ou navigateur) : ProFiles propose de créer un fichier de configuration par défaut — dans le dossier du projet pour un lancement en terminal, dans \`~/.profiles\` pour un lancement par lanceur
- En mode headless : ProFiles utilise des valeurs par défaut identiques à celles présentées dans ce document

## Création du fichier de configuration

### Méthode 1 : Proposition automatique (mode interactif)

Au premier lancement en mode interactif (interface web dans la fenêtre PyWebView ou dans le navigateur), si aucun fichier \`.profiles\` n'est trouvé, ProFiles propose de créer un fichier de configuration par défaut dans le répertoire courant. Lorsque ce répertoire ne porte aucune information de lancement (raccourci du menu Démarrer, lanceur avec un champ « Démarrer dans » vide, lancement depuis le Finder/dock), la proposition cible \`~/.profiles/.profiles\` — le même dossier que \`profiles.log\` — afin de ne jamais écrire dans un répertoire système ; chaque lancement suivant charge automatiquement ce défaut par utilisateur.

Sur macOS, les lancements depuis le Finder ou le Dock n'héritent d'aucun répertoire de travail : ProFiles adopte donc le **dossier de la fenêtre Finder au premier plan** comme dossier de lancement. Avec un dossier de projet ouvert, la proposition cible ce projet ; avec un dossier ordinaire sans rapport au premier plan (par exemple celui qui contient l'image DMG), c'est ce dossier qui est proposé. Fermez les fenêtres sans rapport avant de lancer, ou cliquez sur le bouton **Home** du sélecteur pour cibler \`~/.profiles\`.

### Méthode 2 : Commande ligne de commande

\`\`\`bash
python -m profiles --init
\`\`\`

Cette commande crée un fichier \`.profiles\` avec des valeurs par défaut dans le répertoire courant. Le même contenu starter est également disponible dans l'interface web via le bouton **New** de l'éditeur de configuration (voir [Éditeur de Configuration](#éditeur-de-configuration-interface-web)).

Le starter généré remplace deux espaces réservés à la création : \`{cwd}\` — le répertoire pour lequel le fichier est créé — et \`{home}\` — le dossier personnel de l'utilisateur courant, écrit avec des barres obliques sur tous les systèmes. Les deux deviennent des chemins absolus réels dans le fichier généré.

### Méthode 3 : Création manuelle

Créez un fichier nommé \`.profiles\` dans votre répertoire de travail et copiez-y le contenu du modèle ci-dessous.

## Structure du fichier

Le fichier utilise le format **YAML** avec des clés hiérarchiques. Toutes les clés sont **insensibles à la casse**.

### Clés de niveau supérieur

- \`version\` — Version du schéma de configuration (actuellement \`1\`)
- \`defaults\` — Configuration globale héritée par toutes les configurations spécifiques aux machines
- \`columns\` — Définitions des colonnes dynamiques pour l'extraction de métadonnées des noms de fichiers
- \`hooks\` — Hooks d'exécution pour les lancements de fichiers (before/after/confirm/abort/instead)
- \`configs\` — Configurations spécifiques aux machines (dictionnaire nommé)

---

## Section \`defaults\` — Configuration globale

Cette section définit les paramètres par défaut applicables à toutes les machines.

### Paramètres

| Clé                   | Type               | Valeur par défaut    | Description                                                                 |
| --------------------- | ------------------ | -------------------- | --------------------------------------------------------------------------- |
| \`title\`               | string             | \`""\`                 | Titre personnalisé ajouté à la fenêtre principale                           |
| \`gui_auto_launch\`     | bool               | \`true\`               | Afficher la fenêtre de l'interface web lors de \`python -m profiles\`       |
| \`close_after_execute\` | bool               | \`false\`              | Fermer la fenêtre après un lancement réussi                                 |
| \`theme\`               | enum               | \`"auto"\`             | Thème d'interface : \`"light"\`, \`"dark"\` ou \`"auto"\` (Material Design 3)     |
| \`language\`            | enum               | \`"en"\`               | Langue de l'interface : \`"en"\` (anglais) ou \`"fr"\` (français) ; basculable via le bouton langue de la barre de statut (cycle en → fr → en) |
| \`search_dir\`          | string             | \`""\`                 | Répertoire de recherche par défaut pour le champ Directory                  |
| \`extensions\`          | array of strings   | \`[All, .lnk]\`        | Présélections du combobox Extension — fusionnées avec les \`extensions\` par configuration (éléments par configuration d'abord) |
| \`filters\`             | array of strings   | \`["", PROD, DEV]\` | Présélections du combobox Filter ("" = tous les fichiers)                   |
| \`row_colors\`          | array of objects   | \`[]\`                 | Règles de coloration génériques appliquées à TOUS les configurations. Chaque objet a \`pattern\` (string) et \`color\` (#RRGGBB)        |
| \`search_exclude_dirs\` | array of strings   | \`[.git]\`             | Noms de répertoires (motifs glob insensibles à la casse) ignorés lors du scan récursif. Prend en charge les jokers \`*\`, \`?\`, \`[seq]\` (\`*tmp\`, \`node_modules\`, \`Debug*\`, etc.). Les motifs par configuration sont fusionnés (éléments par configuration d'abord). |
| \`search_exclude_files\` | array of strings | \`[]\`                 | Noms de fichiers (motifs glob insensibles à la casse) ignorés lors du scan. S'applique aux scans récursifs ET non récursifs. Même syntaxe de jokers que \`search_exclude_dirs\` (\`*backup*\`, \`~$*\`, \`*.tmp\`). Les motifs par configuration sont fusionnés (éléments par configuration d'abord). |
| \`max_search_depth\`    | integer            | \`10\`                 | Profondeur de scan maximale (1 = répertoire sélectionné uniquement ; N = N niveaux sous la racine ; ∞ = illimité). Pilote le menu déroulant Depth de l'interface (options 1 à max(configurée, 25), plus ∞) |
| \`verbose\`             | enum               | \`"INFO"\`             | Verbosité du logging : \`"DEBUG"\` | \`"INFO"\` | \`"WARNING"\` | \`"ERROR"\` | \`"CRITICAL"\` |
| \`scan_metrics\`        | bool               | \`false\`              | Journaliser les métriques de performance après chaque scan                   |

### Valeurs booléennes acceptées

YAML standard : \`true\` / \`false\` / \`yes\` / \`no\` / \`1\` / \`0\` / \`on\` / \`off\`

### Exemple de configuration \`defaults\`

\`\`\`yaml
defaults:
  title: "Mon Projet"
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  language: en
  search_dir: "C:/Users/YourName/Workspace"
  extensions: [All, .lnk, .pdf, .docx]
  filters: ["", PROD, DEV, ENG]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, __pycache__, node_modules]
  search_exclude_files: ["*backup*", "~$*", "*.tmp"]
  verbose: INFO
  scan_metrics: false
\`\`\`

### Exclusion par Glob (\`search_exclude_dirs\` / \`search_exclude_files\`)

Les deux clés acceptent des motifs glob insensibles à la casse avec les jokers \`*\`, \`?\`, \`[seq]\` (via \`fnmatch\` de Python).

| Clé | Portée | Défaut | Exemple |
| --- | --- | --- | --- |
| \`search_exclude_dirs\` | Noms de répertoires ignorés lors du scan **récursif** | \`.git\` | \`node_modules\`, \`Debug*\`, \`*tmp\` |
| \`search_exclude_files\` | Noms de fichiers Ignés lors du scan (**récursif et non récursif**) | \`""\` | \`*backup*\`, \`~$*\`, \`*.tmp\` |

> **⚠️ Quotez toujours les globs en YAML** : un élément de liste non quoté commençant par \`*\` (p. ex. \`[*backup*, *.tmp]\`) est interprété comme un **alias** YAML, pas comme une chaîne — le fichier ne charge pas avec \`found undefined alias 'backup*'\`. Écrivez plutôt \`["*backup*", "*.tmp"]\`. La même règle vaut pour toute valeur commençant par \`*\`.

**Fusion par configuration** : les deux clés fusionnent avec leur liste \`defaults\` — les motifs par configuration d'abord, puis les motifs par défaut non déjà présents ; les deux jeux s'appliquent.

---

## Section \`configs\` — Configurations par machine

Cette section est un dictionnaire où chaque clé est une configuration nommée. ProFiles sélectionne automatiquement la configuration dont les critères \`match\` correspondent à l'environnement d'exécution local. Les trois critères participent à la sélection — à chaque fois qu'un fichier de configuration est lancé ou chargé dans l'instance en cours, pas seulement au démarrage du processus : nom d'hôte, IP et chemin (voir le [champ \`match\`](#champ-match) ci-dessous).

La correspondance utilise une logique **OU** : si un motif quelconque dans un champ \`match\` correspond, la configuration est sélectionnée. Les motifs prennent en charge les jokers glob (\`*\`, \`?\`, \`[seq]\`) et les expressions régulières (préfixe \`re:\`). La correspondance est insensible à la casse.

Une configuration avec \`match.hostname: ["*"]\` correspond à toutes les machines — placez-la **DERNIÈRE** pour qu'elle ne masque pas les correspondances spécifiques. Une configuration **sans** bloc \`match\` ne correspond à aucune machine ; elle sert de repli lorsqu'aucune autre configuration ne correspond, et uniquement si elle est **PREMIÈRE**.

Les configurations peuvent \`extend\` une autre configuration pour hériter des paramètres. Les listes sont fusionnées : éléments locaux d'abord, puis éléments hérités non déjà présents.

### Paramètres

| Clé           | Type               | Obligatoire | Description                                                            |
| ------------- | ------------------ | ----------- | ---------------------------------------------------------------------- |
| \`extends\`     | string             | Non         | Nom d'une autre configuration à hériter                                |
| \`match\`       | object             | Non         | Critères de sélection automatique (voir ci-dessous)                   |
| \`scan\`        | string ou array    | Non         | Chemin(s) de répertoire à scanner pour cette machine. Une chaîne est automatiquement convertie en liste. Une liste de plus d'un dossier apparaît comme entrée de groupe dans le champ Directory (voir [Les configurations multi-dossiers dans le champ Directory](#les-configurations-multi-dossiers-dans-le-champ-directory)). |
| \`extensions\`  | array of strings   | Non         | Présélections Extension par station — fusionnées avec \`defaults.extensions\` (éléments par configuration d'abord)   |
| \`filters\`     | array of strings   | Non         | Présélections Filter par station — fusionnées avec \`defaults.filters\` (éléments par configuration d'abord)         |
| \`row_colors\`  | array of objects   | Non         | Règles de coloration spécifiques à la configuration. AJOUTÉES à \`defaults.row_colors\` et vérifiées en premier |
| \`search_exclude_files\` | array of strings | Non | Motifs d'exclusion de fichiers par station. Fusionnés avec \`defaults.search_exclude_files\` (éléments par configuration d'abord). Même syntaxe de jokers. |
| \`search_exclude_dirs\` | array of strings | Non | Motifs d'exclusion de répertoires par station (fusionnés avec \`defaults.search_exclude_dirs\`, éléments par configuration d'abord). |
| \`max_search_depth\`    | integer            | Non         | Profondeur de scan maximale par station (1 = répertoire sélectionné uniquement ; N = N niveaux sous la racine ; défaut 10). Pour une racine dans le dossier personnel, gardez-la à 2 et excluez \`AppData\` (Windows) / \`Library\` (macOS). Pilote le menu déroulant Depth de l'interface. |

### Champ \`match\`

Le champ \`match\` est un objet avec trois propriétés de liste optionnelles. Une correspondance unique dans n'importe quel champ suffit (logique OU) :

| Sous-clé   | Type           | Description                                                                 |
| --------- | -------------- | --------------------------------------------------------------------------- |
| \`hostname\` | list of strings | Motifs glob/regex correspondant au nom d'hôte de la machine (insensible à la casse) |
| \`ip\`       | list of strings | Motifs glob/regex correspondant à l'adresse IP sortante de la machine (insensible à la casse). L'IP n'est sondée que si au moins une configuration déclare un critère \`ip\` |
| \`path\`     | list of strings | Motifs glob/regex pour des chemins devant exister sur la machine — correspondus aux dossiers de scan configurés, à \`search_dir\` et au répertoire courant (normalisation multi-plateforme). Également correspondus au répertoire sélectionné dans l'interface |

**Syntaxe des motifs :**
- **Glob** : \`WORKSTATION-*\`, \`10.0.0.*\`, \`/projects/*\` — utilise \`fnmatch\` avec correspondance insensible à la casse
- **Regex** : préfixe \`re:\` — ex. \`re:^192\\.168\\.\\d+\\.\\d+$\`, \`re:^/projects/.*$\`
- **Normalisation des chemins** : les chemins sont normalisés via \`os.path.normpath\` + \`os.path.expanduser\`, avec conversion des antislashs en slashs pour une correspondance multi-plateforme

> **\`path\` au moment de la sélection** : un critère \`path\` correspond dès qu'un de ses motifs correspond à un chemin existant réellement sur la machine — un dossier de scan de la configuration, \`search_dir\` ou le répertoire courant. Cela permet à une configuration par machine de se sélectionner elle-même sur la machine où ses dossiers existent, même quand les noms d'hôte ne sont pas discriminants.

### Exemple de configuration par machine

\`\`\`yaml
configs:
  base:
    match:
      hostname: ["*"]
    scan: "C:/Users/YourName/Workspace"
    extensions: [All, .lnk]
    filters: ["", PROD]
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"

  production:
    extends: base
    match:
      hostname: ["POSTE-TRAVAIL-01", "re:^POSTE-TRAVAIL-\\\\d+$"]
      ip: ["192.168.1.100", "10.0.0.*"]
      path: ["/projects/engineering", "re:^/data/.*$"]
    scan:
      - "Z:/Projects/Engineering/station1"
      - "Z:/Projects/Shared"
    extensions: [.pdf, .docx, .lnk, .xlsx]
    filters: [tmp, dev, prod]
    row_colors:
      - pattern: PROD
        color: "#1565C0"
      - pattern: DEV
        color: "#757575"
    search_exclude_files: ["*brouillon*", "*.bak"]
\`\`\`

### Les configurations multi-dossiers dans le champ Directory

Le champ Directory de l'interface web liste une entrée par racine de scan, plus une **entrée de groupe** pour chaque configuration dont la liste \`scan:\` compte plus d'un dossier :

- **Entrée de groupe** — affichée sous la forme \`📁 <nom> — N folders\` (p. ex. \`📁 production — 2 folders\` pour l'exemple ci-dessus ; le suffixe « folders » n'est pas localisé). La sélectionner valide le nom de la configuration et scanne **tous ses dossiers en une passe fusionnée**, avec déduplication des lignes en double entre dossiers.
- **Dossiers manquants** — jamais en silence : si certains dossiers n'existent pas, le scan s'exécute sur les existants et un avertissement nomme les manquants (\`2 of 5 folders do not exist: Z:/gone, ...\`). Si **aucun** dossier n'existe, le scan est refusé avec une erreur explicite (\`None of the 5 folders exists: ...\`).
- **La surveillance suit tous les dossiers** : activer le mode veille démarre une sonde par dossier existant de la sélection. Un dossier qui disparaît dégrade la surveillance avec un avertissement le nommant, pendant que les autres continuent.
- **Les dossiers individuels restent sélectionnables** : chaque dossier d'un groupe est aussi proposé comme entrée 📄 propre, pour scanner ou surveiller un seul dossier.

Au démarrage, une machine qui correspond à une configuration multi-dossiers arrive sur l'entrée de groupe.

---

## Opérateurs de recherche

Les champs **Extension** et **Filter** sont éditables et acceptent des expressions Google-style :

### Syntaxe

| Opérateur    | Symbole | Exemple              | Description                             |
| ------------ | ------- | -------------------- | --------------------------------------- |
| NOT          | \`-\`     | \`Prod -backup\`       | Rejette les fichiers contenant "backup" |
| include      | \`+\`     | \`+Prod\`              | Inclusion explicite (= plain)           |
| OR           | \`OR\`    | \`Prod OR Dev\`        | Accepte l'un ou l'autre terme           |
| exact phrase | \`"..."\` | \`"V2026.7"\`          | Chaîne littérale entre guillemets       |
| implicit AND | espace  | \`Production Program\` | Les deux termes doivent correspondre    |

### Précedence (du plus haut au plus bas)

1. Phrases entre guillemets → un terme littéral
2. Préfixe \`-\` ou \`+\` → lie au terme immédiatement suivant
3. Espace (AND) → tous les termes d'un groupe doivent correspondre
4. OR → sépare les groupes d'alternatives

### Exemples d'utilisation

\`\`\`
# Fichiers contenant "Prod" mais pas "backup"
Prod -backup

# Fichiers contenant "Prod" ou "Dev"
Prod OR Dev

# Fichiers contenant exactement "V2026.7"
"V2026.7"

# Fichiers contenant "Production" ET "Program"
Production Program
\`\`\`

### Opérateurs d'attributs (\`size\`, \`modified\`, \`created\`)

Dans le champ **Filter** (et la barre de filtre de l'interface web), un token de
forme \`key:valeur\` avec une clé connue et une valeur analysable est évalué sur
l'instantané \`stat\` du fichier. Les clés sont \`size\`, \`size_bytes\` (alias — mêmes
octets), \`modified\` et \`created\` ; clés et unités sont **insensibles à la casse**.
Il n'existe délibérément aucune clé \`path\` : un terme simple filtre déjà sur le
chemin affiché. Le champ **Extension** filtre les suffixes et ne dispose d'aucune
donnée d'attribut : un terme en forme d'opérateur d'attribut y est traité comme une
sous-chaîne littérale. Les phrases quotées (\`"size:>10mb"\`) sont toujours
littérales, jamais des opérateurs.

| Expression               | Signification                                                                       |
| ------------------------ | ------------------------------------------------------------------------------------ |
| \`size:>10mb\`             | Taille strictement supérieure à 10 MB (unités binaires, 1 KB = 1024 B)               |
| \`size:<500kb\`            | Taille strictement inférieure à 500 KB                                               |
| \`size:1048576\`           | Taille égale à l'opérande (valeur seule = égalité)                                   |
| \`size:1kb..1mb\`          | Plage de tailles — inclusive aux deux bornes                                         |
| \`modified:>2026-11-01\`   | Modifié à partir de minuit local ce jour-là (les fichiers du 1er novembre correspondent) |
| \`modified:<2026-11-01\`   | Modifié strictement avant minuit local ce jour-là (toute la journée est exclue)      |
| \`modified:2026-11-01\`    | Modifié durant cette journée locale (date seule)                                     |
| \`modified:today\`         | Modifié durant la journée locale de l'évaluation                                     |
| \`modified:<7d\`           | Modifié **dans les 7 derniers jours** (fichiers récents)                             |
| \`modified:>7d\`           | Modifié **il y a plus de 7 jours** (fichiers anciens)                                |
| \`modified:1d..7d\`        | Âge du fichier entre 1 et 7 jours — inclus                                           |
| \`created:…\`              | Même grammaire que \`modified\`, appliquée à la date de création (sur Linux : changement d'inode) |
| \`-size:>10mb\`            | Négation — inverse le résultat de l'opérateur                                        |

> **⚠️ Lecture des durées (à la GNU-find)** — une durée borne l'**âge** du fichier,
> pas son horodatage :
>
> - \`modified:<7d\` = âge **inférieur** à 7 jours = modifié **dans les 7 derniers jours** (fichiers récents)
> - \`modified:>7d\` = âge **supérieur** à 7 jours = modifié **il y a plus de 7 jours** (fichiers anciens)

**Opérandes** — les tailles utilisent les unités binaires \`b\` \`kb\` \`mb\` \`gb\` \`tb\`
(un nombre seul est en octets ; décimales arrondies à l'octet inférieur), les
durées utilisent les unités \`s\` \`m\` \`h\` \`d\` \`w\` (décimales tronquées, ex.
\`<0.5d\` = 12 heures), les dates sont \`YYYY-MM-DD\` en heure locale (une date désigne
son minuit local ; \`today\` s'ancre au minuit local du moment de l'évaluation). Les
plages \`a..b\` (sans espaces) sont incluses à la granularité nommée ; chaque borne
se résout indépendamment selon son genre.

**Repli et composition** — les opérateurs malformés (\`size:abc\`, \`modified:>10mb\`,
une durée seule \`modified:7d\`, une plage cassée \`1..2..3\`) ne sont pas des erreurs :
ils retombent sur la recherche de sous-chaîne littérale. La composition suit la
grammaire Google-style ci-dessus (espace = AND, \`OR\`, \`-terme\`, \`+terme\`), et les
comparaisons de dates/durées lisent l'horloge **au moment de l'évaluation**, donc
\`today\` et \`<7d\` restent exacts dans une session longue. La barre de filtre de
l'interface web implémente la même grammaire.

> **Performance** — un filtre portant au moins un opérateur d'attribut fait
> effectuer à chaque scan un \`stat\` par fichier candidat (exécuté dans le pool de
> workers parallèle). Un scan est totalement sans \`stat\` uniquement quand le filtre
> n'a aucun opérateur d'attribut **et** que le bloc \`columns:\` n'a aucun mot-clé
> d'attribut — voir [Colonnes Dynamiques](./columns-guide.fr.md).

---

## Coloration des lignes (\`row_colors\`)

La coloration des lignes permet de mettre en évidence des fichiers selon leur nom.

### Syntaxe

\`\`\`
row_colors = PATTERN1:#HEX1, PATTERN2:#HEX2, ...
\`\`\`

- \`PATTERN\` : Sous-chaîne à rechercher dans le nom de fichier (insensible à la casse)
- \`#HEX\` : Code couleur hexadécimal au format RRGGBB

### Règles de priorité

1. Les règles \`defaults\` sont appliquées en premier (base)
2. Les règles \`configs\` sont **ajoutées** après
3. Les règles par configuration ont la priorité (vérifiées en premier)

### Exemple

\`\`\`yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"
      - pattern: PROD
        color: "#00FF00"
\`\`\`

Dans cet exemple :
- Les fichiers contenant "SPECIFIC" seront rouges (#FF0000) — priorité
- Les fichiers contenant "PROD" seront verts (#00FF00) — priorité
- Les fichiers contenant "DEV" seront gris (#757575) — base

---

## Lignes de commande CLI

\`\`\`bash
# Mode interactif (lit .profiles)
python -m profiles

# Fichier de configuration explicite
python -m profiles --config PATH/.profiles

# Mode sans interface graphique
python -m profiles --headless

# Régénérer le fichier de configuration starter
python -m profiles --init
\`\`\`

Le contenu starter écrit par \`--init\` est également disponible depuis l'interface web : ouvrez l'éditeur de configuration (bouton **Config** de la barre d'état) et cliquez sur **New** — voir [Éditeur de Configuration](#éditeur-de-configuration-interface-web).

---

## Éditeur de Configuration (Interface Web)

L'interface web intègre un **éditeur YAML de configuration** — plus besoin d'éditeur externe.

### Ouvrir l'éditeur

Cliquez sur le bouton **Config** de la barre d'état (en bas de la fenêtre). L'éditeur s'ouvre en plein écran avec le contenu du fichier de configuration actif.

> L'en-tête de l'éditeur comporte également un bouton **Open in OS** qui ouvre le fichier avec l'éditeur par défaut du système, si vous préférez votre propre outil.

### Barre d'outils

| Bouton      | Action                                                                                                                                      |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **New**     | Charge le modèle de configuration starter (le même contenu que \`--init\` écrit sur disque) dans l'éditeur. Les modifications non enregistrées sont confirmées au préalable. |
| **Test**    | Valide le contenu de l'éditeur en mémoire ; les problèmes éventuels sont listés sans toucher à la session ni au disque.                       |
| **Revert**  | Abandonne les modifications et recharge le fichier depuis le disque (confirmation préalable si l'éditeur contient des modifications).          |
| **Save**    | Écrit le contenu de l'éditeur dans le fichier de configuration actif sur disque. Masqué tant que la session utilise une config d'essai sans fichier associé. |
| **Save As** | Écrit le contenu dans un **nouveau** fichier (voir ci-dessous) — cela ancre également la session sur ce fichier.                               |
| **Apply**   | Teste le contenu de l'éditeur comme **configuration de session** — en mémoire uniquement, rien n'est écrit sur disque.                          |

Raccourci clavier : \`Ctrl/Cmd+S\` enregistre quand le fichier est ancré sur disque ; sinon il revient à **Apply**.

### Le modèle en deux étapes : Apply vs Save

- **Apply** est un *essai de session* : le texte est analysé et devient immédiatement la configuration active (répertoire, extensions, filtres et thème recalculés), mais rien n'est écrit sur disque. L'essai disparaît au redémarrage, et un **Reload** ramène au fichier présent sur disque.
- **Save** (et **Save As**) *ancre* le texte à un fichier : le fichier est écrit et la session bascule dessus. Ce que vous voyez dans l'éditeur est ce que le prochain lancement lira.

### Garde-fou de conformité (Save & Save As)

L'enregistrement déclenche d'abord une validation. Si des problèmes sont détectés, un dialogue les liste et bloque l'écriture jusqu'à ce que vous choisissiez :

- **Go back and fix** — retour à l'éditeur avec la liste des problèmes affichée au-dessus ;
- **Force save anyway** — écrit le fichier malgré les problèmes (il se chargera avec les valeurs par défaut jusqu'à leur correction).

### Save As

- Extensions autorisées : **\`.profiles\`** et **\`.profiles.yaml\`** (insensibles à la casse).
- Si un fichier du même nom existe déjà dans le répertoire choisi, une confirmation **Replace** est exigée avant de l'écraser.

---

## Exemples de Configuration Avancée

### Configuration Multi-Machine Complète

\`\`\`yaml
defaults:
  title: Système de Lancement Production
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  search_dir: /chemin/vers/racine/production
  extensions: [All, .lnk, .pdf, .docx, .xlsx]
  filters: ["", PROD, DEV, DEV, TMP]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
    - pattern: TEST
      color: "#FF6F00"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, Backup]

# Colonnes dynamiques — un mappage \`columns:\` au NIVEAU SUPÉRIEUR, PAS une
# clé de \`defaults:\` (le bloc defaults ignore les clés inconnues : y placer
# \`columns:\`/\`column_widths:\` n'aurait donc AUCUN effet, sans erreur).
columns:
  File:
    name: File
    width: 500
    stretch: true
    match: ".*"
  Version:
    match: "[-_]V(\\\\d+(?:\\\\.\\\\d+)*)"
    width: 120
  Classification:
    match: type
    width: 150
  Date:
    match: date
    width: 100

configs:
  configuration_1:
    match:
      hostname: ["POSTE-TRAVAIL-PROD-01"]
    scan: /chemin/vers/production/station1
    extensions: [.lnk, .pdf]
    filters: ["", prod, specific]
    row_colors:
      - pattern: CRITICAL
        color: "#B71C1C"
      - pattern: PROD
        color: "#0D47A1"

  configuration_2:
    match:
      hostname: ["POSTE-TRAVAIL-ING-05"]
    scan: /chemin/vers/ingenierie/tests
    extensions: [.lnk, .txt, .log]
    filters: ["", dev, test, debug]
    row_colors:
      - pattern: DEV
        color: "#4A148C"
      - pattern: TEST
        color: "#E65100"
      - pattern: DEBUG
        color: "#006064"

  configuration_3:
    match:
      hostname: ["*"]
    scan: /chemin/vers/production
    extensions: [.lnk]
    filters: ["", PROD]
    row_colors: []
\`\`\`

### Configuration Production Minimale

\`\`\`yaml
defaults:
  theme: dark
  row_colors:
    - pattern: PROD
      color: "#1565C0"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /chemin/vers/production
    extensions: [.lnk]
\`\`\`

### Environnement Développement avec Codage Couleur

\`\`\`yaml
defaults:
  theme: light
  row_colors:
    - pattern: DEV
      color: "#757575"
    - pattern: TEST
      color: "#FF6F00"
    - pattern: TMP
      color: "#BAC015"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /chemin/vers/projet/development
    extensions: [.lnk, .py, .sh]
    filters: ["", dev, test, tmp]
    row_colors:
      - pattern: FEATURE
        color: "#2E7D32"
      - pattern: BUG
        color: "#C62828"
      - pattern: REFACTOR
        color: "#6A1B9A"
\`\`\`

---

## Approfondissement des Opérateurs de Recherche

### Expressions de Recherche Complexes

\`\`\`yaml
# Trouver fichiers production, exclure sauvegardes, inclure version spécifique
  extensions: [.lnk]
  filters: ["Prod -backup +V2026.7"]

# Alternatives multiples avec phrases exactes
  filters: ['"Programme Production" OR "Suite Test" -obsolète']

# Combiner logique AND et OR
  filters: ['(Prod OR Dev) -tmp "V2026.*"']
\`\`\`

### Exemples de Précedence des Opérateurs

| Expression | Signification | Correspondances |
|------------|---------------|-----------------|
| \`Prod -backup\` | Prod ET PAS backup | \`prod_file.lnk\` ✅, \`prod_backup.lnk\` ❌ |
| \`Prod OR Dev\` | Prod OU Dev | \`prod_file.lnk\` ✅, \`dev_file.lnk\` ✅, \`test_file.lnk\` ❌ |
| \`"V2026.7"\` | Phrase exacte | \`file_V2026.7.lnk\` ✅, \`V2026.7_test.lnk\` ✅ |
| \`Prod Program\` | Prod ET Program | \`prod_program.lnk\` ✅, \`prod_file.lnk\` ❌ |

---

## Meilleures Pratiques pour la Coloration des Lignes

### Palette de Couleurs Recommandée

| Catégorie | Code Hex | Cas d'usage | Exemple de Motif |
|-----------|----------|-------------|------------------|
| **Production** | \`#1565C0\` (Bleu) | Fichiers production | \`PROD\`, \`PROD_\` |
| **Développement** | \`#757575\` (Gris) | Fichiers développement | \`DEV\`, \`DEV_\` |
| **Test** | \`#FF6F00\` (Ambre) | Fichiers de test | \`TEST\`, \`TEST_\` |
| **Temporaire** | \`#BAC015\` (Olive) | Fichiers temporaires | \`TMP\`, \`TEMP\` |
| **Critique** | \`#B71C1C\` (Rouge) | Production critique | \`CRITICAL\`, \`URGENT\` |
| **Fonctionnalité** | \`#2E7D32\` (Vert) | Branches features | \`FEATURE\`, \`FEAT\` |
| **Correction Bug** | \`#C62828\` (Rouge) | Corrections de bugs | \`BUG\`, \`FIX\` |

### Exemple de Résolution de Priorité

\`\`\`yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: PROD
        color: "#0D47A1"
      - pattern: SPECIFIC
        color: "#FF0000"
\`\`\`

**Ordre de résolution pour le fichier \`PROD_test.lnk\` :**
1. Vérifier d'abord les règles \`configs\` → \`PROD:#0D47A1\` (bleu plus foncé) ✅
2. Si aucune correspondance, vérifier les règles \`defaults\` → \`PROD:#1565C0\` (bleu standard)
3. Finalement : \`SPECIFIC:#FF0000\` (rouge) pour les fichiers contenant "SPECIFIC"

---

## Guide de Dépannage Détaillé

### Problème : Configuration non appliquée

**Symptômes** : L'interface affiche les valeurs par défaut au lieu des valeurs configurées.

**Diagnostic** :
1. Vérifier l'emplacement du fichier : \`.profiles\` doit être dans le CWD ou les répertoires parents
2. Vérifier le nom du fichier : Doit être exactement \`.profiles\` (fichier caché sur Unix)
3. Utiliser le chemin explicite : \`python -m profiles --config /chemin/vers/.profiles\`

**Solution** :
\`\`\`bash
# Vérifier si le fichier existe
ls -la .profiles          # Linux/macOS
dir .profiles            # Windows

# Utiliser la configuration explicite
python -m profiles --config C:\\chemin\\vers\\.profiles
\`\`\`

### Problème : Couleurs non appliquées correctement

**Symptômes** : Les fichiers apparaissent avec les couleurs par défaut au lieu des couleurs configurées.

**Diagnostic** :
1. Vérifier le format hex : Doit être \`#RRGGBB\` (7 caractères incluant #)
2. Vérifier la correspondance des motifs : Le motif est une correspondance de sous-chaîne insensible à la casse
3. Vérifier la priorité : Les règles par configuration remplacent les règles globales

**Solution** :
\`\`\`yaml
# ✅ Format CORRECT
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

# ❌ Formats INCORRECTS (seront ignorés)
  row_colors:
    - pattern: PROD
      color: "#1565C"
    - pattern: DEV
      color: "#75757  # Trop court"
  row_colors:
    - pattern: PROD
      color: "1565C0"
    - pattern: DEV
      color: "757575  # # manquant"
  row_colors:
\`\`\`

### Problème : Extensions non correspondantes

**Symptômes** : Les fichiers avec les extensions attendues n'apparaissent pas dans les résultats.

**Diagnostic** :
1. Le champ Extension correspond au **suffixe complet** (pas de point initial requis)
2. La comparaison est insensible à la casse
3. L'option "All" affiche tous les types de fichiers

**Solution** :
\`\`\`yaml
# Correspondre les fichiers .lnk ('.lnk' et '.LNK' — tous équivalents)
  extensions: [All, .lnk, .LNK]

# Correspondre plusieurs extensions
  extensions: [All, .lnk, .pdf, .docx, .xlsx]

# Pour correspondre TOUS les fichiers quelle que soit l'extension
  extensions: [All]
\`\`\`

### Problème : Scan récursif trop lent

**Symptômes** : Le scan prend beaucoup de temps sur les arborescences de répertoires volumineux.

**Solution** :
\`\`\`yaml
defaults:
# Exclure les répertoires courants volumineux
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj, Debug, Release, tmp]

# Ou scanner uniquement le répertoire sélectionné pour le scan initial (Depth 1)
  max_search_depth: 1
\`\`\`

---

## Conseils de Performance

### Optimiser la Vitesse de Scan

1. **Exclure les répertoires inutiles** :
   \`\`\`yaml
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj]
\`\`\`

2. **Limiter les extensions de fichiers** :
\`\`\`yaml
  extensions: [.lnk, .pdf]  # Scanner uniquement ces types
\`\`\`

3. **Utiliser un répertoire de recherche spécifique** :
\`\`\`yaml
  search_dir: /chemin/vers/production/dossier_specifique  # Portée plus étroite
\`\`\`

### Optimisation Mémoire

Pour les très grands répertoires (>10 000 fichiers) :
- Commencer avec une profondeur faible (Depth 1 — répertoire sélectionné uniquement)
- Utiliser des motifs de filtre pour réduire les résultats
- Envisager de diviser en plusieurs sections de configuration

---

## FAQ (Foire Aux Questions)

**Q : Puis-je avoir plusieurs fichiers \`.profiles\` ?**  
R : Oui, mais seul le premier trouvé (depuis le CWD vers le haut) est utilisé. Utilisez \`--config\` pour une sélection explicite.

**Q : Comment tester une configuration sans lancer ?**  
R : Utilisez le mode \`--headless\` : \`python -m profiles --headless --config chemin/.profiles\`

**Q : Puis-je utiliser des variables d'environnement ?**  
R : Pas actuellement pris en charge. Utilisez des chemins absolus ou configurez des sections par machine.

**Q : Que se passe-t-il si deux sections correspondent ?**  
R : La première section correspondante (par ordre dans le dictionnaire \`configs\`) est utilisée. Le piège universel (\`match.hostname: ["*"]\`) doit être en dernier.

**Q : Comment réinitialiser aux valeurs par défaut ?**  
R : Supprimez \`.profiles\` ou exécutez \`python -m profiles --init\` pour régénérer. Le même modèle starter peut aussi être chargé dans l'éditeur de l'interface web avec **New**.

---

## Journal des Modifications

### Version 1.0 (Actuelle)
- Prise en charge complète de la configuration au format YAML
- Sections \`configs\` par machine
- Coloration des lignes avec correspondance de motifs
- Opérateurs de recherche avancés (-, +, OR, guillemets)
- Flags CLI pour configuration explicite

### Fonctionnalités Planifiées
- Substitution de variables d'environnement
- Outil de validation de configuration
- Import/export de configuration
`},{path:"hooks-guide.en.md",group:"guides",pairId:"hooks-guide",lang:"en",title:"Launch Workflows — Complete Reference",content:`# Launch Workflows — Complete Reference\r
\r
> 🏠 **[Documentation Home](./README.md)** |\r
> 📦 **[Installation](./installation-guide.en.md)** |\r
> ⚙️ **[Configuration](./configuration-profile.en.md)** |\r
> 🔧 **Workflows** |\r
> 📊 **[Dynamic Columns](./columns-guide.en.md)** |\r
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)**\r
\r
---\r
\r
Launch workflows constitute a powerful engine that executes a sequence of actions around every file launch. This system offers increased flexibility through structured YAML syntax and advanced features.\r
\r
**Main engine**: \`src/profiles/core/environment/workflow.py\`  \r
**Orchestration**: \`src/profiles/core/actions.py\` (\`launch_selected_file\`)  \r
**Configuration**: \`hooks\` section in your \`.profiles\` file\r
\r
## Table of Contents\r
\r
1. [YAML Syntax and Structure](#yaml-syntax-and-structure)\r
2. [Available Actions](#available-actions)\r
3. [Message Display Rules](#message-display-rules)\r
4. [Confirmation Guards (ask)](#confirmation-guards-ask)\r
5. [Token Substitution](#token-substitution)\r
6. [Rich Notifications (Markdown)](#rich-notifications-markdown)\r
7. [Error Handling and Failmode](#error-handling-and-failmode)\r
8. [Command Output Capture](#command-output-capture)\r
9. [Timeout Behavior](#timeout-behavior)\r
10. [Execution Phases (\`phase\`)](#execution-phases-phase)\r
11. [Conditional Execution (\`if\`)](#conditional-execution-if)\r
12. [Pattern Specificity (Pattern Matching)](#pattern-specificity-pattern-matching)\r
13. [Complete Examples](#complete-examples)\r
14. [Migrating from \`content:\`](#migrating-from-content)\r
15. [Programming API](#programming-api)\r
16. [Troubleshooting](#troubleshooting)\r
\r
---\r
\r
## YAML Syntax and Structure\r
\r
Workflows use a step-based YAML structure. Each entry in \`hooks.entries\` is a **glob pattern** that matches filenames.\r
\r
Every step carries two purpose-specific keys: **\`command:\`** — the shell command template — and **\`message:\`** — a Markdown message shown to the user. Both keys are accepted on every action; which one is required depends on the action. Steps may also carry an optional **\`phase:\`** key (\`pre\` by default, \`post\` to run after the OS launch — see [Execution Phases](#execution-phases-phase)).\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn # Global failure mode: "warn" | "abort" | "skip"\r
  timeout: 30 # Default timeout in seconds for blocking steps\r
  entries:\r
    "*.mttl": # Glob pattern (all .mttl files)\r
      - action: notify\r
        message: "# Launching {{filename}}\\\\nPreparing environment..."\r
      - action: run\r
        command: "prepare_env.exe --file {{path}}"\r
        message: "**Preparing** {{stem}}..."\r
        ask: "Run preparation script?"\r
        wait: true\r
        on_failure: stop\r
      - action: replace\r
        command: "special_launcher.exe {{path}}"\r
        ask: "Use special launcher?"\r
        wait: true\r
        on_failure: warn\r
\r
    "special.mttl": # More specific pattern (exact file)\r
      - action: notify\r
        message: "**Special processing** for this file."\r
      - action: run_after\r
        command: "logger.exe --special {{filename}}"\r
        wait: false\r
\`\`\`\r
\r
> ⚠️ **Breaking change**: the old overloaded \`content:\` key is no longer\r
> recognized — a config still using it fails schema validation. See\r
> [Migrating from \`content:\`](#migrating-from-content).\r
\r
### Glob Pattern Syntax\r
\r
| Pattern        | Description             | Example                    |\r
| -------------- | ----------------------- | -------------------------- |\r
| \`*\`            | Zero or more characters | \`*.pdf\`, \`report_*.txt\`    |\r
| \`?\`            | Single character        | \`test?.txt\`, \`data?.csv\`   |\r
| \`.ext\`         | Shorthand for \`*.ext\`   | \`.mttl\`, \`.pdf\`            |\r
| \`filename.ext\` | Exact match             | \`manual.pdf\`, \`readme.txt\` |\r
\r
**Priority rule**: When a file matches multiple patterns, the engine selects the **most specific** one:\r
\r
1. Exact match (\`manual.pdf\`) > \`?\` > \`*\` > \`.ext\`\r
2. More specific patterns **override** generic patterns\r
\r
---\r
\r
## Available Actions\r
\r
The engine supports **five action types**, each with specific behavior:\r
\r
### 1. \`notify\` — User Notification\r
\r
Displays a message to the user with Markdown support.\r
\r
\`\`\`yaml\r
- action: notify\r
  message: "# Title\\\\n**Important message**\\\\n*Note: This is italic*"\r
  wait: true # Blocks until user closes the dialog\r
\`\`\`\r
\r
**Behavior**:\r
\r
- **Web mode (default)**: The notification appears as a workflow modal in the web frontend (the dialog opens in the desktop shell / browser; blocking steps wait for user confirmation in the UI)\r
- **Headless mode**: Prints formatted message to standard output\r
- **Always succeeds**: Cannot fail, so \`on_failure\` is ignored\r
- **Markdown support**: GitHub-flavored Markdown (see [Rich Notifications](#rich-notifications-markdown))\r
\r
### 2. \`run\` — Synchronous Execution\r
\r
Executes a shell command and waits for completion.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "prepare_env.exe --file {{path}} --verbose"\r
  wait: true # Wait for completion (default)\r
  on_failure: stop # stop | warn | continue\r
  timeout: 15 # Optional: override global timeout (seconds)\r
  if: "env:DEBUG" # Optional: only run if DEBUG env var is set\r
\`\`\`\r
\r
**Behavior**:\r
\r
- **Blocking**: Workflow waits for command completion\r
- **Output captured**: stdout/stderr captured (not displayed by default)\r
- **Return code**: 0 = success, non-0 = failure\r
- **Error handling**: Respects \`on_failure\` (see [Error Handling](#error-handling-and-failmode))\r
\r
### 3. \`run_after\` — Asynchronous Execution\r
\r
Launches a command in the background and continues immediately.\r
\r
\`\`\`yaml\r
- action: run_after\r
  command: "logger.exe --opened {{filename}} --async"\r
  wait: false # Always false for run_after\r
\`\`\`\r
\r
**Behavior**:\r
\r
- **Non-blocking**: Workflow continues immediately\r
- **Detached process**: Child process is independent\r
- **Always succeeds**: Cannot fail (silent failures)\r
- **Typical use**: Logging, notifications, async cleanup\r
\r
### 4. \`replace\` — Replace OS Launch\r
\r
Executes a command **instead of** the default OS launch.\r
\r
\`\`\`yaml\r
- action: replace\r
  command: "special_launcher.exe {{path}} --custom-args"\r
  ask: "Use special launcher?"\r
  wait: true\r
\`\`\`\r
\r
**Behavior**:\r
\r
- **Replaces OS launch**: Command runs INSTEAD of OS file association\r
- **Workflow ends**: After \`replace\`, workflow terminates (no OS launch)\r
- **Blocking**: Waits for command completion (if \`wait: true\`)\r
- **Typical use**: Custom launchers, emulators, special environments\r
\r
### 5. \`check\` — Condition Verification\r
\r
Executes a command and checks its return code.\r
\r
\`\`\`yaml\r
- action: check\r
  command: "env_check.exe --verify {{dir}}"\r
  wait: true\r
  on_failure: warn\r
  timeout: 10 # Optional: override global timeout (seconds)\r
  if: "env:DEPLOY_ENV=prod" # Optional: only run in production\r
\`\`\`\r
\r
**Behavior**:\r
\r
- **Blocking**: Waits for command completion\r
- **Explicit verification**: Used to validate preconditions\r
- **Error handling**: Respects \`on_failure\`\r
- **Typical use**: Environment checks, prerequisites, validations\r
\r
---\r
\r
## Message Display Rules\r
\r
Every step accepts an optional \`message:\` — this is what makes command steps\r
able to *talk to the user* (previously only \`notify\` steps could display text).\r
\r
| Action       | \`command:\`                    | \`message:\`                                                    |\r
| ------------ | ----------------------------- | ------------------------------------------------------------- |\r
| \`notify\`     | Ignored (debug-logged)        | **Required.** Rendered as Markdown (see below)                |\r
| \`run\`        | **Required.** Executed        | Optional — see rules below                                     |\r
| \`check\`      | **Required.** Executed        | Optional — same as \`run\`                                       |\r
| \`replace\`    | **Required.** Executed        | Optional — same as \`run\`                                       |\r
| \`run_after\`  | **Required.** Spawned         | Optional — shown as a non-blocking notice when the step starts |\r
\r
For \`run\` / \`check\` / \`replace\` / \`run_after\` steps carrying a \`message:\`:\r
\r
- **With an \`ask:\` guard** — the Yes/Skip/No dialog displays the rendered\r
  Markdown \`message\` first, **then the \`ask\` question below it**. Without a\r
  \`message:\`, the dialog shows the question alone (unchanged).\r
- **Without an \`ask:\` guard** — the message is shown as a **non-blocking\r
  notice** (web UI notification; headless: printed to stdout) and the command\r
  executes. This is the feature the old \`content:\` design could not express:\r
  a \`run\` step that explains itself without a separate \`notify\` step.\r
\r
**\`notify\` steps with an \`ask:\` guard** follow the same single-interaction\r
rule: the composed ask dialog **is** the notification display. Answering\r
**Yes** completes the step and the workflow advances — no second blocking\r
"Continue Workflow" gate appears afterwards.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "prepare_env.exe --file {{path}}"\r
  message: "**Preparing** {{stem}} — this may take a few seconds."\r
  # No ask: the message appears as a non-blocking notice while the command runs.\r
\`\`\`\r
\r
---\r
\r
## Confirmation Guards (ask)\r
\r
Each step can be protected by a **Yes/Skip/No** confirmation prompt.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "dangerous_operation.exe {{path}}"\r
  ask: "Are you sure you want to execute this dangerous operation?"\r
\`\`\`\r
\r
### Choice Behavior\r
\r
| Choice   | Action                | Result                                      |\r
| -------- | --------------------- | ------------------------------------------- |\r
| **Yes**  | Executes current step | Continues to next step                      |\r
| **Skip** | Ignores current step  | Proceeds to **next** step                   |\r
| **No**   | Immediately aborts    | **Stops entire workflow** (and file launch) |\r
\r
### Behavior on Last Step\r
\r
If user chooses **Skip** on the **last** step:\r
\r
- Workflow terminates\r
- OS launch is **skipped** (SKIP_LAUNCH)\r
\r
### Web UI: Launch Now (bypass)\r
\r
The web workflow modal's header carries a **Launch now** button next to the\r
close button (active while a prompt is up):\r
\r
- On a pre-phase prompt it **skips every remaining pre step, performs the OS\r
  launch immediately, then lets the \`post\` phase run normally**. It is the\r
  explicit "I want the launch" path — including past \`replace\` steps, whose\r
  intent it deliberately overrides. Skipped steps are recorded as\r
  "Bypassed by user" in the step list.\r
- On a post-phase prompt (the OS launch already happened) it reads\r
  **Skip rest** and just ends the post-launch workflow.\r
- While an ask prompt is up, the keyboard answers it directly: **Y** = Yes,\r
  **S** = Skip, **N** = No; **Enter** activates the prompt's primary action\r
  (Yes, or Run/Continue on notify and notice prompts).\r
\r
### Example with Multiple Guards\r
\r
\`\`\`yaml\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "prepare.exe {{path}}"\r
      ask: "Prepare the file?" # Yes/Skip/No\r
\r
    - action: notify\r
      message: "Environment prepared."\r
\r
    - action: run\r
      command: "validate.exe {{path}}"\r
      ask: "Validate before launch?" # Yes/Skip/No\r
\r
    - action: replace\r
      command: "special_launcher.exe {{path}}"\r
      ask: "Use special launcher?" # Yes/Skip/No\r
\`\`\`\r
\r
**Scenarios**:\r
\r
- **Yes → Yes → Yes**: All steps executed, special launcher used\r
- **Yes → Skip → Yes**: Step 3 (validate) skipped by its guard, all other steps executed — special launcher used\r
- **Skip** (first): Step 1 skipped by its guard, workflow continues to the next step\r
- **No** (anywhere): Workflow aborted, file **not launched**\r
\r
> **Note**: **Skip** only affects the step whose guard was answered — the next step still runs (and asks its own guard, if any).\r
\r
---\r
\r
## Token Substitution\r
\r
The engine automatically substitutes **placeholders** at runtime.\r
\r
### Available Tokens\r
\r
| Token          | Value                      | Example                   |\r
| -------------- | -------------------------- | ------------------------- |\r
| \`{{path}}\`     | Absolute file path         | \`C:\\\\Projects\\\\test.mttl\` |\r
| \`{{dir}}\`      | Parent directory           | \`C:\\\\Projects\\\\\`          |\r
| \`{{filename}}\` | Filename with extension    | \`test.mttl\`               |\r
| \`{{stem}}\`     | Filename without extension | \`test\`                    |\r
| \`{{ext}}\`      | Extension (with dot)       | \`.mttl\`                   |\r
| \`{{command}}\`  | Step's resolved \`command\`  | Useful in \`ask\` prompts   |\r
| \`{{message}}\`  | Step's resolved \`message\`  | Useful in \`ask\` prompts   |\r
| \`{{output}}\`   | Captured output of the most recent completed blocking command step (empty string before any) | Probe result text |\r
| \`{{username}}\` | Operator username          | \`alice\`                   |\r
| \`{{hostname}}\` | Machine hostname           | \`workstation-01\`          |\r
| \`{{date}}\`     | Today's date (ISO 8601)    | \`2026-08-29\`              |\r
\r
> **Shell safety**: values spliced into a **\`command:\`** template are\r
> quoted as a single shell argument (POSIX \`sh\` / Windows \`cmd\`), so a\r
> filename containing spaces or shell metacharacters can never execute\r
> injected shell. Wrapping a token in quotes in the template is optional —\r
> both \`tool.exe {{path}}\` and \`tool.exe "{{path}}"\` behave identically\r
> (the template's own quotes are consumed). **\`message:\`** and **\`ask:\`**\r
> render values verbatim: they are display text, never executed.\r
\r
### Usage Examples\r
\r
\`\`\`yaml\r
entries:\r
  "*.pdf":\r
    - action: notify\r
      message: "# Opening {{filename}}\\\\nPath: {{path}}"\r
\r
    - action: run\r
      command: "tracker.exe --log {{filename}} --dir {{dir}}"\r
\r
    - action: run_after\r
      command: "backup.exe {{path}} --timestamp {{date}}"\r
\`\`\`\r
\r
### \`{{command}}\` / \`{{message}}\` Tokens — Current Step Values\r
\r
The \`{{command}}\` and \`{{message}}\` tokens resolve to the current step's command and message. Useful in confirmation prompts:\r
\r
\`\`\`yaml\r
- action: run\r
  command: "special_tool.exe {{path}} --mode=advanced"\r
  message: |\r
    # Advanced mode\r
    This tool applies **special processing** to {{stem}}.\r
  ask: "Execute: {{command}}"\r
\`\`\`\r
\r
**Result**: The dialog shows the Markdown message first, then "Execute: special_tool.exe test.mttl --mode=advanced". Both the \`{{token}}\` and single-brace \`{token}\` forms are accepted.\r
\r
---\r
\r
## Rich Notifications (Markdown)\r
\r
Workflow \`message:\` fields are rendered as **GitHub-flavored Markdown** in\r
the web frontend (via [react-markdown](https://github.com/remarkjs/react-markdown);\r
raw HTML is never rendered). Headless mode degrades to plain text.\r
\r
### Supported Syntax\r
\r
| Syntax          | Rendered (web)            | Example                      |\r
| --------------- | ------------------------- | ---------------------------- |\r
| \`# Title\`       | Heading level 1           | \`# Launching...\`             |\r
| \`## Subtitle\`   | Heading level 2           | \`## Preparation...\`          |\r
| \`### Section\`   | Heading level 3           | \`### Details...\`             |\r
| \`**bold**\`      | Bold text                 | \`**Important** : Check data\` |\r
| \`*italic*\`      | Italic text               | \`*Note* : This is optional\`  |\r
| \`~~strike~~\`    | Strikethrough             | \`~~deprecated~~\`             |\r
| \`\` \`code\` \`\`    | Inline monospace text     | \`\` \`command.exe --arg\` \`\`    |\r
| \`- item\`        | Unordered list            | \`- First step\`               |\r
| \`1. item\`       | Ordered list              | \`1. First step\`              |\r
| \`> quote\`       | Blockquote                | \`> Read-only mode\`           |\r
| \`[text](url)\`   | Link (opens externally)   | \`[docs](https://example.com)\` |\r
| \`![alt](url)\`   | Image                     | \`![chart](https://example.com/c.png)\` |\r
| \`\\| a \\| b \\|\`  | Table (GFM)               | header + \`---\` separator rows |\r
| \`\\\\n\`           | New line                  | \`Line 1\\\\nLine 2\`            |\r
\r
A **fenced code block** (triple backticks) renders in a monospace box:\r
\r
\`\`\`\`\r
\`\`\`\r
prepare.exe --file {{path}}\r
\`\`\`\r
\`\`\`\`\r
\r
Single real newlines also break lines (like GitHub comments), so \`Line 1\\\\nLine 2\`\r
and multi-line YAML block scalars behave the same.\r
\r
### Complete Notification Example\r
\r
\`\`\`yaml\r
- action: notify\r
  message: |\r
    # Launching {{filename}}\r
\r
    **Status** : Preparing environment...\r
\r
    *Note* : This operation may take a few seconds.\r
\r
    Command: \`prepare_env.exe --file {{path}}\`\r
\`\`\`\r
\r
**Web rendering** (default front-end):\r
\r
- Full GitHub-flavored Markdown; raw HTML is escaped, never executed\r
- Links open in a new context (\`target="_blank"\`, \`rel="noopener"\`)\r
\r
**Headless Rendering**:\r
\r
- Plain text with escape sequences; inline Markdown stripped\r
- Links/images reduce to \`label (url)\`; fenced blocks keep their content\r
  without the \`\`\` marker lines; other block structures (lists, tables,\r
  quotes) stay as literal text lines\r
- See \`render_text()\` in \`src/profiles/core/environment/render.py\`\r
\r
---\r
\r
## Error Handling and Failmode\r
\r
### Global Parameters\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn # Default behavior for failures\r
  timeout: 30 # Timeout in seconds for blocking steps\r
\`\`\`\r
\r
### Failure Modes (\`failmode\`)\r
\r
| Mode    | Behavior                                    | Use Case                        |\r
| ------- | ------------------------------------------- | ------------------------------- |\r
| \`warn\`  | Warns user, continues to next step          | **Default** — fault-tolerant    |\r
| \`abort\` | Immediately cancels workflow                | Strict — failure = total stop   |\r
| \`skip\`  | Skips rest of workflow, returns SKIP_LAUNCH | Graceful stop without OS launch |\r
\r
### Per-Step \`on_failure\` Parameter\r
\r
Each step can override the global \`failmode\`:\r
\r
\`\`\`yaml\r
- action: run\r
  command: "critical_setup.exe {{path}}"\r
  on_failure: abort # Overrides global failmode\r
\`\`\`\r
\r
**Possible values**:\r
\r
- \`stop\`: Stops workflow (equivalent to \`abort\`)\r
- \`warn\`: Warns but continues (equivalent to \`warn\`)\r
- \`continue\`: Suppresses error and continues (similar to \`warn\` but no warning)\r
\r
### Priority Hierarchy\r
\r
1. **Per-step \`on_failure\`** > global \`failmode\`\r
2. **\`abort\`** (pattern) > global \`failmode\`\r
3. **\`requires_success: false\`** (legacy) > \`requires_success: true\`\r
\r
### Timeout Behavior\r
\r
A timeout counts as a **failure** (non-0 return code):\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 10 # Short timeout\r
\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "slow_command.exe {{path}}"\r
      # If > 10s: timeout → failure → failmode applied\r
\`\`\`\r
\r
---\r
\r
## Command Output Capture\r
\r
Blocking command steps (\`run\` with \`wait: true\`, \`check\`, \`replace\`) capture\r
the **combined stdout + stderr** of the command (tail-bounded to ~4 KB;\r
anything longer is cut with a leading \`…\` marker). The \`output:\` key\r
controls what happens with it:\r
\r
| Value       | During execution                                | On failure                          |\r
| ----------- | ----------------------------------------------- | ----------------------------------- |\r
| \`hide\` (default) | Captured and discarded (not displayed)     | Exit code included in the failure notice, no output |\r
| \`show\`      | Shown to the user as a non-blocking notice after the command completes | Same notice includes the output |\r
| \`fail_only\` | Captured, discarded on success                  | Failure notice includes the output  |\r
\r
\`\`\`yaml\r
"*.mttl":\r
  - action: check\r
    command: "probe_env.exe --verify {{dir}}"\r
    output: fail_only\r
    on_failure: warn\r
  - action: run\r
    command: "prepare.exe --from {{dir}}"\r
    message: "**Probe result:**\\\\n\`{{output}}\`" # captured output of the check\r
\`\`\`\r
\r
### The \`{{output}}\` token\r
\r
Any step after a blocking command step can reference the captured output\r
of the **most recent completed command step** via the \`{{output}}\` token\r
(single-brace \`{output}\` also works). Before any command step has run,\r
it resolves to an empty string. It works in \`message:\`, \`command:\`,\r
\`ask:\` — anywhere tokens are accepted — and is substituted before the\r
text is shown. Wrap it in backticks in your Markdown for monospace\r
rendering. Multi-line output renders naturally; truncated output starts\r
with the \`…\` marker.\r
\r
### Failure notices\r
\r
Failing command steps always record their **exit code**, regardless of\r
\`output:\`. Failure descriptions read:\r
\r
\`\`\`\r
Step failed (rc=2): env_check.exe --verify C:\\Projects\r
Last output:\r
  ERROR: missing PROD license\r
\`\`\`\r
\r
The \`Last output:\` block is appended only when the failing step sets\r
\`output: show\` or \`fail_only\`.\r
\r
### Behavior notes\r
\r
- \`output:\` applies **only to blocking command steps**. On \`run_after\`\r
  (or \`run\` with \`wait: false\`) it is ignored and a debug message is\r
  logged to the profiles log (the spawn is detached — nothing to capture).\r
- Because blocking commands are now captured, their output **no longer\r
  leaks into the ProFiles console**: child processes write to the capture\r
  buffer instead of the console (headless mode still prints notices).\r
- The captured output of every blocking command is also written to the\r
  profiles log as a \`COMMAND_OUTPUT\` event (line breaks escaped, one\r
  single-line entry per command), so it stays visible in the dedicated\r
  logger and the **web log viewer** regardless of the \`output:\` display\r
  mode. Successful commands log at INFO, failing ones at WARNING.\r
- In the **web UI**, the runner modal renders the last captured output\r
  below the completion banner, and each step's captured output in its\r
  detail panel.\r
- Output is decoded with the locale's preferred encoding; undecodable\r
  bytes become the Unicode replacement character (�).\r
\r
---\r
\r
## Timeout Behavior\r
\r
### Global Timeout\r
\r
Defined in \`hooks.timeout\` (default: 30 seconds).\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 60 # 60 seconds for all blocking steps\r
\`\`\`\r
\r
### Per-Step Timeout Override\r
\r
Each step can override the global timeout with its own \`timeout\` field:\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 30 # Global default\r
\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "quick_check.exe {{path}}"\r
      timeout: 5 # Overrides global — 5 seconds for this step only\r
    - action: run\r
      command: "slow_build.exe {{path}}"\r
      # Uses global 30s timeout\r
\`\`\`\r
\r
When a per-step \`timeout\` is set, it takes precedence over \`hooks.timeout\`.\r
A timeout results in a failure outcome (non-0 return code) and triggers the step's \`on_failure\` resolution.\r
\r
**Applies to**: \`run\`, \`check\`, and \`replace\` actions.\r
\r
### Asynchronous Commands (\`run_after\`)\r
\r
\`run_after\` steps are **not subject to timeout**:\r
\r
- They are launched in background\r
- Workflow continues immediately\r
- Spawn failures are silent\r
\r
---\r
\r
## Execution Phases (\`phase\`)\r
\r
Every step has an execution **phase** relative to the OS launch:\r
\r
| Value  | Semantics                                                                                          |\r
| ------ | -------------------------------------------------------------------------------------------------- |\r
| \`pre\`  | Default. Steps run before the launch decision — \`ask\` No / \`check\` failure / \`replace\` can all prevent the launch. |\r
| \`post\` | Steps run **only after a successful OS launch** of the matched file.                                |\r
\r
\`\`\`yaml\r
"*.pdf":\r
  - action: check              # pre (default)\r
    command: "env_check.exe --verify {{dir}}"\r
    on_failure: stop\r
  - action: notify             # post — only when the file actually launched\r
    phase: post\r
    message: "**{{filename}}** launched on {{hostname}} — {{date}}."\r
  - action: run_after          # post, still async-capable\r
    phase: post\r
    command: "backup_writer.exe index={{stem}} --time {{date}}"\r
\`\`\`\r
\r
### Rules\r
\r
- **\`replace\` + \`phase: post\` is a schema error** — a replace step *is* the launch, so it can only run before the OS launch.\r
- The post phase is **skipped entirely** (debug-logged) when the pre phase ends with \`ask: No\`, a failed \`check\` (\`on_failure: stop\`), a \`replace\` step, or when the OS launch itself fails.\r
- \`notify\`, \`run\`, \`run_after\` and \`check\` are all allowed with \`phase: post\`; \`on_failure\`, global \`failmode\`, \`if:\`, \`timeout:\`, \`ask:\` and tokens behave exactly as in the pre phase.\r
- An \`ask: No\` on a post step only stops the **post phase** — the launch already happened, so it never surfaces as an aborted launch.\r
- Post hooks complete **before** the app applies \`close_after_execute\` (the window closes only after the whole launch lifecycle).\r
\r
### \`run_after\` vs \`phase: post\`\r
\r
- \`run_after\` = an **async spawn** (fire-and-forget), valid in any phase.\r
- \`phase: post\` = a **synchronous guarantee** that the launch succeeded first; the step then decides sync (\`run\`) or async (\`run_after\`).\r
\r
> ⚠️ Don't repurpose \`run_after\` for post-launch intent: a \`run_after\` in the\r
> pre phase spawns *before* the launch, with no guarantee the launch ever\r
> happens (a preceding \`ask: No\`, \`check\` failure or \`replace\` can stop it).\r
\r
---\r
\r
## Conditional Execution (\`if\`)\r
\r
Each step can include an \`if\` condition that controls whether the step executes. The condition string is **token-substituted first** (same \`{{path}}\` / \`{{dir}}\` / \`{{date}}\` / … pipeline as \`command:\` and \`message:\`), then evaluated with the grammar below.\r
\r
### Condition Grammar\r
\r
| Syntax            | True when                                          |\r
| ----------------- | -------------------------------------------------- |\r
| \`env:VAR\`         | \`VAR\` is **set** (any value)                       |\r
| \`env:VAR=value\`   | \`VAR\` is set and **equals** \`value\`                |\r
| \`env:VAR!=value\`  | \`VAR\` is set and **differs** from \`value\`          |\r
| \`file:PATH\`       | \`PATH\` **exists** (file or directory)              |\r
| \`!COND\`           | \`COND\` evaluates to false (negates any form above) |\r
\r
\`\`\`yaml\r
entries:\r
  "*.mttl":\r
    - action: check\r
      command: "ping -n 1 fileserver01"\r
      if: "!file:{{dir}}\\\\offline.flag" # skip the check when an offline marker exists\r
      on_failure: warn\r
    - action: run\r
      command: "deploy_prod.exe {{path}}"\r
      if: "env:DEPLOY_ENV!=dev" # never on dev stations\r
      ask: "Deploy {{filename}}?"\r
    - action: run\r
      command: "deploy_prod.exe {{path}}"\r
      if: "!file:{{dir}}\\\\.prepared-{{date}}" # skip when already prepared today\r
\`\`\`\r
\r
### Behavior Notes\r
\r
- Empty or whitespace-only \`if:\` is treated as unset — the step always runs.\r
- **Unknown syntax** (anything outside the grammar) skips the step and emits a **debug log** so the misconfiguration is visible in the log.\r
- \`!\` is a strict prefix operator over the whole remaining condition (\`!file:X\`, \`!env:V\`, \`!env:V=x\` are all valid).\r
- \`file:\` existence uses \`os.path.exists()\` — case-sensitivity follows the OS. Only the characters right after \`file:\` / \`env:\` are grammar; the rest of the value is literal.\r
- If the condition is **not met**, the step is silently skipped — the workflow continues to the next step.\r
\r
---\r
\r
The engine uses a **scoring algorithm** to determine the most specific pattern.\r
\r
### Specificity Algorithm\r
\r
1. **Exact match** (\`manual.pdf\`) → Highest score\r
2. **\`?\` pattern** (\`test?.txt\`) → High score\r
3. **\`*\` pattern** (\`report_*.pdf\`) → Medium score\r
4. **Extension shorthand** (\`.pdf\`) → Lowest score\r
\r
### Priority Example\r
\r
\`\`\`yaml\r
hooks:\r
  entries:\r
    "*.mttl": # Low score — all .mttl\r
      - action: notify\r
        message: "Generic .mttl processing"\r
\r
    "special.mttl": # High score — exact file\r
      - action: notify\r
        message: "SPECIAL processing for special.mttl"\r
\r
    "test?.mttl": # Medium score — test1.mttl, test2.mttl\r
      - action: notify\r
        message: "Processing for test?.mttl"\r
\`\`\`\r
\r
**Results**:\r
\r
- \`special.mttl\` → Uses pattern \`special.mttl\` (exact)\r
- \`test1.mttl\` → Uses pattern \`test?.mttl\` (\`?\` > \`*\`)\r
- \`other.mttl\` → Uses pattern \`*.mttl\` (generic)\r
\r
### Implementation\r
\r
See \`src/profiles/core/environment/matcher.py\` for scoring algorithm.\r
\r
---\r
\r
## Complete Examples\r
\r
### Example 1: Standard Preparation Workflow\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 30\r
  entries:\r
    "*.mttl":\r
      - action: notify\r
        message: "# Launching {{filename}}\\\\nPreparing environment..."\r
\r
      - action: run\r
        command: "prepare_env.exe --file {{path}} --verbose"\r
        message: "**Preparing** {{stem}}..."\r
        ask: "Run preparation?"\r
        wait: true\r
        on_failure: stop\r
\r
      - action: run\r
        command: "validate_env.exe --check {{dir}}"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: run\r
        command: "notify_user.exe --done {{filename}}"\r
        message: "**Environment ready**\\\\nLaunching..."\r
\`\`\`\r
\r
### Example 2: Custom Launcher with Confirmation\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: abort\r
  timeout: 15\r
  entries:\r
    "*.exe":\r
      - action: notify\r
        message: "# Executing executable\\\\n**Warning** : Verify file origin."\r
        wait: true\r
\r
      - action: run\r
        command: "antivirus.exe --scan {{path}}"\r
        ask: "Scan with antivirus?"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: replace\r
        command: "sandbox_launcher.exe {{path}}"\r
        ask: "Execute in sandbox?"\r
        wait: true\r
        on_failure: stop\r
\`\`\`\r
\r
### Example 3: Logging and Audit\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 10\r
  entries:\r
    "*.pdf":\r
      - action: run_after\r
        command: "audit_logger.exe --opened {{filename}} --user {{username}} --time {{date}}"\r
        wait: false\r
\r
      - action: run_after\r
        command: "backup.exe {{path}} --destination \\\\\\\\server\\\\backup"\r
        wait: false\r
\`\`\`\r
\r
### Example 4: Conditional Workflow with Multiple Guards\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 30\r
  entries:\r
    "*.mttl":\r
      - action: run\r
        command: "check_dependencies.exe {{dir}}"\r
        ask: "Check dependencies?"\r
        wait: true\r
        on_failure: abort\r
\r
      - action: run\r
        command: "verify_deps_viewer.exe {{dir}}"\r
        message: "**Dependencies verified**"\r
        if: "env:SHOW_DEP_STATUS"\r
\r
      - action: run\r
        command: "prepare_data.exe {{path}}"\r
        ask: "Prepare data?"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: run\r
        command: "special_tool.exe {{path}} --mode=advanced"\r
        message: |\r
          # Advanced mode\r
          This tool applies **special processing** to {{stem}}.\r
        ask: "Execute: {{command}}"\r
        wait: true\r
        on_failure: stop\r
\`\`\`\r
\r
## Migrating from \`content:\`\r
\r
> ⚠️ **Breaking change** (no legacy alias, by design). Config files still\r
> using \`content:\` inside a workflow step fail YAML schema validation with\r
> the generic unknown-key error.\r
\r
| Old key                                           | New key                        |\r
| ------------------------------------------------- | ------------------------------ |\r
| \`content:\` on \`notify\`                            | \`message:\`                     |\r
| \`content:\` on \`run\`/\`check\`/\`replace\`/\`run_after\` | \`command:\`                     |\r
| \`{{content}}\` in \`ask:\`                           | \`{{command}}\` or \`{{message}}\` |\r
\r
### Before\r
\r
\`\`\`yaml\r
"*.mttl":\r
  - action: notify\r
    content: "# Launching {{filename}}\\\\nPreparing environment..."\r
  - action: run\r
    content: "prepare_env.exe --file {{path}}"\r
    ask: "Run preparation script for {{stem}}?"\r
\`\`\`\r
\r
### After\r
\r
\`\`\`yaml\r
"*.mttl":\r
  - action: notify\r
    message: "# Launching {{filename}}\\\\nPreparing environment..."\r
  - action: run\r
    command: "prepare_env.exe --file {{path}}"\r
    message: "**Preparing** {{stem}}..."\r
    ask: "Run preparation script for {{stem}}?"\r
\`\`\`\r
\r
Note the second benefit: a \`run\` step can now carry its own \`message:\` — the\r
separate \`notify\` step previously required to show text alongside a command\r
is often no longer needed (see [Message Display Rules](#message-display-rules)).\r
\r
### Validation errors you may see\r
\r
- \`content:\` inside a step → \`Extra inputs are not permitted\` (unknown key).\r
- \`notify\` without \`message:\` → \`a 'notify' step requires 'message'\`\r
  (the error names the hooks entry pattern, e.g. \`hooks entry '*.mttl'\`).\r
- \`run\` / \`check\` / \`replace\` / \`run_after\` without \`command:\` →\r
  \`a 'run' step requires 'command'\` (same pattern-aware error).\r
- \`command:\` on a \`notify\` step → **valid**, the key is ignored and a\r
  debug-level line is logged.\r
\r
---\r
\r
## Programming API\r
\r
For advanced users wanting to integrate the engine into their own code.\r
\r
### Main Module\r
\r
\`\`\`python\r
from profiles.core.environment.workflow import (\r
    run_workflow,\r
    WorkflowOutcome,\r
)\r
from profiles.core.config.models import WorkflowStep\r
\`\`\`\r
\r
### Programmatic Usage Example\r
\r
\`\`\`python\r
from pathlib import Path\r
from profiles.core.environment.workflow import run_workflow, WorkflowOutcome\r
from profiles.core.config.models import WorkflowStep\r
\r
# Define steps\r
steps = [\r
    WorkflowStep(\r
        action="notify",\r
        message="# Custom launch\\\\nFile: {{filename}}",\r
    ),\r
    WorkflowStep(\r
        action="run",\r
        command="prepare.exe {{path}}",\r
        message="**Preparing** the file...",\r
        wait=True,\r
        on_failure="stop",\r
    ),\r
    WorkflowStep(\r
        action="replace",\r
        command="custom_launcher.exe {{path}}",\r
        wait=True,\r
    ),\r
]\r
\r
# Execute workflow\r
file_path = Path("C:\\\\test.mttl")\r
outcome = run_workflow(\r
    steps=steps,\r
    file_path=file_path,\r
    headless=False,\r
    # ask_callback=custom_ask_handler,  # Optional\r
    # notify_callback=custom_notify_handler,  # Optional\r
)\r
\r
# Handle result\r
if outcome == WorkflowOutcome.CONTINUE:\r
    # Launch with default OS association\r
    launch_file(file_path)\r
elif outcome == WorkflowOutcome.SKIP_LAUNCH:\r
    # Workflow completed, no OS launch\r
    print("Workflow completed, no OS launch")\r
elif outcome == WorkflowOutcome.ABORT:\r
    # Workflow aborted (by user or error)\r
    print("Workflow aborted")\r
\`\`\`\r
\r
### Custom Callbacks\r
\r
\`\`\`python\r
def custom_ask_handler(message: str, pre_message: str | None) -> Literal["yes", "skip", "no"]:\r
    """Custom confirmation prompt.\r
\r
    \`\`pre_message\`\` carries the step's rendered Markdown \`\`message\`\` (None\r
    when the step has none); display it above the question when present.\r
    """\r
    if pre_message:\r
        print(pre_message)\r
    print(f"Question: {message}")\r
    response = input("[y/s/N]: ").strip().lower()\r
    if response in ("y", "yes"):\r
        return "yes"\r
    if response in ("s", "skip"):\r
        return "skip"\r
    return "no"\r
\r
\r
def custom_notify_handler(message: str, blocking: bool) -> None:\r
    """Custom notification."""\r
    print(f"[NOTICE] {message}")\r
\r
\r
# Use callbacks\r
outcome = run_workflow(\r
    steps=steps,\r
    file_path=file_path,\r
    ask_callback=custom_ask_handler,\r
    notify_callback=custom_notify_handler,\r
)\r
\`\`\`\r
\r
---\r
\r
## Troubleshooting\r
\r
### Problem: Hook Never Runs\r
\r
**Cause**: Pattern specificity or matching mismatch.\r
\r
**Solutions**:\r
\r
1. Verify pattern matches file (e.g., \`.mttl\` vs \`*.mttl\`)\r
2. Use more specific pattern (e.g., \`special.mttl\` instead of \`*.mttl\`)\r
3. Check file extension (case-sensitive?)\r
\r
**Debug**: Enable logging \`verbose: DEBUG\` in \`.profiles\`\r
\r
### Problem: Variables Remain Literal\r
\r
**Cause**: Incorrect token spelling.\r
\r
**Solutions**:\r
\r
1. Verify syntax: \`{{path}}\`, \`{{filename}}\`, \`{{dir}}\`, \`{{ext}}\`, \`{{stem}}\`\r
2. Ensure **double braces** on each side\r
3. Verify file exists (tokens require valid \`file_path\`)\r
\r
### Problem: Notification Dialog Doesn't Appear\r
\r
**Cause**: Headless mode, or the notification is waiting in the web UI.\r
\r
**Expected behavior**:\r
\r
- In web mode: The notification opens as a workflow modal in the frontend (check the desktop window / browser tab)\r
- In headless mode: Message printed to standard output\r
\r
**Solutions**:\r
\r
1. In web mode, look at the workflow modal in the frontend (it may be awaiting your confirmation)\r
2. In headless mode, check console for messages\r
\r
### Problem: Frequent Timeout\r
\r
**Cause**: Commands too slow for configured timeout.\r
\r
**Solutions**:\r
\r
1. Increase \`hooks.timeout\` in \`.profiles\`\r
2. Set a per-step \`timeout\` to override the global value for slow commands\r
3. Use \`action: run_after\` for long-running background commands\r
4. Optimize command to be faster\r
\r
### Problem: Workflow Doesn't Stop on Failure\r
\r
**Cause**: \`failmode\` or \`on_failure\` misconfigured.\r
\r
**Solutions**:\r
\r
1. Verify \`failmode: abort\` for strict behavior\r
2. Add \`on_failure: stop\` to critical steps\r
3. Use \`action: check\` for explicit validations\r
\r
### Problem: \`if\` Condition Step Not Running\r
\r
**Cause**: Environment variable check not met.\r
\r
**Solutions**:\r
\r
1. Verify the variable is set in the environment before launching\r
2. Use \`env:VAR\` for existence checks or \`env:VAR=value\` for equality\r
3. Remember: skipped steps are **silent** — no warning is logged\r
\r
---\r
\r
## Technical References\r
\r
### Source Files\r
\r
- **Workflow engine**: \`src/profiles/core/environment/workflow.py\`\r
- **Legacy hooks management**: \`src/profiles/core/environment/execution.py\`\r
- **Data models**: \`src/profiles/core/config/models.py\`\r
- **Confirmation dialog**: \`src/profiles/core/environment/interactions.py\`\r
- **Notification dialog**: \`src/profiles/core/environment/message_dialog.py\`\r
- **Markdown rendering**: \`src/profiles/core/environment/render.py\`\r
- **Pattern matching**: \`src/profiles/core/environment/matcher.py\`\r
\r
### Key Classes and Functions\r
\r
- \`WorkflowStep\`: Data model for a step\r
- \`run_workflow()\`: Main execution function\r
- \`WorkflowOutcome\`: Result enumeration (CONTINUE, SKIP_LAUNCH, ABORT)\r
- \`confirm_dialog_3way()\`: Yes/Skip/No dialog\r
- \`show_notify_dialog()\`: Notification dialog\r
- \`render_text()\`: Markdown rendering to GUI/Headless\r
\r
---\r
\r
_Document generated on 2026-08-07._\r
\r
---\r
\r
_End of reference._\r
`},{path:"hooks-guide.fr.md",group:"guides",pairId:"hooks-guide",lang:"fr",title:"Workflows de Lancement — Référence Complète",content:`# Workflows de Lancement — Référence Complète\r
\r
> 🏠 **[Accueil Documentation](./README.md)** |\r
> 📦 **[Installation](./installation-guide.fr.md)** |\r
> ⚙️ **[Configuration](./configuration-profile.fr.md)** |\r
> 🔧 **Workflows** |\r
> 📊 **[Colonnes Dynamiques](./columns-guide.en.md)** |\r
> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)**\r
\r
---\r
\r
Les workflows de lancement constituent un moteur puissant permettant d'exécuter une séquence d'actions autour de chaque lancement de fichier. Ce système offre une flexibilité accrue grâce à une syntaxe YAML structurée et des fonctionnalités avancées.\r
\r
**Moteur principal** : \`src/profiles/core/environment/workflow.py\`  \r
**Orchestration** : \`src/profiles/core/actions.py\` (\`launch_selected_file\`)  \r
**Configuration** : Section \`hooks\` dans votre fichier \`.profiles\`\r
\r
## Table des Matières\r
\r
1. [Syntaxe YAML et Structure](#syntaxe-yaml-et-structure)\r
2. [Actions Disponibles](#actions-disponibles)\r
3. [Règles d'Affichage des Messages](#règles-daffichage-des-messages)\r
4. [Confirmation Guards (ask)](#confirmation-guards-ask)\r
5. [Substitution de Jetons](#substitution-de-jetons)\r
6. [Notifications Riches (Markdown)](#notifications-riches-markdown)\r
7. [Gestion des Erreurs et Failmode](#gestion-des-erreurs-et-failmode)\r
8. [Comportement des Timeout](#comportement-des-timeout)\r
9. [Phases d'Exécution (\`phase\`)](#phases-dexécution-phase)\r
10. [Exécution Conditionnelle (\`if\`)](#exécution-conditionnelle-if)\r
11. [Spécificité des Motifs (Pattern Matching)](#spécificité-des-motifs-pattern-matching)\r
12. [Exemples Complets](#exemples-complets)\r
13. [Migration depuis \`content:\`](#migration-depuis-content)\r
14. [API de Programmation](#api-de-programmation)\r
15. [Dépannage](#dépannage)\r
\r
---\r
\r
## Syntaxe YAML et Structure\r
\r
Les workflows utilisent une structure YAML par étapes. Chaque entrée dans \`hooks.entries\` est un **motif glob** qui correspond à des noms de fichiers.\r
\r
Chaque étape porte deux clés à rôle dédié : **\`command:\`** — le modèle de commande shell — et **\`message:\`** — un message Markdown affiché à l'utilisateur. Les deux clés sont acceptées sur chaque action ; celle qui est requise dépend de l'action. Une étape peut aussi porter une clé optionnelle **\`phase:\`** (\`pre\` par défaut, \`post\` pour s'exécuter après le lancement OS — voir [Phases d'Exécution](#phases-dexécution-phase)).\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn # Mode d'échec global : "warn" | "abort" | "skip"\r
  timeout: 30 # Timeout par défaut en secondes pour les étapes bloquantes\r
  entries:\r
    "*.mttl": # Motif glob (tous les fichiers .mttl)\r
      - action: notify\r
        message: "# Lancement de {{filename}}\\\\nPréparation de l'environnement..."\r
      - action: run\r
        command: "prepare_env.exe --file {{path}}"\r
        message: "**Préparation** de {{stem}}..."\r
        ask: "Exécuter le script de préparation ?"\r
        wait: true\r
        on_failure: stop\r
      - action: replace\r
        command: "special_launcher.exe {{path}}"\r
        ask: "Utiliser le lanceur spécial ?"\r
        wait: true\r
        on_failure: warn\r
\r
    "special.mttl": # Motif plus spécifique (fichier exact)\r
      - action: notify\r
        message: "**Traitement spécial** pour ce fichier."\r
      - action: run_after\r
        command: "logger.exe --special {{filename}}"\r
        wait: false\r
\`\`\`\r
\r
> ⚠️ **Changement cassant** : l'ancienne clé surchargée \`content:\` n'est plus\r
> reconnue — une configuration qui l'utilise encore échoue à la validation de\r
> schéma. Voir [Migration depuis \`content:\`](#migration-depuis-content).\r
\r
### Syntaxe des Motifs Glob\r
\r
| Motif          | Description                  | Exemple                    |\r
| -------------- | ---------------------------- | -------------------------- |\r
| \`*\`            | Zéro ou plusieurs caractères | \`*.pdf\`, \`report_*.txt\`    |\r
| \`?\`            | Un seul caractère            | \`test?.txt\`, \`data?.csv\`   |\r
| \`.ext\`         | Raccourci pour \`*.ext\`       | \`.mttl\`, \`.pdf\`            |\r
| \`filename.ext\` | Correspondance exacte        | \`manual.pdf\`, \`readme.txt\` |\r
\r
**Règle de priorité** : Lorsqu'un fichier correspond à plusieurs motifs, le moteur sélectionne le **plus spécifique** :\r
\r
1. Correspondance exacte (\`manual.pdf\`) > \`?\` > \`*\` > \`.ext\`\r
2. Les motifs plus spécifiques **écrasent** les motifs génériques\r
\r
---\r
\r
## Actions Disponibles\r
\r
Le moteur supporte **cinq types d'actions**, chacune avec un comportement spécifique :\r
\r
### 1. \`notify\` — Notification Utilisateur\r
\r
Affiche un message à l'utilisateur avec support du Markdown.\r
\r
\`\`\`yaml\r
- action: notify\r
  message: "# Titre\\\\n**Message important**\\\\n*Note: Ceci est une italique*"\r
  wait: true # Bloque jusqu'à ce que l'utilisateur ferme le dialogue\r
\`\`\`\r
\r
**Comportement** :\r
\r
- **Mode web (par défaut)** : La notification s'affiche dans une modale de workflow du frontend web (la fenêtre de bureau / le navigateur attend la confirmation utilisateur pour les étapes bloquantes)\r
- **Mode headless** : Imprime le message formaté sur la sortie standard\r
- **Toujours réussi** : Ne peut pas échouer, donc \`on_failure\` est ignoré\r
- **Support Markdown** : Markdown GitHub-flavored (voir [Notifications Riches](#notifications-riches-markdown))\r
\r
### 2. \`run\` — Exécution Synchronisée\r
\r
Exécute une commande shell et attend la fin de l'exécution.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "prepare_env.exe --file {{path}} --verbose"\r
  wait: true # Attend la fin (défaut)\r
  on_failure: stop # stop | warn | continue\r
  timeout: 15 # Optionnel : surcharge du timeout global (secondes)\r
  if: "env:DEBUG" # Optionnel : n'exécute que si DEBUG est défini\r
\`\`\`\r
\r
**Comportement** :\r
\r
- **Bloquant** : Le workflow attend la fin de la commande\r
- **Capture la sortie** : stdout/stderr capturés (non affichés par défaut)\r
- **Code de retour** : 0 = succès, non-0 = échec\r
- **Gestion d'échec** : Respecte \`on_failure\` (voir section [Gestion des Erreurs](#gestion-des-erreurs-et-failmode))\r
\r
### 3. \`run_after\` — Exécution Asynchrone\r
\r
Lance une commande en arrière-plan et continue immédiatement.\r
\r
\`\`\`yaml\r
- action: run_after\r
  command: "logger.exe --opened {{filename}} --async"\r
  wait: false # Toujours false pour run_after\r
\`\`\`\r
\r
**Comportement** :\r
\r
- **Non-bloquant** : Le workflow continue immédiatement\r
- **Processus détaché** : Le processus enfant est indépendant\r
- **Toujours réussi** : Ne peut pas échouer (échecs silencieux)\r
- **Usage typique** : Logging, notifications, nettoyage asynchrone\r
\r
### 4. \`replace\` — Remplacement du Lancement OS\r
\r
Exécute une commande **à la place** du lancement OS par défaut.\r
\r
\`\`\`yaml\r
- action: replace\r
  command: "special_launcher.exe {{path}} --custom-args"\r
  ask: "Utiliser le lanceur spécial ?"\r
  wait: true\r
\`\`\`\r
\r
**Comportement** :\r
\r
- **Remplace le lancement OS** : La commande est exécutée INSTEAD de l'association OS\r
- **Workflow terminé** : Après \`replace\`, le workflow se termine (pas de lancement OS)\r
- **Blocage** : Attend la fin de la commande (si \`wait: true\`)\r
- **Usage typique** : Lanceurs personnalisés, émulateurs, environnements spéciaux\r
\r
### 5. \`check\` — Vérification de Condition\r
\r
Exécute une commande et vérifie son code de retour.\r
\r
\`\`\`yaml\r
- action: check\r
  command: "env_check.exe --verify {{dir}}"\r
  wait: true\r
  on_failure: warn\r
\`\`\`\r
\r
**Comportement** :\r
\r
- **Bloquant** : Attend la fin de la commande\r
- **Vérification explicite** : Utilisé pour valider des préconditions\r
- **Gestion d'échec** : Respecte \`on_failure\`\r
- **Usage typique** : Vérification d'environnement, pré-requis, validations\r
\r
---\r
\r
## Règles d'Affichage des Messages\r
\r
Chaque étape accepte une clé \`message:\` optionnelle — c'est ce qui permet aux\r
étapes de commande de *parler à l'utilisateur* (auparavant seules les étapes\r
\`notify\` pouvaient afficher du texte).\r
\r
| Action       | \`command:\`                    | \`message:\`                                                        |\r
| ------------ | ----------------------------- | ----------------------------------------------------------------- |\r
| \`notify\`     | Ignorée (journalisée en debug)| **Requise.** Rendue en Markdown (voir ci-dessous)                 |\r
| \`run\`        | **Requise.** Exécutée         | Optionnelle — voir règles ci-dessous                              |\r
| \`check\`      | **Requise.** Exécutée         | Optionnelle — comme \`run\`                                         |\r
| \`replace\`    | **Requise.** Exécutée         | Optionnelle — comme \`run\`                                         |\r
| \`run_after\`  | **Requise.** Lancée en fond   | Optionnelle — affichée en notice non-bloquante au démarrage       |\r
\r
Pour les étapes \`run\` / \`check\` / \`replace\` / \`run_after\` portant un \`message:\` :\r
\r
- **Avec un garde \`ask:\`** — le dialogue Oui/Passer/Non affiche d'abord le\r
  \`message\` Markdown rendu, **puis la question \`ask\` en dessous**. Sans\r
  \`message:\`, le dialogue affiche la question seule (comportement inchangé).\r
- **Sans garde \`ask:\`** — le message est affiché comme une **notice\r
  non-bloquante** (notification de l'UI web ; headless : imprimée sur stdout)\r
  et la commande s'exécute. C'est la fonctionnalité que l'ancienne clé\r
  \`content:\` ne pouvait pas exprimer : une étape \`run\` qui s'explique sans\r
  étape \`notify\` séparée.\r
\r
**Les étapes \`notify\` avec une garde \`ask:\`** suivent la même règle\r
d'interaction unique : le dialogue ask composé **est** l'affichage de la\r
notification. Répondre **Oui** complète l'étape et le workflow avance —\r
aucune seconde porte bloquante « Continue Workflow » n'apparaît ensuite.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "prepare_env.exe --file {{path}}"\r
  message: "**Préparation** de {{stem}} — cela peut prendre quelques secondes."\r
  # Pas de ask : le message apparaît en notice non-bloquante pendant la commande.\r
\`\`\`\r
\r
---\r
\r
## Confirmation Guards (ask)\r
\r
Chaque étape peut être protégée par une invite de confirmation **Oui/Passer/Non**.\r
\r
\`\`\`yaml\r
- action: run\r
  command: "dangerous_operation.exe {{path}}"\r
  ask: "Êtes-vous sûr de vouloir exécuter cette opération dangereuse ?"\r
\`\`\`\r
\r
### Comportement des Choix\r
\r
| Choix             | Action                   | Résultat                                                 |\r
| ----------------- | ------------------------ | -------------------------------------------------------- |\r
| **Oui**           | Exécute l'étape actuelle | Continue au prochain étape                               |\r
| **Passer** (Skip) | Ignore l'étape actuelle  | Passe au **prochain** étape                              |\r
| **Non**           | Aborte immédiatement     | **Arrête tout le workflow** (et le lancement du fichier) |\r
\r
### Comportement sur Dernier Étape\r
\r
Si l'utilisateur choisit **Passer** sur le **dernier** étape :\r
\r
- Le workflow se termine\r
- Le lancement OS est **sauté** (SKIP_LAUNCH)\r
\r
### Web UI : « Launch now » (contournement)\r
\r
La modale de workflow web porte un bouton **Launch now** à côté du bouton de\r
fermeture (actif tant qu'un prompt est affiché) :\r
\r
- Sur un prompt de phase pré, il **passe toutes les étapes pré restantes,\r
  effectue immédiatement le lancement OS, puis laisse la phase \`post\`\r
  s'exécuter normalement**. C'est le chemin explicite « je veux le\r
  lancement » — y compris au-delà des étapes \`replace\`, dont l'intention est\r
  volontairement ignorée. Les étapes sautées sont enregistrées\r
  « Bypassed by user » dans la liste des étapes.\r
- Sur un prompt de phase post (lancement OS déjà effectué), il devient\r
  **Skip rest** et termine simplement le workflow post-lancement.\r
- Pendant un prompt ask, le clavier répond directement : **Y** = Oui,\r
  **S** = Passer, **N** = Non ; **Enter** active l'action principale du\r
  prompt (Oui, ou Exécuter/Continuer sur les prompts notify et notice).\r
\r
### Exemple avec Multiple Guards\r
\r
\`\`\`yaml\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "prepare.exe {{path}}"\r
      ask: "Préparer le fichier ?" # Oui/Passer/Non\r
\r
    - action: notify\r
      message: "Environnement préparé."\r
\r
    - action: run\r
      command: "validate.exe {{path}}"\r
      ask: "Valider avant lancement ?" # Oui/Passer/Non\r
\r
    - action: replace\r
      command: "special_launcher.exe {{path}}"\r
      ask: "Utiliser lanceur spécial ?" # Oui/Passer/Non\r
\`\`\`\r
\r
**Scénarios** :\r
\r
- **Oui → Oui → Oui** : Tous les étapes exécutés, lanceur spécial utilisé\r
- **Oui → Passer → Oui** : Étape 3 (validate) sautée par son garde, tous les autres étapes exécutés — lanceur spécial utilisé\r
- **Passer** (premier) : Étape 1 sautée par son garde, le workflow continue à l'étape suivante\r
- **Non** (n'importe où) : Workflow aborté, fichier **non lancé**\r
\r
> **Remarque** : **Passer** n'affecte que l'étape dont le garde a été répondu — l'étape suivante s'exécute quand même (et pose son propre garde, le cas échéant).\r
\r
---\r
\r
## Substitution de Jetons\r
\r
Le moteur substitue automatiquement des **placeholders** au moment de l'exécution.\r
\r
### Jetons Disponibles\r
\r
| Jeton          | Valeur                        | Exemple                      |\r
| -------------- | ----------------------------- | ---------------------------- |\r
| \`{{path}}\`     | Chemin absolu du fichier      | \`C:\\\\Projects\\\\test.mttl\`    |\r
| \`{{dir}}\`      | Dossier parent du fichier     | \`C:\\\\Projects\\\\\`             |\r
| \`{{filename}}\` | Nom du fichier avec extension | \`test.mttl\`                  |\r
| \`{{stem}}\`     | Nom du fichier sans extension | \`test\`                       |\r
| \`{{ext}}\`      | Extension (avec point)        | \`.mttl\`                      |\r
| \`{{command}}\`  | \`command\` résolue de l'étape  | Utile dans les invites \`ask\` |\r
| \`{{message}}\`  | \`message\` résolu de l'étape   | Utile dans les invites \`ask\` |\r
| \`{{username}}\` | Nom d'utilisateur             | \`alice\`                      |\r
| \`{{hostname}}\` | Nom de machine                | \`workstation-01\`             |\r
| \`{{date}}\`     | Date du jour (ISO 8601)       | \`2026-08-29\`                 |\r
\r
> **Sécurité shell** : les valeurs insérées dans un template\r
> **\`command:\`** sont quotées comme un argument shell unique (POSIX \`sh\` /\r
> Windows \`cmd\`), donc un nom de fichier contenant des espaces ou des\r
> métacaractères shell ne peut jamais exécuter du shell injecté. Entourer\r
> un jeton de guillemets dans le template est optionnel — \`tool.exe\r
> {{path}}\` et \`tool.exe "{{path}}"\` se comportent identiquement (les\r
> guillemets du template sont consommés). **\`message:\`** et **\`ask:\`**\r
> affichent les valeurs telles quelles : ce sont des textes d'affichage,\r
> jamais exécutés.\r
\r
### Exemples d'Utilisation\r
\r
\`\`\`yaml\r
entries:\r
  "*.pdf":\r
    - action: notify\r
      message: "# Ouverture de {{filename}}\\\\nChemin : {{path}}"\r
\r
    - action: run\r
      command: "tracker.exe --log {{filename}} --dir {{dir}}"\r
\r
    - action: run_after\r
      command: "backup.exe {{path}} --timestamp {{date}}"\r
\`\`\`\r
\r
### Jetons \`{{command}}\` / \`{{message}}\` — Valeurs de l'Étape Courante\r
\r
Les jetons \`{{command}}\` et \`{{message}}\` sont substitués avec la commande et le message de l'étape courante. Utile pour les invites de confirmation :\r
\r
\`\`\`yaml\r
- action: run\r
  command: "special_tool.exe {{path}} --mode=advanced"\r
  message: |\r
    # Mode avancé\r
    Cet outil applique un **traitement spécial** à {{stem}}.\r
  ask: "Exécuter : {{command}}"\r
\`\`\`\r
\r
**Résultat** : Le dialogue affiche d'abord le message Markdown, puis "Exécuter : special_tool.exe test.mttl --mode=advanced". Les deux formes \`{{jeton}}\` et \`{jeton}\` (accolades simples) sont acceptées.\r
\r
---\r
\r
## Notifications Riches (Markdown)\r
\r
Les champs \`message:\` du workflow sont rendus en **Markdown GitHub-flavored**\r
dans le frontend web (via [react-markdown](https://github.com/remarkjs/react-markdown) ;\r
le HTML brut n'est jamais rendu). Le mode headless dégrade en texte plat.\r
\r
### Syntaxe Supportée\r
\r
| Syntaxe         | Rendu (web)               | Exemple                                |\r
| --------------- | ------------------------- | -------------------------------------- |\r
| \`# Titre\`       | Heading niveau 1          | \`# Lancement en cours\`                 |\r
| \`## Sous-titre\` | Heading niveau 2          | \`## Préparation...\`                    |\r
| \`### Section\`   | Heading niveau 3          | \`### Détails...\`                       |\r
| \`**gras**\`      | Texte en gras             | \`**Important** : Vérifiez les données\` |\r
| \`*italique*\`    | Texte en italique         | \`*Note* : Ceci est optionnel\`          |\r
| \`~~barré~~\`     | Texte barré               | \`~~obsolète~~\`                         |\r
| \`\` \`code\` \`\`    | Texte en police fixe      | \`\` \`commande.exe --arg\` \`\`             |\r
| \`- item\`        | Liste non ordonnée        | \`- Première étape\`                     |\r
| \`1. item\`       | Liste ordonnée            | \`1. Première étape\`                    |\r
| \`> citation\`    | Bloc de citation          | \`> Mode lecture seule\`                 |\r
| \`[texte](url)\`  | Lien (ouvre l'externe)    | \`[docs](https://example.com)\`          |\r
| \`![alt](url)\`   | Image                     | \`![graphique](https://example.com/c.png)\` |\r
| \`\\| a \\| b \\|\`  | Tableau (GFM)             | en-tête + lignes séparées par \`---\`    |\r
| \`\\\\n\`           | Nouvelle ligne            | \`Ligne 1\\\\nLigne 2\`                    |\r
\r
Un **bloc de code clôturé** (trois accents graves) s'affiche dans une boîte\r
monospace :\r
\r
\`\`\`\`\r
\`\`\`\r
prepare.exe --file {{path}}\r
\`\`\`\r
\`\`\`\`\r
\r
Les vraies nouvelles lignes simples coupent aussi la ligne (comme les\r
commentaires GitHub) : \`Ligne 1\\\\nLigne 2\` et les scalaires YAML multi-lignes\r
se comportent identiquement.\r
\r
### Exemple Complet de Notification\r
\r
\`\`\`yaml\r
- action: notify\r
  message: |\r
    # Lancement de {{filename}}\r
\r
    **Statut** : Préparation de l'environnement...\r
\r
    *Note* : Cette opération peut prendre quelques secondes.\r
\r
    Commande : \`prepare_env.exe --file {{path}}\`\r
\`\`\`\r
\r
**Rendu Web** (frontend par défaut) :\r
\r
- Markdown GitHub-flavored complet ; le HTML brut est échappé, jamais exécuté\r
- Les liens s'ouvrent dans un nouveau contexte (\`target="_blank"\`, \`rel="noopener"\`)\r
\r
**Rendu Headless** :\r
\r
- Texte plat avec escape sequences ; Markdown en ligne stripé\r
- Liens/images réduits à \`label (url)\` ; blocs de code clôturés conservent\r
  leur contenu sans les lignes de marqueurs \`\`\` ; les autres structures de\r
  bloc (listes, tableaux, citations) restent en lignes littérales\r
- Voir \`render_text()\` dans \`src/profiles/core/environment/render.py\`\r
\r
---\r
\r
## Gestion des Erreurs et Failmode\r
\r
### Paramètres Globaux\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn # Comportement par défaut pour les échecs\r
  timeout: 30 # Timeout en secondes pour les étapes bloquantes\r
\`\`\`\r
\r
### Modes d'Échec (\`failmode\`)\r
\r
| Mode    | Comportement                                      | Usage                                |\r
| ------- | ------------------------------------------------- | ------------------------------------ |\r
| \`warn\`  | Avertit l'utilisateur, continue au prochain étape | **Défaut** — tolérant aux erreurs    |\r
| \`abort\` | Annule immédiatement le workflow                  | Strict — échec = arrêt total         |\r
| \`skip\`  | Sauté le reste du workflow, retourne SKIP_LAUNCH  | Arrêter proprement sans lancement OS |\r
\r
### Paramètre \`on_failure\` par Étape\r
\r
Chaque étape peut surcharger le \`failmode\` global :\r
\r
\`\`\`yaml\r
- action: run\r
  command: "critical_setup.exe {{path}}"\r
  on_failure: abort # Surcharge le failmode global\r
\`\`\`\r
\r
**Valeurs possibles** :\r
\r
- \`stop\` : Arrête le workflow (équivalent à \`abort\`)\r
- \`warn\` : Avertit mais continue (équivalent à \`warn\`)\r
- \`continue\` : Supprime l'erreur et continue (similaire à \`warn\` mais sans avertissement)\r
\r
### Hiérarchie de Priorité\r
\r
1. **\`on_failure\` par étape** > \`failmode\` global\r
2. **\`abort\`** (motif) > \`failmode\` global\r
3. **\`requires_success: false\`** (legacy) > \`requires_success: true\`\r
\r
### Comportement sur Timeout\r
\r
Un timeout compte comme un **échec** (code de retour non-0) :\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 10 # Timeout court\r
\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "slow_command.exe {{path}}"\r
      # Si > 10s : timeout → échec → failmode appliqué\r
\`\`\`\r
\r
---\r
\r
## Comportement des Timeout\r
\r
### Timeout Global\r
\r
Défini dans \`hooks.timeout\` (défaut : 30 secondes).\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 60 # 60 secondes pour tous les étapes bloquants\r
\`\`\`\r
\r
### Timeout par Étape (override)\r
\r
Chaque étape peut surcharger le timeout global avec son propre champ \`timeout\` :\r
\r
\`\`\`yaml\r
hooks:\r
  timeout: 30 # Timeout global par défaut\r
\r
entries:\r
  "*.mttl":\r
    - action: run\r
      command: "quick_check.exe {{path}}"\r
      timeout: 5 # Surcharge — 5 secondes pour cette étape seulement\r
    - action: run\r
      command: "slow_build.exe {{path}}"\r
      # Utilise le timeout global de 30s\r
\`\`\`\r
\r
Lorsqu'un \`timeout\` par étape est défini, il prend le pas sur \`hooks.timeout\`.\r
Un timeout entraîne un résultat d'échec (code de retour non-0) et déclenche la résolution \`on_failure\` de l'étape.\r
\r
**S'applique à** : les actions \`run\`, \`check\`, et \`replace\`.\r
\r
### Commandes Asynchrones (\`run_after\`)\r
\r
Les étapes \`run_after\` **ne sont pas sujettes au timeout** :\r
\r
- Elles sont lancées en arrière-plan\r
- Le workflow continue immédiatement\r
- Les échecs de spawn sont silencieux\r
\r
---\r
\r
## Phases d'Exécution (\`phase\`)\r
\r
Chaque étape possède une **phase** d'exécution par rapport au lancement OS :\r
\r
| Valeur | Sémantique                                                                                                  |\r
| ------ | ------------------------------------------------------------------------------------------------------------ |\r
| \`pre\`  | Par défaut. Les étapes s'exécutent avant la décision de lancement — \`ask: No\`, échec de \`check\` ou \`replace\` peuvent empêcher le lancement. |\r
| \`post\` | Les étapes s'exécutent **uniquement après un lancement OS réussi** du fichier correspondant.                  |\r
\r
\`\`\`yaml\r
"*.pdf":\r
  - action: check              # pre (défaut)\r
    command: "env_check.exe --verify {{dir}}"\r
    on_failure: stop\r
  - action: notify             # post — seulement si le fichier a réellement été lancé\r
    phase: post\r
    message: "**{{filename}}** lancé sur {{hostname}} — {{date}}."\r
  - action: run_after          # post, toujours asynchrone\r
    phase: post\r
    command: "backup_writer.exe index={{stem}} --time {{date}}"\r
\`\`\`\r
\r
### Règles\r
\r
- **\`replace\` + \`phase: post\` est une erreur de schéma** — une étape replace *est* le lancement, elle ne peut donc s'exécuter qu'avant le lancement OS.\r
- La phase post est **entièrement ignorée** (journalisée en debug) lorsque la phase pre se termine par \`ask: No\`, un \`check\` échoué (\`on_failure: stop\`), une étape \`replace\`, ou lorsque le lancement OS lui-même échoue.\r
- \`notify\`, \`run\`, \`run_after\` et \`check\` sont tous autorisés avec \`phase: post\` ; \`on_failure\`, \`failmode\`, \`if:\`, \`timeout:\`, \`ask:\` et les jetons se comportent exactement comme en phase pre.\r
- Un \`ask: No\` sur une étape post n'arrête que la **phase post** — le lancement a déjà eu lieu, il n'apparaît donc jamais comme un lancement annulé.\r
- Les hooks post se terminent **avant** que l'application n'applique \`close_after_execute\` (la fenêtre se ferme uniquement après tout le cycle de lancement).\r
\r
### \`run_after\` vs \`phase: post\`\r
\r
- \`run_after\` = un **spawn asynchrone** (fire-and-forget), valide dans toute phase.\r
- \`phase: post\` = une **garantie synchrone** que le lancement a réussi d'abord ; l'étape décide ensuite de manière synchrone (\`run\`) ou asynchrone (\`run_after\`).\r
\r
> ⚠️ Ne détournez pas \`run_after\` pour un usage post-lancement : un \`run_after\`\r
> en phase pre s'exécute *avant* le lancement, sans garantie que celui-ci ait\r
> jamais lieu (un \`ask: No\`, un échec de \`check\` ou un \`replace\` peuvent\r
> l'empêcher).\r
\r
---\r
\r
## Exécution Conditionnelle (\`if\`)\r
\r
Chaque étape peut inclure une condition \`if\` qui contrôle si l'étape s'exécute. La chaîne de condition est **d'abord substituée par les jetons** (même pipeline \`{{path}}\` / \`{{dir}}\` / \`{{date}}\` / … que \`command:\` et \`message:\`), puis évaluée avec la grammaire ci-dessous.\r
\r
### Grammaire des Conditions\r
\r
| Syntaxe           | Vrai lorsque                                        |\r
| ----------------- | --------------------------------------------------- |\r
| \`env:VAR\`         | \`VAR\` est **défini** (n'importe quelle valeur)      |\r
| \`env:VAR=value\`   | \`VAR\` est défini et **vaut** \`value\`                |\r
| \`env:VAR!=value\`  | \`VAR\` est défini et **diffère** de \`value\`          |\r
| \`file:PATH\`       | \`PATH\` **existe** (fichier ou répertoire)           |\r
| \`!COND\`           | \`COND\` s'évalue à faux (négation de toute forme ci-dessus) |\r
\r
\`\`\`yaml\r
entries:\r
  "*.mttl":\r
    - action: check\r
      command: "ping -n 1 fileserver01"\r
      if: "!file:{{dir}}\\\\offline.flag" # ignore le check si un marqueur offline existe\r
      on_failure: warn\r
    - action: run\r
      command: "deploy_prod.exe {{path}}"\r
      if: "env:DEPLOY_ENV!=dev" # jamais sur les postes de dev\r
      ask: "Déployer {{filename}} ?"\r
    - action: run\r
      command: "deploy_prod.exe {{path}}"\r
      if: "!file:{{dir}}\\\\.prepared-{{date}}" # ignore si déjà préparé aujourd'hui\r
\`\`\`\r
\r
### Notes de Comportement\r
\r
- Un \`if:\` vide ou ne contenant que des espaces est traité comme absent — l'étape s'exécute toujours.\r
- **Syntaxe inconnue** (tout ce qui est hors grammaire) ignore l'étape et émet un **log de debug** afin que la mauvaise configuration soit visible dans les journaux.\r
- \`!\` est un opérateur de préfixe strict sur le reste de la condition (\`!file:X\`, \`!env:V\`, \`!env:V=x\` sont tous valides).\r
- L'existence \`file:\` utilise \`os.path.exists()\` — la sensibilité à la casse suit l'OS. Seuls les caractères juste après \`file:\` / \`env:\` sont de la grammaire ; le reste de la valeur est littéral.\r
- Si la condition **n'est pas remplie**, l'étape est silencieusement ignorée — le workflow continue à l'étape suivante.\r
\r
---\r
\r
Le moteur utilise un **algorithme de scoring** pour déterminer le motif le plus spécifique.\r
\r
### Algorithme de Spécificité\r
\r
1. **Correspondance exacte** (\`manual.pdf\`) → Score le plus élevé\r
2. **Motif \`?\`** (\`test?.txt\`) → Score élevé\r
3. **Motif \`*\`** (\`report_*.pdf\`) → Score moyen\r
4. **Raccourci extension** (\`.pdf\`) → Score le plus bas\r
\r
### Exemple de Priorité\r
\r
\`\`\`yaml\r
hooks:\r
  entries:\r
    "*.mttl": # Score bas — tous les .mttl\r
      - action: notify\r
        message: "Traitement générique .mttl"\r
\r
    "special.mttl": # Score élevé — fichier exact\r
      - action: notify\r
        message: "Traitement SPECIAL pour special.mttl"\r
\r
    "test?.mttl": # Score moyen — test1.mttl, test2.mttl\r
      - action: notify\r
        message: "Traitement pour test?.mttl"\r
\`\`\`\r
\r
**Résultats** :\r
\r
- \`special.mttl\` → Utilise le motif \`special.mttl\` (exact)\r
- \`test1.mttl\` → Utilise le motif \`test?.mttl\` (\`?\` > \`*\`)\r
- \`other.mttl\` → Utilise le motif \`*.mttl\` (générique)\r
\r
### Implémentation\r
\r
Voir \`src/profiles/core/environment/matcher.py\` pour l'algorithme de scoring.\r
\r
---\r
\r
## Exemples Complets\r
\r
### Exemple 1 : Workflow de Préparation Standard\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 30\r
  entries:\r
    "*.mttl":\r
      - action: notify\r
        message: "# Lancement de {{filename}}\\\\nPréparation de l'environnement..."\r
\r
      - action: run\r
        command: "prepare_env.exe --file {{path}} --verbose"\r
        message: "**Préparation** de {{stem}}..."\r
        ask: "Exécuter la préparation ?"\r
        wait: true\r
        on_failure: stop\r
\r
      - action: run\r
        command: "validate_env.exe --check {{dir}}"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: run\r
        command: "notify_user.exe --done {{filename}}"\r
        message: "**Environnement prêt**\\\\nLancement en cours..."\r
\`\`\`\r
\r
### Exemple 2 : Lanceur Personnalisé avec Confirmation\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: abort\r
  timeout: 15\r
  entries:\r
    "*.exe":\r
      - action: notify\r
        message: "# Exécution d'un exécutable\\\\n**Attention** : Vérifiez l'origine du fichier."\r
        wait: true\r
\r
      - action: run\r
        command: "antivirus.exe --scan {{path}}"\r
        ask: "Scanner avec antivirus ?"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: replace\r
        command: "sandbox_launcher.exe {{path}}"\r
        ask: "Exécuter en sandbox ?"\r
        wait: true\r
        on_failure: stop\r
\`\`\`\r
\r
### Exemple 3 : Logging et Audit\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 10\r
  entries:\r
    "*.pdf":\r
      - action: run_after\r
        command: "audit_logger.exe --opened {{filename}} --user {{username}} --time {{date}}"\r
        wait: false\r
\r
      - action: run_after\r
        command: "backup.exe {{path}} --destination \\\\\\\\server\\\\backup"\r
        wait: false\r
\`\`\`\r
\r
### Exemple 4 : Workflow Conditionnel avec Multiple Guards\r
\r
\`\`\`yaml\r
hooks:\r
  failmode: warn\r
  timeout: 30\r
  entries:\r
    "*.mttl":\r
      - action: run\r
        command: "check_dependencies.exe {{dir}}"\r
        ask: "Vérifier les dépendances ?"\r
        wait: true\r
        on_failure: abort\r
\r
      - action: run\r
        command: "verify_deps_viewer.exe {{dir}}"\r
        message: "**Dépendances vérifiées**"\r
        if: "env:SHOW_DEP_STATUS"\r
\r
      - action: run\r
        command: "prepare_data.exe {{path}}"\r
        ask: "Préparer les données ?"\r
        wait: true\r
        on_failure: warn\r
\r
      - action: run\r
        command: "special_tool.exe {{path}} --mode=advanced"\r
        message: |\r
          # Mode avancé\r
          Cet outil applique un **traitement spécial** à {{stem}}.\r
        ask: "Exécuter : {{command}}"\r
        wait: true\r
        on_failure: stop\r
\`\`\`\r
\r
---\r
\r
## Migration depuis \`content:\`\r
\r
> ⚠️ **Changement cassant** (aucun alias de compatibilité, voulu). Les\r
> fichiers de configuration utilisant encore \`content:\` dans une étape de\r
> workflow échouent à la validation de schéma avec l'erreur générique de clé\r
> inconnue.\r
\r
| Ancienne clé                                      | Nouvelle clé                   |\r
| ------------------------------------------------- | ------------------------------ |\r
| \`content:\` sur \`notify\`                           | \`message:\`                     |\r
| \`content:\` sur \`run\`/\`check\`/\`replace\`/\`run_after\`| \`command:\`                     |\r
| \`{{content}}\` dans \`ask:\`                         | \`{{command}}\` ou \`{{message}}\` |\r
\r
### Avant\r
\r
\`\`\`yaml\r
"*.mttl":\r
  - action: notify\r
    content: "# Lancement de {{filename}}\\\\nPréparation de l'environnement..."\r
  - action: run\r
    content: "prepare_env.exe --file {{path}}"\r
    ask: "Exécuter le script de préparation pour {{stem}} ?"\r
\`\`\`\r
\r
### Après\r
\r
\`\`\`yaml\r
"*.mttl":\r
  - action: notify\r
    message: "# Lancement de {{filename}}\\\\nPréparation de l'environnement..."\r
  - action: run\r
    command: "prepare_env.exe --file {{path}}"\r
    message: "**Préparation** de {{stem}}..."\r
    ask: "Exécuter le script de préparation pour {{stem}} ?"\r
\`\`\`\r
\r
Notez le second bénéfice : une étape \`run\` peut désormais porter son propre\r
\`message:\` — l'étape \`notify\` séparée, autrefois nécessaire pour afficher du\r
texte à côté d'une commande, n'est plus souvent utile (voir\r
[Règles d'Affichage des Messages](#règles-daffichage-des-messages)).\r
\r
### Erreurs de validation possibles\r
\r
- \`content:\` dans une étape → \`Extra inputs are not permitted\` (clé inconnue).\r
- \`notify\` sans \`message:\` → \`a 'notify' step requires 'message'\`\r
  (l'erreur nomme le motif d'entrée hooks, ex. \`hooks entry '*.mttl'\`).\r
- \`run\` / \`check\` / \`replace\` / \`run_after\` sans \`command:\` →\r
  \`a 'run' step requires 'command'\` (même erreur avec le motif).\r
- \`command:\` sur une étape \`notify\` → **valide**, la clé est ignorée et une\r
  ligne de log niveau debug est émise.\r
\r
---\r
\r
## API de Programmation\r
\r
Pour les utilisateurs avancés souhaitant intégrer le moteur dans leur propre code.\r
\r
### Module Principal\r
\r
\`\`\`python\r
from profiles.core.environment.workflow import (\r
    run_workflow,\r
    WorkflowOutcome,\r
)\r
from profiles.core.config.models import WorkflowStep\r
\`\`\`\r
\r
### Exemple d'Utilisation Programmée\r
\r
\`\`\`python\r
from pathlib import Path\r
from profiles.core.environment.workflow import run_workflow, WorkflowOutcome\r
from profiles.core.config.models import WorkflowStep\r
\r
# Définir les étapes\r
steps = [\r
    WorkflowStep(\r
        action="notify",\r
        message="# Lancement personnalisé\\\\nFichier : {{filename}}",\r
    ),\r
    WorkflowStep(\r
        action="run",\r
        command="prepare.exe {{path}}",\r
        message="**Préparation** du fichier...",\r
        wait=True,\r
        on_failure="stop",\r
    ),\r
    WorkflowStep(\r
        action="replace",\r
        command="custom_launcher.exe {{path}}",\r
        wait=True,\r
    ),\r
]\r
\r
# Exécuter le workflow\r
file_path = Path("C:\\\\test.mttl")\r
outcome = run_workflow(\r
    steps=steps,\r
    file_path=file_path,\r
    headless=False,\r
    # ask_callback=custom_ask_handler,  # Optionnel\r
    # notify_callback=custom_notify_handler,  # Optionnel\r
)\r
\r
# Traiter le résultat\r
if outcome == WorkflowOutcome.CONTINUE:\r
    # Lancer avec l'association OS par défaut\r
    launch_file(file_path)\r
elif outcome == WorkflowOutcome.SKIP_LAUNCH:\r
    # Workflow terminé, pas de lancement OS\r
    print("Workflow terminé, pas de lancement OS")\r
elif outcome == WorkflowOutcome.ABORT:\r
    # Workflow aborté (par utilisateur ou erreur)\r
    print("Workflow aborté")\r
\`\`\`\r
\r
### Callbacks Personnalisés\r
\r
\`\`\`python\r
def custom_ask_handler(message: str, pre_message: str | None) -> Literal["yes", "skip", "no"]:\r
    """Invite de confirmation personnalisée.\r
\r
    \`\`pre_message\`\` porte le \`\`message\`\` Markdown résolu de l'étape (None\r
    si absent) ; affichez-le au-dessus de la question lorsqu'il est présent.\r
    """\r
    if pre_message:\r
        print(pre_message)\r
    print(f"Question : {message}")\r
    response = input("[y/s/N]: ").strip().lower()\r
    if response in ("y", "yes"):\r
        return "yes"\r
    if response in ("s", "skip"):\r
        return "skip"\r
    return "no"\r
\r
\r
def custom_notify_handler(message: str, blocking: bool) -> None:\r
    """Notification personnalisée."""\r
    print(f"[NOTICE] {message}")\r
\r
\r
# Utiliser les callbacks\r
outcome = run_workflow(\r
    steps=steps,\r
    file_path=file_path,\r
    ask_callback=custom_ask_handler,\r
    notify_callback=custom_notify_handler,\r
)\r
\`\`\`\r
\r
---\r
\r
## Dépannage\r
\r
### Problème : Le Hook ne s'exécute jamais\r
\r
**Cause** : Spécificité du motif ou incohérence de correspondance.\r
\r
**Solutions** :\r
\r
1. Vérifier que le motif correspond au fichier (ex: \`.mttl\` vs \`*.mttl\`)\r
2. Utiliser un motif plus spécifique (ex: \`special.mttl\` au lieu de \`*.mttl\`)\r
3. Vérifier l'extension du fichier (case-sensitive ?)\r
\r
**Debug** : Activer le logging \`verbose: DEBUG\` dans \`.profiles\`\r
\r
### Problème : Les Variables Restent Littérales\r
\r
**Cause** : Orthographe incorrecte des jetons.\r
\r
**Solutions** :\r
\r
1. Vérifier la syntaxe : \`{{path}}\`, \`{{filename}}\`, \`{{dir}}\`, \`{{ext}}\`, \`{{stem}}\`\r
2. S'assurer d'utiliser **deux accolades** de chaque côté\r
3. Vérifier que le fichier existe (les jetons nécessitent un \`file_path\` valide)\r
\r
### Problème : Le Dialogue de Notification ne s'Affiche Pas\r
\r
**Cause** : Mode headless, ou notification en attente côté interface web.\r
\r
**Comportement attendu** :\r
\r
- En mode web : La notification s'ouvre dans une modale de workflow du frontend (vérifiez la fenêtre de bureau / l'onglet navigateur)\r
- En mode headless : Le message est imprimé sur la sortie standard\r
\r
**Solutions** :\r
\r
1. En mode web, regardez la modale de workflow dans le frontend (elle attend peut-être votre confirmation)\r
2. En mode headless, vérifiez la console pour les messages\r
\r
### Problème : Timeout Fréquent\r
\r
**Cause** : Commandes trop lentes pour le timeout configuré.\r
\r
**Solutions** :\r
\r
1. Augmenter \`hooks.timeout\` dans \`.profiles\`\r
2. Définir un \`timeout\` par étape pour surcharger la valeur globale pour les commandes lentes\r
3. Utiliser \`action: run_after\` pour les commandes longues en arrière-plan\r
4. Optimiser la commande pour qu'elle soit plus rapide\r
\r
### Problème : Étape \`if\` ne s'exécute Pas\r
\r
**Cause** : Vérification de variable d'environnement non remplie.\r
\r
**Solutions** :\r
\r
1. Vérifier que la variable est définie dans l'environnement avant le lancement\r
2. Utiliser \`env:VAR\` pour les vérifications d'existence ou \`env:VAR=value\` pour l'égalité\r
3. Se rappeler : les étapes ignorées sont **silencieuses** — aucun avertissement n'est journalisé\r
\r
### Problème : Workflow ne S'arrête Pas sur Échec\r
\r
**Cause** : \`failmode\` ou \`on_failure\` mal configuré.\r
\r
**Solutions** :\r
\r
1. Vérifier \`failmode: abort\` pour un comportement strict\r
2. Ajouter \`on_failure: stop\` aux étapes critiques\r
3. Utiliser \`action: check\` pour les validations explicites\r
\r
---\r
\r
## Références Techniques\r
\r
### Fichiers Source\r
\r
- **Moteur de workflow** : \`src/profiles/core/environment/workflow.py\`\r
- **Gestion des hooks legacy** : \`src/profiles/core/environment/execution.py\`\r
- **Modèles de données** : \`src/profiles/core/config/models.py\`\r
- **Dialogue de confirmation** : \`src/profiles/core/environment/interactions.py\`\r
- **Dialogue de notification** : \`src/profiles/core/environment/message_dialog.py\`\r
- **Rendu Markdown** : \`src/profiles/core/environment/render.py\`\r
- **Matching de motifs** : \`src/profiles/core/environment/matcher.py\`\r
\r
### Classes et Fonctions Clés\r
\r
- \`WorkflowStep\` : Modèle de données pour une étape\r
- \`run_workflow()\` : Fonction principale d'exécution\r
- \`WorkflowOutcome\` : Énumération des résultats (CONTINUE, SKIP_LAUNCH, ABORT)\r
- \`confirm_dialog_3way()\` : Dialogue Oui/Passer/Non\r
- \`show_notify_dialog()\` : Dialogue de notification\r
- \`render_text()\` : Rendu Markdown vers GUI/Headless\r
\r
---\r
\r
_Document généré le 2026-08-07._\r
\r
---\r
\r
_Fin de référence._\r
`},{path:"columns-guide.en.md",group:"guides",pairId:"columns-guide",lang:"en",title:"Dynamic Column Configuration",content:'# Dynamic Column Configuration\n\n> 🏠 **[Documentation Home](./README.md)** |\n> 📦 **[Installation](./installation-guide.en.md)** |\n> ⚙️ **[Configuration](./configuration-profile.en.md)** |\n> 🔧 **[Hooks](./hooks-guide.en.md)** | \n> 📊 **Dynamic Columns** |\n> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)**\n\n---\n\n## Overview\n\nProFiles supports **dynamic column extraction** via the `columns:` mapping in your YAML configuration file (`.profiles`). This allows you to automatically extract custom metadata from your filenames and display them in dedicated columns in the GUI.\n\n---\n\n## Configuration Reference\n\nEach column is defined under the `columns:` block with the following parameters:\n\n| Parameter    | Type    | Default                   | Description                                                                            |\n| ------------ | ------- | ------------------------- | -------------------------------------------------------------------------------------- |\n| `name`       | String  | *(falls back to key)*     | Friendly header label displayed in the GUI column heading.                             |\n| `width`      | Integer | `150` (or `600` for File) | Width of the column in pixels (used when `stretch` is `false`).                        |\n| `stretch`    | Boolean | `false`                   | Whether the column stretches to fill available space in the Treeview.                    |\n| `match`      | String  | **Required**              | Built-in keyword (`version`, `date`, `git_commit`, `type`, `filename`, `extension`, `path`, `size`, `size_bytes`, `modified`, `created`) or a raw regex pattern. |\n| `transform`  | String  | `None`                    | Replacement pattern with group backreferences. Supports `{group:N}` (e.g. `v{group:1}`) or standard `\\g<N>` / `\\N` syntax. Falls back to the whole match if omitted. For `modified`/`created`, `transform` is a strftime pattern (default `%Y-%m-%d %H:%M:%S`, local time); it is ignored for `path`. |\n| `priority`   | Integer | `0`                       | Order of extraction evaluation (higher numbers are evaluated first).                   |\n| `default`    | String  | `""`                      | Fallback value displayed if the pattern does not match.                                |\n\n### Transform Backreference Syntax\n\nThe `transform` field supports two equivalent backreference syntaxes:\n\n| Syntax       | Example              | Description                          |\n| ------------ | -------------------- | ------------------------------------ |\n| `{group:N}`  | `v{group:1}`         | User-friendly syntax (recommended).    |\n| `\\g<N>`      | `v\\g<1>`             | Standard Python regex syntax.        |\n| `\\N`         | `v\\1`                | Shorthand for `\\g<N>`.               |\n\nThe `{group:N}` syntax is translated to `\\g<N>` internally before calling\n`re.Pattern.expand()`, so all three forms are equivalent.\n\n---\n\n## Built-in Pattern Macros\n\nInstead of writing a custom regex, you can use a **built-in keyword** as the\n`match` value. Keywords are matched case-insensitively. If the `match` value\ndoesn\'t match a keyword, it\'s treated as a raw regex pattern.\n\n| Keyword       | Regex Pattern                                           | Extracts                          |\n| ------------- | ------------------------------------------------------- | --------------------------------- |\n| `version`     | `[-_]V(\\d+(?:\\.\\d+)*)(?=[^\\\\/]*\\.[a-zA-Z0-9]+$)`       | Version number after `_V` or `-V` |\n| `date`        | `(\\d{4}[-_]\\d{2}[-_]\\d{2}\\|\\d{8})`                      | ISO date or YYYYMMDD              |\n| `git_commit`  | `_g([a-f0-9]{7})`                                       | Short git commit hash             |\n| `type`        | `(PRO\\|ENG\\|DEV\\|TMP\\|DEBUG)(?!.*(?:PRO\\|ENG\\|DEV\\|TMP\\|DEBUG))` | Last environment type tag       |\n| `filename`    | `([^/\\\\]+)$`                                            | Filename without directory path   |\n| `extension`   | `\\.([^./\\\\]+)$`                                         | File extension (without dot)      |\n\n### File Attribute and Path Keywords\n\nFive keywords are not regexes: four resolve from a per-file `stat` snapshot and one\nfrom the display path itself. Like the macros above, they are matched\ncase-insensitively in the `match` field.\n\n| Keyword       | Extracts                                                                 | Example               |\n| ------------- | ------------------------------------------------------------------------ | --------------------- |\n| `size`        | Human-readable size, binary base (1 KB = 1024 B); exact bytes below 1 KB | `12.4 MB`, `512 B`    |\n| `size_bytes`  | Raw byte count (integer)                                                 | `13002394`            |\n| `modified`    | Last-modified time; `transform` is a strftime pattern (default `%Y-%m-%d %H:%M:%S`, local time) | `2026-11-25 14:03:07` |\n| `created`     | Creation time (on Linux, falls back to the inode-change time)            | `2026-11-25 09:41:22` |\n| `path`        | Containing directory of the display path (`transform` is ignored)        | `subdir` (`.` at the scan root) |\n\n> **Performance note** — the four attribute keywords cost one `stat` per file,\n> executed in the parallel worker pool, and only when such a column is configured\n> (or the filter query carries attribute operators). `path` is string-derived and\n> never triggers a stat. A configuration with no attribute column and no attribute\n> operator in the filter performs zero stats.\n\n```yaml\ncolumns:\n  Size:\n    name: Size\n    width: 110\n    stretch: false\n    match: size              # attribute keyword — human-readable size\n    priority: 20\n\n  Modified:\n    name: Modified\n    width: 150\n    stretch: false\n    match: modified          # transform = strftime pattern (local time)\n    transform: "%Y-%m-%d %H:%M"\n    priority: 10\n```\n\n### Using Built-in Macros\n\n```yaml\ncolumns:\n  Version:\n    name: Version\n    width: 100\n    stretch: false\n    match: version           # built-in keyword\n    transform: "{group:1}"\n    priority: 10\n\n  Date:\n    name: Date\n    width: 120\n    stretch: false\n    match: date              # built-in keyword\n    transform: "{group:1}"\n    priority: 15\n\n  Commit:\n    name: Commit\n    width: 100\n    stretch: false\n    match: git_commit        # built-in keyword\n    transform: "{group:1}"\n    priority: 20\n```\n\n---\n\n## Filtering with Attribute Operators\n\nThe **Filter** field (and the web UI filter bar) accepts attribute operators built\non the same keys as the keyword table above: `size`, `size_bytes` (aliases — same\nbytes), `modified` and `created`. Keys and units are **case-insensitive**\n(`SIZE:>10MB`). A token shaped `key:value` with a parseable value is evaluated\nagainst the file\'s attributes; everything else — quoted phrases and malformed\noperators included — falls back to the plain substring grammar documented in the\n[configuration reference](./configuration-profile.en.md#search-operators). There is\ndeliberately no `path` key: plain terms already substring-match the display path.\n\n### Comparison Forms\n\n| Expression               | Meaning                                                                        |\n| ------------------------ | ------------------------------------------------------------------------------ |\n| `size:>10mb`             | Size strictly greater than 10 MB (binary units)                                |\n| `size:<500kb`            | Size strictly less than 500 KB                                                 |\n| `size:1048576`           | Size equal to the operand (bare magnitude = equality)                          |\n| `size:1kb..1mb`          | Size range — inclusive on both ends                                            |\n| `modified:>2026-11-01`   | Modified on or after the local midnight of that date (Nov 1 files match)       |\n| `modified:<2026-11-01`   | Modified strictly before that local midnight (the whole day is excluded)       |\n| `modified:2026-11-01`    | Modified during that local day (bare date)                                     |\n| `modified:today`         | Modified during the local day of evaluation                                    |\n| `modified:<7d`           | Modified **within the last 7 days** (recent files)                             |\n| `modified:>7d`           | Modified **more than 7 days ago** (older files)                                |\n| `modified:1d..7d`        | File age between 1 and 7 days — inclusive                                      |\n| `created:…`              | Same grammar as `modified`, applied to the creation time                       |\n| `-size:>10mb`            | Negation — flips the operator\'s outcome                                        |\n| `"size:>10mb"`           | Quoted — literal substring, never an operator                                  |\n\n> **⚠️ Duration reading (GNU-find style)** — a duration bounds the file\'s **age**,\n> not its timestamp. The comparison direction is inverted compared to a naive\n> reading of the timestamp:\n>\n> - `modified:<7d` = age **less** than 7 days = modified **within the last 7 days** (recent files)\n> - `modified:>7d` = age **greater** than 7 days = modified **more than 7 days ago** (old files)\n\n### Operands\n\n| Kind     | Syntax                | Notes                                                                                                                                             |\n| -------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |\n| Size     | `10`, `10mb`, `1.5kb` | Binary units `b` `kb` `mb` `gb` `tb` (1 KB = 1024 B); a plain number is bytes; decimals allowed and floored to whole bytes                         |\n| Duration | `7d`, `12h`, `0.5w`   | Units `s` `m` `h` `d` `w` (seconds, minutes, hours, days, weeks); decimals floored (`<0.5d` = 12 hours)                                            |\n| Date     | `2026-11-01`, `today` | `YYYY-MM-DD` in local time; a date denotes its local midnight; `today` anchors to the local midnight of evaluation                                 |\n| Range    | `a..b` (no spaces)    | Inclusive at the named granularity: bytes for sizes, whole days for dates, ages for durations; each side resolves independently by its own kind (a date and a duration may be mixed), but mixing size with a date/duration side is invalid |\n\n### Fallback and Composition\n\n- **Fallback**: malformed operators are not errors — `size:abc`, a size operand on a\n  time key (`modified:>10mb`), a bare duration (`modified:7d`) or a broken range\n  (`1..2..3`) are matched as literal substrings, exactly like any plain term.\n- **Composition** follows the Google-style grammar: a space is an implicit AND, `OR`\n  separates alternatives, `-term` excludes and `+term` forces inclusion.\n- **Clock**: date and duration comparisons read the clock **at evaluation time**, so\n  `today` and `<7d` stay honest in a long-lived session.\n- **Cost**: a filter carrying at least one attribute operator makes the scan perform\n  one `stat` per candidate file (in the parallel worker pool); a filter without\n  attribute operators never stats.\n- **Parity**: the web UI filter bar implements the identical grammar (both parsers\n  are tested against the same shared fixtures).\n\n---\n\n## Step-by-Step Examples\n\n### 1. Extracting Device Codes\n\nGiven filenames formatted as:\n\n```text\nDevice_ABC123_V01.mttl\nDevice_XYZ789_V02.mttl\n```\n\nAdd this to your YAML configuration file:\n\n```yaml\ncolumns:\n  Device:\n    name: Device\n    width: 120\n    stretch: false\n    match: "Device_([A-Z0-9]+)"\n    transform: "{group:1}"\n    priority: 10\n    default: "Unknown"\n```\n\n### 2. Extracting Versions\n\nGiven filenames containing version tags like `_V1.0.2-beta`:\n\n```yaml\ncolumns:\n  Version:\n    name: Version\n    width: 150\n    stretch: false\n    match: \'_V([^\\\\/]+)\'\n    transform: "{group:1}"\n    priority: 20\n```\n\n---\n\n## Complete YAML Configuration Example\n\n```yaml\ndefaults:\n  title: ProFiles Launcher\n  search_dir: .\n  extensions: [.mttl, .exe]\n\ncolumns:\n  File:\n    name: File\n    width: 400\n    stretch: true\n    match: ".*"\n    transform: "{group:0}"\n    priority: 100\n\n  Device:\n    name: Device\n    width: 120\n    stretch: false\n    match: "Device_([A-Z0-9]+)"\n    transform: "{group:1}"\n    priority: 15\n    default: "N/A"\n\n  Version:\n    name: Version\n    width: 130\n    stretch: false\n    match: "_V([^-]+)"\n    transform: "{group:1}"\n    priority: 20\n    default: "Latest"\n\nconfigs:\n  configuration_1:\n    match:\n      hostname: ["*"]\n    scan: .\n    extensions: [.mttl]\n```\n\n---\n\n## Troubleshooting & Tips\n\n- **YAML Format Only**: Configuration is fully YAML-based (`.profiles`). Ensure proper indentation and syntax.\n- **Regex on Full Path**: Regular expressions are matched against the _full path_ of the file, allowing you to extract folder names or drive letters if needed.\n- **Refresh GUI**: After modifying `.profiles`, click the **🔄 Refresh** button in the app or press `Ctrl+R` to reload the configuration and apply new columns.\n- **Missing Column**: Ensure your capture group `()` correctly matches the expected pattern; otherwise, the `default` value will be shown.\n'},{path:"columns-guide.fr.md",group:"guides",pairId:"columns-guide",lang:"fr",title:"Guide des Colonnes Dynamiques",content:"# Guide des Colonnes Dynamiques\n\n> 🏠 **[Documentation Home](./README.md)** |\n> 📦 **[Installation](./installation-guide.fr.md)** |\n> ⚙️ **[Configuration](./configuration-profile.fr.md)** |\n> 🔧 **[Hooks](./hooks-guide.fr.md)** |\n> 📊 **Colonnes Dynamiques** |\n> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)**\n\n---\n\n## Vue d'ensemble\n\nProFiles prend en charge l'**extraction dynamique de colonnes** via la section `columns:` de votre fichier de configuration YAML (`.profiles`). Cela vous permet d'extraire automatiquement des métadonnées personnalisées à partir des noms de fichiers et de les afficher dans l'interface graphique.\n\n---\n\n## Référence de Configuration\n\nChaque colonne est définie sous la clé `columns:` avec les paramètres suivants :\n\n| Paramètre    | Type   | Défaut                     | Description                                                                       |\n| ------------ | ------ | -------------------------- | --------------------------------------------------------------------------------- |\n| `name`       | Chaîne | *(revient à la clé)*       | Libellé convivial affiché dans l'en-tête de la colonne de l'interface.            |\n| `width`      | Entier | `150` (ou `600` pour File) | Largeur de la colonne en pixels (utilisée quand `stretch` est `false`).           |\n| `stretch`    | Booléen| `false`                    | La colonne s'étire-t-elle pour remplir l'espace disponible dans le Treeview.      |\n| `match`      | Chaîne | **Obligatoire**            | Mot-clé intégré (`version`, `date`, `git_commit`, `type`, `filename`, `extension`, `path`, `size`, `size_bytes`, `modified`, `created`) ou expression regex brute. |\n| `transform`  | Chaîne | `None`                     | Modèle de remplacement avec références arrière. Supporte `{group:N}` (ex: `v{group:1}`) ou la syntaxe standard `\\g<N>` / `\\N`. Pour `modified`/`created`, `transform` est un motif strftime (défaut `%Y-%m-%d %H:%M:%S`, heure locale) ; il est ignoré pour `path`. |\n| `priority`   | Entier | `0`                        | Ordre d'évaluation (les valeurs les plus élevées sont traitées en premier).       |\n| `default`    | Chaîne | `\"\"`                       | Valeur de repli affichée si le motif ne correspond pas.                           |\n\n### Syntaxe des Références Arrière dans transform\n\nLe champ `transform` supporte deux syntaxes équivalentes :\n\n| Syntaxe      | Exemple              | Description                          |\n| ------------ | -------------------- | ------------------------------------ |\n| `{group:N}`  | `v{group:1}`         | Syntaxe conviviale (recommandée).    |\n| `\\g<N>`      | `v\\g<1>`             | Syntaxe regex Python standard.       |\n| `\\N`         | `v\\1`                | Forme abrégée de `\\g<N>`.            |\n\nLa syntaxe `{group:N}` est traduite en `\\g<N>` en interne avant l'appel à\n`re.Pattern.expand()`, donc les trois formes sont équivalentes.\n\n---\n\n## Macros de Motifs Intégrés\n\nAu lieu d'écrire une regex personnalisée, vous pouvez utiliser un **mot-clé\nintégré** comme valeur de `match`. Les mots-clés sont comparés sans tenir\ncompte de la casse. Si la valeur de `match` ne correspond à aucun mot-clé,\nelle est traitée comme une expression regex brute.\n\n| Mot-clé       | Expression Régulière                                   | Extrait                          |\n| ------------- | ------------------------------------------------------- | --------------------------------- |\n| `version`     | `[-_]V(\\d+(?:\\.\\d+)*)(?=[^\\\\/]*\\.[a-zA-Z0-9]+$)`       | Numéro de version après `_V` ou `-V` |\n| `date`        | `(\\d{4}[-_]\\d{2}[-_]\\d{2}\\|\\d{8})`                      | Date ISO ou YYYYMMDD              |\n| `git_commit`  | `_g([a-f0-9]{7})`                                       | Hash court de commit git        |\n| `type`        | `(PRO\\|ENG\\|DEV\\|TMP\\|DEBUG)(?!.*(?:PRO\\|ENG\\|DEV\\|TMP\\|DEBUG))` | Dernier tag de type d'environnement |\n| `filename`    | `([^/\\\\]+)$`                                            | Nom de fichier sans chemin      |\n| `extension`   | `\\.([^./\\\\]+)$`                                         | Extension (sans le point)       |\n\n### Mots-clés d'Attributs et de Chemin\n\nCinq mots-clés ne sont pas des regex : quatre se résolvent depuis un instantané\n`stat` par fichier et un depuis le chemin affiché lui-même. Comme les macros\nci-dessus, ils sont comparés sans tenir compte de la casse dans le champ `match`.\n\n| Mot-clé       | Extrait                                                                                             | Exemple               |\n| ------------- | ---------------------------------------------------------------------------------------------------- | --------------------- |\n| `size`        | Taille lisible, base binaire (1 KB = 1024 B) ; octets exacts sous 1 KB                              | `12.4 MB`, `512 B`    |\n| `size_bytes`  | Nombre d'octets brut (entier)                                                                       | `13002394`            |\n| `modified`    | Date de dernière modification ; `transform` est un motif strftime (défaut `%Y-%m-%d %H:%M:%S`, heure locale) | `2026-11-25 14:03:07` |\n| `created`     | Date de création (sur Linux : repli sur la date de changement d'inode)                              | `2026-11-25 09:41:22` |\n| `path`        | Répertoire contenant le fichier du chemin affiché (`transform` est ignoré)                          | `subdir` (`.` à la racine du scan) |\n\n> **Note de performance** — les quatre mots-clés d'attributs coûtent un `stat` par\n> fichier, exécuté dans le pool de workers parallèle, et uniquement quand une telle\n> colonne est configurée (ou que le filtre porte des opérateurs d'attributs).\n> `path` est dérivé par simple manipulation de chaîne et ne déclenche jamais de\n> stat. Une configuration sans colonne d'attribut ni opérateur d'attribut dans le\n> filtre n'effectue aucun stat.\n\n```yaml\ncolumns:\n  Size:\n    name: Size\n    width: 110\n    stretch: false\n    match: size              # mot-clé d'attribut — taille lisible\n    priority: 20\n\n  Modified:\n    name: Modified\n    width: 150\n    stretch: false\n    match: modified          # transform = motif strftime (heure locale)\n    transform: \"%Y-%m-%d %H:%M\"\n    priority: 10\n```\n\n### Utilisation des Macros Intégrées\n\n```yaml\ncolumns:\n  Version:\n    name: Version\n    width: 100\n    stretch: false\n    match: version           # mot-clé intégré\n    transform: \"{group:1}\"\n    priority: 10\n\n  Date:\n    name: Date\n    width: 120\n    stretch: false\n    match: date              # mot-clé intégré\n    transform: \"{group:1}\"\n    priority: 15\n\n  Commit:\n    name: Commit\n    width: 100\n    stretch: false\n    match: git_commit        # mot-clé intégré\n    transform: \"{group:1}\"\n    priority: 20\n```\n\n---\n\n## Filtrage avec les Opérateurs d'Attributs\n\nLe champ **Filter** (et la barre de filtre de l'interface web) accepte des\nopérateurs d'attributs construits sur les mêmes clés que le tableau de mots-clés\nci-dessus : `size`, `size_bytes` (alias — mêmes octets), `modified` et `created`.\nClés et unités sont **insensibles à la casse** (`SIZE:>10MB`). Un token de forme\n`key:valeur` avec une valeur analysable est évalué sur les attributs du fichier ;\ntout le reste — phrases quotées et opérateurs malformés compris — retombe sur la\ngrammaire de sous-chaîne documentée dans la\n[référence de configuration](./configuration-profile.fr.md#opérateurs-de-recherche).\nIl n'existe délibérément aucune clé `path` : un terme simple filtre déjà sur le\nchemin affiché.\n\n### Formes de comparaison\n\n| Expression               | Signification                                                                       |\n| ------------------------ | ------------------------------------------------------------------------------------ |\n| `size:>10mb`             | Taille strictement supérieure à 10 MB (unités binaires)                              |\n| `size:<500kb`            | Taille strictement inférieure à 500 KB                                               |\n| `size:1048576`           | Taille égale à l'opérande (valeur seule = égalité)                                   |\n| `size:1kb..1mb`          | Plage de tailles — inclusive aux deux bornes                                         |\n| `modified:>2026-11-01`   | Modifié à partir de minuit local ce jour-là (les fichiers du 1er novembre correspondent) |\n| `modified:<2026-11-01`   | Modifié strictement avant minuit local ce jour-là (toute la journée est exclue)      |\n| `modified:2026-11-01`    | Modifié durant cette journée locale (date seule)                                     |\n| `modified:today`         | Modifié durant la journée locale de l'évaluation                                     |\n| `modified:<7d`           | Modifié **dans les 7 derniers jours** (fichiers récents)                             |\n| `modified:>7d`           | Modifié **il y a plus de 7 jours** (fichiers anciens)                                |\n| `modified:1d..7d`        | Âge du fichier entre 1 et 7 jours — inclus                                           |\n| `created:…`              | Même grammaire que `modified`, appliquée à la date de création                       |\n| `-size:>10mb`            | Négation — inverse le résultat de l'opérateur                                        |\n| `\"size:>10mb\"`           | Quoté — sous-chaîne littérale, jamais un opérateur                                   |\n\n> **⚠️ Lecture des durées (à la GNU-find)** — une durée borne l'**âge** du fichier,\n> pas son horodatage. Le sens de la comparaison est inversé par rapport à une\n> lecture naïve de l'horodatage :\n>\n> - `modified:<7d` = âge **inférieur** à 7 jours = modifié **dans les 7 derniers jours** (fichiers récents)\n> - `modified:>7d` = âge **supérieur** à 7 jours = modifié **il y a plus de 7 jours** (fichiers anciens)\n\n### Opérandes\n\n| Genre   | Syntaxe               | Notes                                                                                                                                             |\n| ------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |\n| Taille  | `10`, `10mb`, `1.5kb` | Unités binaires `b` `kb` `mb` `gb` `tb` (1 KB = 1024 B) ; un nombre seul est en octets ; décimales acceptées, arrondies à l'octet inférieur        |\n| Durée   | `7d`, `12h`, `0.5w`   | Unités `s` `m` `h` `d` `w` (secondes, minutes, heures, jours, semaines) ; décimales tronquées (`<0.5d` = 12 heures)                                |\n| Date    | `2026-11-01`, `today` | `YYYY-MM-DD` en heure locale ; une date désigne son minuit local ; `today` s'ancre au minuit local du moment de l'évaluation                       |\n| Plage   | `a..b` (sans espaces) | Inclusive à la granularité nommée : octets pour les tailles, journées entières pour les dates, âges pour les durées ; chaque borne se résout indépendamment selon son genre (une date et une durée peuvent être mélangées), mais mélanger taille et date/durée est invalide |\n\n### Repli et composition\n\n- **Repli** : les opérateurs malformés ne sont pas des erreurs — `size:abc`, un\n  opérande de taille sur une clé temporelle (`modified:>10mb`), une durée seule\n  (`modified:7d`) ou une plage cassée (`1..2..3`) sont recherchés comme sous-chaînes\n  littérales, exactement comme un terme simple.\n- **Composition** : celle de la grammaire Google-style — l'espace est un AND\n  implicite, `OR` sépare les alternatives, `-terme` exclut et `+terme` force\n  l'inclusion.\n- **Horloge** : les comparaisons de dates et de durées lisent l'horloge **au moment\n  de l'évaluation**, donc `today` et `<7d` restent exacts dans une session longue.\n- **Coût** : un filtre portant au moins un opérateur d'attribut fait effectuer au\n  scan un `stat` par fichier candidat (dans le pool de workers parallèle) ; un\n  filtre sans opérateur d'attribut n'effectue aucun stat.\n- **Parité** : la barre de filtre de l'interface web implémente la même grammaire\n  (les deux analyseurs sont testés contre les mêmes fixtures partagées).\n\n---\n\n## Exemples Pratiques\n\n### 1. Extraction d'un Code Appareil\n\nPour des fichiers nommés ainsi :\n\n```text\nDevice_ABC123_V01.mttl\nDevice_XYZ789_V02.mttl\n```\n\nAjoutez ceci dans votre fichier `.profiles` au format YAML :\n\n```yaml\ncolumns:\n  Device:\n    name: Device\n    width: 120\n    stretch: false\n    match: \"Device_([A-Z0-9]+)\"\n    transform: \"{group:1}\"\n    priority: 10\n    default: \"Inconnu\"\n```\n\n### 2. Extraction des Versions\n\nPour extraire la version après `_V` :\n\n```yaml\ncolumns:\n  Version:\n    name: Version\n    width: 150\n    stretch: false\n    match: '_V([^\\\\/]+)'\n    transform: \"{group:1}\"\n    priority: 20\n```\n\n---\n\n## Exemple Complet de Configuration YAML\n\n```yaml\ndefaults:\n  title: ProFiles Launcher\n  search_dir: .\n  extensions: [.mttl, .exe]\n\ncolumns:\n  File:\n    name: File\n    width: 400\n    stretch: true\n    match: \".*\"\n    transform: \"{group:0}\"\n    priority: 100\n\n  Device:\n    name: Device\n    width: 120\n    stretch: false\n    match: \"Device_([A-Z0-9]+)\"\n    transform: \"{group:1}\"\n    priority: 15\n    default: \"N/A\"\n\n  Version:\n    name: Version\n    width: 130\n    stretch: false\n    match: \"_V([^-]+)\"\n    transform: \"{group:1}\"\n    priority: 20\n    default: \"Dernière\"\n\nconfigs:\n  configuration_1:\n    match:\n      hostname: [\"*\"]\n    scan: .\n    extensions: [.mttl]\n```\n\n---\n\n## Dépannage et Conseils\n\n- **Format YAML uniquement** : La configuration s'effectue exclusivement en YAML (`.profiles`). Veillez à respecter l'indentation.\n- **Regex sur le chemin complet** : Les expressions régulières s'appliquent au _chemin complet_ du fichier, ce qui permet d'extraire des informations sur les dossiers parents si nécessaire.\n- **Rafraîchissement** : Après avoir modifié `.profiles`, cliquez sur le bouton **🔄 Refresh** ou utilisez `Ctrl+R` pour recharger la configuration en direct.\n- **Colonne vide** : Vérifiez que vos parenthèses de capture `()` ciblent correctement le texte attendu, sinon la valeur `default` sera affichée.\n"},{path:"barcode-scanner.en.md",group:"guides",pairId:"barcode-scanner",lang:"en",title:"Barcode Scanner Mode",content:`# Barcode Scanner Mode

> 🏠 **[Documentation Home](./README.md)** |
> ⚙️ **[Configuration](./configuration-profile.en.md)** |
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)** |
> 🇫🇷 **[Version Française](./barcode-scanner.fr.md)**

---

## Overview

ProFiles supports **barcode scanner input** via USB HID (Human Interface Device) wedge scanners. When enabled, a connected barcode scanner acts as a keyboard, typing out the barcode content character-by-character and pressing \`Enter\` at the end. ProFiles intercepts this input and parses it into structured \`key=value\` pairs, auto-applying them to the scan controls and triggering an immediate scan.

This feature is ideal for kiosk deployments, inventory management, and rapid file launch workflows.

---

## Enabling Barcode Mode

### Via the UI

1. Click the **Barcode** button in the **SearchBar** (rightmost group, beside the Timer).
2. The button icon (\`QrCode\`) will begin **pulsing** to indicate that barcode mode is active.
3. The button's aria-label changes to "Disable barcode mode" while active.

### Via Keyboard Shortcut

- Press **\`Ctrl+B\`** to toggle barcode mode on or off.

### Global Key Listener

When barcode mode is active, ProFiles installs a **document-level \`keydown\` listener** that captures every keystroke. A debouncing mechanism (default: 50 ms) groups characters into a single scan payload. When the terminating \`Enter\` key is detected, the accumulated input is dispatched to the barcode parser.

---

## Barcode Payload Format

### Structured Format (\`key=value;key=value\`)

Barcode content is parsed as semicolon-delimited key=value pairs:

\`\`\`
filter=.py;ext=toml;depth=3;dir=/Users/me/docs;scan=1
\`\`\`

| Key | Alias(es) | Description |
|-----|-----------|-------------|
| \`filter\` | \`query\`, \`search\`, \`filter_text\` | Text filter applied to the file list |
| \`ext\` | \`extension\`, \`filetype\` | File extension filter (e.g., \`.py\`, \`.toml\`) |
| \`depth\` | — | Scan depth: integer \`N\` — 1 = selected directory only, N = N levels below it; absent = keep the current depth |
| \`dir\` | \`directory\`, \`path\`, \`folder\` | Directory path to scan. \`~\` expands to the OS home directory |
| \`scan\` | — | \`1\`/\`true\` → auto-trigger scan after applying values; \`0\`/\`false\` → apply only |

### Plain-Text Fallback

If the barcode content contains **no \`=\` delimiter**, the entire string is treated as a plain filter value:

\`\`\`
project-report-final
\`\`\`

This sets the filter field to \`project-report-final\` and (if \`scan\` is not specified) does **not** auto-scan.

---

## Auto-Apply & Auto-Scan

When a barcode is scanned:

1. **Parsed values are applied** to the controls (directory in the header bar; filter, extension, and the Depth dropdown in the search bar).
2. If the \`scan=1\` key is present (or if the payload is a structured \`key=value\` set), ProFiles **automatically triggers a scan** with the new criteria.
3. A **toast notification** confirms the scan was initiated.

---

## UI Indicators

### SearchBar Button

| State | Icon | Behavior |
|-------|------|----------|
| **Inactive** | \`QrCode\` (static) | Click to enable barcode mode |
| **Active** | \`QrCode\` + \`animate-pulse\` | Click to disable; keystrokes are captured |

The button uses consistent app styling:
- \`border border-line bg-elevated\`
- \`hover:border-indigo-500 hover:text-ink\`
- \`focus-visible:ring-2 focus-visible:ring-indigo-500\`
- \`transition-colors\`

### Toast Notifications

| Scenario | Toast Message |
|----------|---------------|
| Barcode parsed & scan triggered | \`Barcode scanned: applied N field(s) and triggered scan.\` |
| Barcode parsed (no scan flag) | \`Barcode scanned: applied N field(s).\` |
| Barcode mode disabled | \`Barcode mode disabled.\` |
| Barcode mode enabled | \`Barcode mode enabled. Scan a barcode to auto-fill controls and trigger a scan.\` |

---

## Technical Architecture

\`\`\`
┌─────────────────────────────────────────────────┐
│  Barcode Scanner (USB HID)                      │
│  — Acts as keyboard —                         │
│  Types: filter=pdf;ext=pdf;dir=~/docs;scan=1    │
│  Presses: Enter                                │
└──────────────────────┬────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  App.tsx — Global keydown listener              │
│  — Captures keystrokes                         │
│  — Debounces into raw string                    │
│  — Dispatches to parseBarcodeInput()            │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  barcodeScanner.ts — parseBarcodeInput(raw)     │
│  — Splits on ";" delimiter                      │
│  — Splits each segment on "="                   │
│  — Normalizes keys via normalizeKey()           │
│  — Returns { values, isPlainFilter }            │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  App.tsx — handleBarcodeSubmit()                 │
│  — Applies values to search/header controls     │
│  — Triggers scan if scan=1                      │
│  — Shows toast notification                     │
└──────────────────────────────────────────────────┘
\`\`\`

### Key Functions

| Function | File | Description |
|----------|------|-------------|
| \`parseBarcodeInput(raw)\` | \`utils/barcodeScanner.ts\` | Parses the raw barcode string into \`{ values, isPlainFilter }\` |
| \`normalizeKey(key)\` | \`utils/barcodeScanner.ts\` | Maps aliases (e.g., \`directory\` → \`dir\`, \`extension\` → \`ext\`) |
| \`handleBarcodeToggle()\` | \`App.tsx\` | Toggles barcode mode and manages the global keydown listener |
| \`handleBarcodeSubmit(raw)\` | \`App.tsx\` | Applies parsed values and optionally triggers a scan |

---

## Use Cases

### Kiosk / Inventory Station

1. Enable barcode mode (\`Ctrl+B\` or click the QrCode button).
2. Scan a barcode sticker on a file folder or product.
3. The barcode contains \`dir=/path/to/assets;ext=png;scan=1\`.
4. ProFiles immediately scans the directory and displays all PNG files.

### Rapid Filter Assignment

1. Scan a barcode containing \`filter=urgent;scan=1\`.
2. ProFiles sets the filter input to "urgent" and scans the current directory.

### Home Directory Navigation

1. Scan a barcode containing \`dir=~;scan=1\`.
2. ProFiles sets the directory to your OS home folder and scans.

---

## QR Code Generation

### Sharing File Locations

ProFiles can **generate QR codes** encoding a file's location as a barcode payload, so recipients can scan it directly into their own ProFiles instance:

1. Right-click any file in the results list.
2. Select **Generate QR Code** from the context menu.
3. A modal appears showing the QR code image and the encoded payload (e.g. \`dir=/path/to/dir;filter=filename.ext;ext=.ext;scan=1\`).
4. Print or share the QR code — the recipient enables barcode mode (\`Ctrl+B\`) and scans the QR. ProFiles auto-fills the directory, filter, and extension, then triggers a scan.

### How It Works

| Component | Description |
|-----------|-------------|
| \`POST /api/actions/barcode\` | Backend endpoint that builds the payload and generates a QR PNG |
| \`generateBarcode()\` | Frontend client function that fetches the QR image + payload |
| \`ContextMenu.tsx\` | Adds the "Generate QR Code" item (with \`QrCode\` icon) |
| \`App.tsx\` | Renders the QR modal and manages open/close state |

The payload format is identical to what the barcode scanner consumes, ensuring full round-trip compatibility.

---

## Camera-Based Scanning (Web UI)

Besides USB HID scanners, ProFiles can **decode barcodes with the device camera** directly in the browser:

1. Press **\`Ctrl+Shift+B\`** (or use the camera entry next to the barcode toggle in the SearchBar).
2. Grant camera access when the browser asks for it.
3. Present the barcode to the camera — frames are decoded locally via the backend \`POST /api/actions/barcode/decode\` endpoint (zxing-cpp), and the result is applied like a scanned payload.

> ⚠️ **Secure context required** — browsers only expose the camera API (\`getUserMedia\`) on \`https://…\` URLs (or \`http://localhost\`). If ProFiles is served over plain HTTP on a LAN address, the camera scanner cannot start; see [Network Server Guide → Camera Barcode Scanning from LAN Clients](./network-server-guide.en.md#-camera-barcode-scanning-from-lan-clients-secure-context) for the two workarounds (Chromium flag or HTTPS).

---

## Accessibility

- The barcode button has an \`aria-label\` that updates with the toggle state.
- The barcode button includes a \`title\` tooltip: "Toggle barcode scanner mode (USB HID)."
- When active, the pulsing animation respects \`motion-reduce: animate-none\`.
- Toast notifications are announced by screen readers.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Barcode input not detected | Ensure barcode mode is active (button is pulsing). Check that no other input field is focused. |
| Keys appearing in filter field | Barcode mode may have been disabled mid-scan. Re-enable and retry. |
| \`~\` not expanding to home | Verify the backend's \`Path.expanduser()\` is available (POSIX systems). |
| Too few characters captured | Increase the debounce interval in \`App.tsx\` if scanning very slowly. |
| Barcode scanned but no scan triggered | Ensure the payload includes \`scan=1\`. |
| Camera scanner error on a LAN address | \`getUserMedia\` requires a secure context (\`https://…\` or \`localhost\`). See [Camera-Based Scanning](#camera-based-scanning-web-ui). |
`},{path:"barcode-scanner.fr.md",group:"guides",pairId:"barcode-scanner",lang:"fr",title:"Mode Lecteur de Codes-barres",content:`# Mode Lecteur de Codes-barres

> 🏠 **[Documentation principale](./README.md)** |
> ⚙️ **[Configuration](./configuration-profile.fr.md)** |
> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)** |
> 🇬🇧 **[English Version](./barcode-scanner.en.md)**

---

## Aperçu

ProFiles prend en charge la **saisie par code-barres** via des lecteurs USB HID (Human Interface Device) de type *wedge*. Lorsqu'il est activé, un lecteur de code-barres connecté agit comme un clavier : il tape le contenu du code-barres caractère par caractère, puis appuie sur \`Entrée\` à la fin. ProFiles intercepte cette saisie et l'analyse en paires \`key=value\`, en appliquant automatiquement les valeurs aux contrôles de scan et en déclenchant un scan immédiat.

Cette fonctionnalité est idéale pour les déploiements en kiosque, la gestion d'inventaire et les flux de travail de lancement de fichiers rapide.

---

## Activation du Mode Lecteur de Codes-barres

### Via l'interface

1. Cliquez sur le bouton **Code-barres** dans la **Barre de Recherche** (groupe de droite, à côté du chronomètre).
2. L'icône (\`QrCode\`) commence à **pulser** pour indiquer que le mode code-barres est actif.
3. L'étiquette \`aria-label\` du bouton change en "Désactiver le mode code-barres" lorsqu'il est actif.

### Via le raccourci clavier

- Appuyez sur **\`Ctrl+B\`** pour activer ou désactiver le mode code-barres.

### Écouteur d'événements clavier global

Lorsque le mode code-barres est actif, ProFiles installe un **écouteur \`keydown\` au niveau du document** qui capture chaque frappe. Un mécanisme de débogage (délai par défaut : 50 ms) regroupe les caractères en une seule chaîne. Lorsque la touche \`Entrée\` terminale est détectée, la saisie accumulée est envoyée à l'analyseur de code-barres.

---

## Format de la Donnée du Code-barres

### Format Structuré (\`key=value;key=value\`)

Le contenu du code-barres est analysé en paires \`key=value\` séparées par des points-virgules :

\`\`\`
filter=.py;ext=toml;depth=3;dir=/Users/me/docs;scan=1
\`\`\`

| Clé | Alias(es) | Description |
|-----|-----------|-------------|
| \`filter\` | \`query\`, \`search\`, \`filter_text\` | Texte de filtre appliqué à la liste des fichiers |
| \`ext\` | \`extension\`, \`filetype\` | Filtre d'extension de fichier (ex. : \`.py\`, \`.toml\`) |
| \`depth\` | — | Profondeur de scan : entier \`N\` — 1 = répertoire sélectionné uniquement, N = N niveaux sous la racine ; absent = conserve la profondeur actuelle |
| \`dir\` | \`directory\`, \`path\`, \`folder\` | Chemin du répertoire à scanner. \`~\` se développe en le répertoire personnel du système d'exploitation |
| \`scan\` | — | \`1\`/\`true\` → déclencher automatiquement un scan après application des valeurs ; \`0\`/\`false\` → appliquer uniquement |

### Retour à l'usage simple

Si le contenu du code-barres ne contient **aucun délimiteur \`=\`**, la chaîne complète est traitée comme une valeur de filtre simple :

\`\`\`
rapport-urgent-final
\`\`\`

Cela définit le champ de filtre sur \`rapport-urgent-final\` et ne déclenche **pas** automatiquement un scan (sauf si \`scan=1\` est spécifié séparément).

---

## Application et Scan Automatique

Lorsqu'un code-barres est scanné :

1. **Les valeurs analysées sont appliquées** aux contrôles (répertoire dans la barre d'en-tête ; filtre, extension et menu déroulant Depth dans la barre de recherche).
2. Si la clé \`scan=1\` est présente (ou si le payload est un jeu structuré \`key=value\`), ProFiles **déclenche automatiquement un scan** avec les nouveaux critères.
3. Une **notification toast** confirme le lancement du scan.

---

## Indicateurs d'interface

### Bouton de la Barre de Recherche

| État | Icône | Comportement |
|------|------|----------|
| **Inactif** | \`QrCode\` (statique) | Cliquez pour activer le mode code-barres |
| **Actif** | \`QrCode\` + \`animate-pulse\` | Cliquez pour désactiver ; les frappes sont capturées |

Le bouton utilise le style cohérent de l'application :
- \`border border-line bg-elevated\`
- \`hover:border-indigo-500 hover:text-ink\`
- \`focus-visible:ring-2 focus-visible:ring-indigo-500\`
- \`transition-colors\`

### Notifications toast

| Scénario | Message toast |
|----------|---------------|
| Code-barres analysé et scan déclenché | \`Code-barres scanné : N champ(s) appliqué(s) et scan déclenché.\` |
| Code-barres analysé (sans drapeau scan) | \`Code-barres scanné : N champ(s) appliqué(s).\` |
| Mode code-barres désactivé | \`Mode code-barres désactivé.\` |
| Mode code-barres activé | \`Mode code-barres activé. Scannez un code-barres pour remplir automatiquement les contrôles et déclencher un scan.\` |

---

## Architecture Technique

\`\`\`
┌─────────────────────────────────────────────────┐
│  Lecteur de Code-barres (USB HID)               │
│  — Agit comme un clavier —                     │
│  Tapez : filter=pdf;ext=pdf;dir=~/docs;scan=1  │
│  Appuie sur : Entrée                           │
└──────────────────────┬────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  App.tsx — Écouteur keydown global              │
│  — Capture les frappes                         │
│  — Débogage en chaîne brute                    │
│  — Envoi à parseBarcodeInput()                 │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  barcodeScanner.ts — parseBarcodeInput(raw)     │
│  — Division sur le délimiteur ";"              │
│  — Division de chaque segment sur "="          │
│  — Normalisation des clés via normalizeKey()  │
│  — Retourne { values, isPlainFilter }          │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  App.tsx — handleBarcodeSubmit()                 │
│  — Applique les valeurs aux contrôles         │
│  — Déclenche le scan si scan=1               │
│  — Affiche une notification toast              │
└──────────────────────────────────────────────────┘
\`\`\`

### Fonctions Clés

| Fonction | Fichier | Description |
|----------|------|-------------|
| \`parseBarcodeInput(raw)\` | \`utils/barcodeScanner.ts\` | Analyse la chaîne brute en \`{ values, isPlainFilter }\` |
| \`normalizeKey(key)\` | \`utils/barcodeScanner.ts\` | Mappe les alias (ex. : \`directory\` → \`dir\`, \`extension\` → \`ext\`) |
| \`handleBarcodeToggle()\` | \`App.tsx\` | Active/désactive le mode code-barres et gère l'écouteur keydown global |
| \`handleBarcodeSubmit(raw)\` | \`App.tsx\` | Applique les valeurs analysées et déclenche éventuellement un scan |

---

## Cas d'usage

### Poste de travail en kiosque / Gestion d'inventaire

1. Activez le mode code-barres (\`Ctrl+B\` ou cliquez sur le bouton \`QrCode\`).
2. Scannez un code-barres collé sur un dossier ou un produit.
3. Le code-barres contient \`dir=/path/to/assets;ext=png;scan=1\`.
4. ProFiles scanne immédiatement le répertoire et affiche tous les fichiers PNG.

### Attribution de filtre rapide

1. Scannez un code-barres contenant \`filter=urgent;scan=1\`.
2. ProFiles définit le filtre sur "urgent" et scanne le répertoire courant.

### Navigation vers le répertoire personnel

1. Scannez un code-barres contenant \`dir=~;scan=1\`.
2. ProFiles définit le répertoire sur le dossier personnel de votre système d'exploitation et lance un scan.

---

## Génération de Code QR

### Partage de l'emplacement de fichiers

ProFiles peut **générer des codes QR** encodant l'emplacement d'un fichier sous forme de payload de code-barres, afin que les destinataires puissent le scanner directement dans leur propre instance ProFiles :

1. Cliquez avec le bouton droit sur n'importe quel fichier dans la liste des résultats.
2. Sélectionnez **Générer un code QR** dans le menu contextuel.
3. Une fenêtre modale s'affiche montrant le code QR et le payload encodé (par ex. \`dir=/chemin/vers/le/dossier;filter=nom_fichier.ext;ext=.ext;scan=1\`).
4. Imprimez ou partagez le code QR — le destinataire active le mode code-barres (\`Ctrl+B\`) et scanne le QR. ProFiles remplit automatiquement le répertoire, le filtre et l'extension, puis déclenche un scan.

### Fonctionnement technique

| Composant | Description |
|-----------|-------------|
| \`POST /api/actions/barcode\` | Point de terminaison backend qui construit le payload et génère un QR en PNG |
| \`generateBarcode()\` | Fonction client frontend qui récupère l'image QR + le payload |
| \`ContextMenu.tsx\` | Ajoute l'élément de menu "Générer un code QR" (icône \`QrCode\`) |
| \`App.tsx\` | Affiche la modale QR et gère l'ouverture/fermeture |

Le format du payload est identique à celui consommé par le lecteur de codes-barres, garantissant une compatibilité aller-retour complète.

---

## Lecture par caméra (interface web)

En complément des scanners USB HID, ProFiles peut **décoder les codes-barres avec la caméra de l'appareil**, directement dans le navigateur :

1. Appuyez sur **\`Ctrl+Shift+B\`** (ou utilisez l'entrée caméra à côté du bouton code-barres dans la barre de recherche).
2. Autorisez l'accès à la caméra lorsque le navigateur le demande.
3. Présentez le code-barres à la caméra — les images sont décodées localement via le point de terminaison backend \`POST /api/actions/barcode/decode\` (zxing-cpp), et le résultat est appliqué comme un payload scanné.

> ⚠️ **Contexte sécurisé requis** — les navigateurs n'exposent l'API caméra (\`getUserMedia\`) que sur les URL \`https://…\` (ou \`http://localhost\`). Si ProFiles est servi en HTTP simple sur une adresse LAN, le lecteur par caméra ne peut pas démarrer ; voir [Guide Serveur Réseau → Lecture des codes-barres par caméra depuis les clients LAN](./network-server-guide.fr.md#-lecture-des-codes-barres-par-caméra-depuis-les-clients-lan-contexte-sécurisé) pour les deux solutions de contournement (flag Chromium ou HTTPS).

---

## Accessibilité

- Le bouton code-barres possède une \`aria-label\` qui se met à jour selon l'état du bouton.
- Le bouton inclut un inférieur \`title\` : "Activer le mode lecteur de codes-barres (HID USB)."
- Lorsqu'il est actif, l'animation de pulsation respecte \`motion-reduce: animate-none\`.
- Les notifications toast sont annoncées par les lecteurs d'écran.

---

## Dépannage

| Problème | Solution |
|---------|----------|
| L'entrée code-barres n'est pas détectée | Vérifiez que le mode code-barres est actif (le bouton pulse). Vérifiez qu'aucun autre champ n'est sélectionné. |
| Les touches apparaissent dans le champ de filtre | Le mode code-barres peut avoir été désactivé pendant le scan. Réactivez et réessayez. |
| \`~\` ne se développe pas en répertoire personnel | Vérifiez que \`Path.expanduser()\` du backend est disponible (systèmes POSIX). |
| Trop peu de caractères capturés | Augmentez l'intervalle de débogage dans \`App.tsx\` si vous scannez très lentement. |
| Code-barres scanné mais aucun scan déclenché | Vérifiez que le payload inclut \`scan=1\`. |
| Erreur du lecteur caméra sur une adresse LAN | \`getUserMedia\` exige un contexte sécurisé (\`https://…\` ou \`localhost\`). Voir [Lecture par caméra](#lecture-par-caméra-interface-web). |
`},{path:"network-server-guide.en.md",group:"guides",pairId:"network-server-guide",lang:"en",title:"Guide: ProFiles Network Server",content:`# Guide: ProFiles Network Server

**Version**: 1.1  
**Date**: 2026-10-15  
**Feature**: Local network sharing — access from other PCs

---

## 📖 Introduction

This guide explains how to make ProFiles accessible from other PCs on your local network, so that colleagues or other machines can access the files hosted on your PC.

---

## 🎯 Prerequisites

### System Requirements

- **Host PC**: Windows with ProFiles installed
- **Client PCs**: Any PC with a modern web browser
- **Network**: All PCs must be on the same local network (same subnet)

### Checks

1. **Same network**: Make sure all PCs are on the same network (e.g. 192.168.1.x)
2. **Firewall**: Windows Firewall must be configured to allow port 8088
3. **ProFiles installed**: The host PC must have a working ProFiles installation

---

## 🚀 Configuring the Host PC

### Step 1: Allow the port in the firewall

Open PowerShell **as administrator** and run:

\`\`\`powershell
New-NetFirewallRule -DisplayName "ProFiles Server" -Direction Inbound -Protocol TCP -LocalPort 8088 -Action Allow
\`\`\`

**Alternative through the graphical interface**:

1. Open "Windows Defender Firewall with Advanced Security"
2. Click "Inbound Rules"
3. "New Rule..." → "Port" → "TCP" → "8088"
4. "Allow the connection"
5. Name it "ProFiles Server"

### Step 2: Start the server

By default ProFiles is reachable **only on the machine it runs on**
(\`127.0.0.1\`). To serve the local network, pass \`--host 0.0.0.0\` (or use the
**LAN** toggle in the status bar of the desktop app):

\`\`\`powershell
ProFiles --server-only --host 0.0.0.0
\`\`\`

**Expected output**:

\`\`\`
ProFiles server running at:
  Local:  http://127.0.0.1:8088
  Network: http://192.168.1.100:8088
  Access from other PCs on your network (press Ctrl+C to stop)
\`\`\`

**Important note**: Note the **Network** address (e.g. \`192.168.1.100:8088\`) — this is the URL the other PCs will use.

### Step 3: Verify the server is running

Open your browser on the host PC and go to:

\`\`\`
http://127.0.0.1:8088
\`\`\`

You should see the ProFiles interface.

---

## 💻 Accessing from Client PCs

### Step 1: Open the browser

On a client PC (on the same network), open any modern browser:

- Chrome, Edge, Firefox, Safari

### Step 2: Go to the server URL

In the address bar, enter the URL displayed on the host PC:

\`\`\`
http://192.168.1.100:8088
\`\`\`

**Replace** \`192.168.1.100\` with the actual IP shown on the host PC.

### Step 3: Use the interface

The ProFiles interface appears exactly as it does on the host PC:

- ✅ **File scanning**: Click "Scan" to list the files
- ✅ **Filtering**: Filter by extension (.txt, .py, etc.)
- ✅ **Launching**: Click a file to launch it **on the host PC**
- ✅ **Configuration**: Load custom configurations

**Important**: Files are launched on the **host PC**, not on the client PC.

---

## 👁️ Watch Mode (Auto-Rescan)

The **eye toggle** beside the auto-rescan timer enables watch mode: the
server polls the watched directory and rescans the file list when the
directory changes — no fixed timer needed. The timer (\`Ctrl+T\`) and the
watch are two modes of the same control: enabling one disables the other.

### One watcher per server, shared by all LAN clients

The watcher is **global to the server**: a single poller serves every
connected client. Any client (or the host) toggling watch mode decides
the watched directory, and each change reaches all browsers through the
existing SSE status stream — no per-client polling.

### Cadence adapts to the share speed

The probe starts at roughly **1–2 s** locally and adapts its polling
cadence to how fast the watched share answers: on a busy network share,
expect a few seconds between the change and the rescan.

### What is (and is not) detected

The probe watches **directory mtimes** — create, delete and rename all
touch the parent directory's timestamp:

- ✅ Files created, deleted or renamed in the watched tree — including
  stations that write via **temp-then-rename**.
- ❌ **In-place edits** are **not** detected: a file whose content changes
  without moving does not modify the directory. Rescan manually (\`F5\`)
  if you rely on in-place edits.

### If the watched share disappears

A vanished share (unplugged drive, dropped mount, renamed folder) **stops
the watch** and shows an error toast in the UI — the toggle un-checks
itself instead of looping on errors. Re-enable watch mode once the path
is back.

---

## 📷 Camera Barcode Scanning from LAN Clients (Secure Context)

The **camera barcode scanner** (\`Ctrl+Shift+B\` in the web UI) uses the
browser's \`getUserMedia\` API, which only works in a **secure context**:

- ✅ \`http://localhost:8088\` on the **host PC** — works out of the box.
- ❌ \`http://192.168.x.x:8088\` from a **LAN client** — plain HTTP is not a
  secure context, so the browser blocks camera access (the modal shows a
  camera/permission error even though the camera itself is fine).

### Option A — Allow the insecure origin (Chromium browsers, desktop only)

If you cannot install a certificate on every client, whitelist the ProFiles
origin as "secure" in Chromium-based browsers:

1. Open \`chrome://flags/#unsafely-treat-insecure-origin-as-secure\`
   (\`edge://flags/…\` on Edge).
2. Enter the ProFiles URL, e.g. \`http://192.168.1.100:8088\`
   (comma-separated for several origins).
3. Set the dropdown to **Enabled** and click **Relaunch**.

The camera scanner now works from that browser over plain HTTP.

**Notes**:

- This is per-browser and per-machine — each client must opt in.
- Firefox and mobile browsers have **no equivalent** flag: camera scanning
  from a phone requires Option B.
- Keep the server LAN-only when using this flag (see [Security](#️-security)).

### Option B — Serve HTTPS with a locally-trusted certificate

The other path is TLS with a certificate clients actually trust, e.g. with
[mkcert](https://github.com/FiloSottile/mkcert) on the host:

\`\`\`bash
mkcert -install                                 # trust the local CA on the host
mkcert localhost 192.168.1.100 myhost.local     # SANs for every client URL
\`\`\`

Then start the server with \`--ssl-certfile\`/\`--ssl-keyfile\` (uvicorn accepts
both), or put ProFiles behind a reverse proxy that terminates TLS. Each LAN
client must still import mkcert's \`rootCA.pem\` **once** — skip this option
when you cannot touch the clients.

### Verifying camera availability

In the client browser's console, check that \`window.isSecureContext\` is
\`true\`; if it is \`false\`, the camera will never be available regardless of
site permissions.

---

## 🔧 Advanced Configuration

### Changing the default port

If port 8088 is already taken, you can use a different one. The default port is not defined in a single place: it appears as the default value of several constants in the source code.

Edit the following defaults:

\`\`\`python
# src/profiles/app.py — module-level constant used by --server-only mode
_DEFAULT_PORT = 9090

# src/profiles/desktop/lifecycle.py — fallback probe and background server
def find_available_port(start_port: int = 9090, max_attempts: int = 50) -> int:  # line 35
    ...

class BackgroundServer:
    def __init__(self, config: AppConfig, host: str = "0.0.0.0", port: int = 9090) -> None:  # line 63
        # line 66 also calls find_available_port(9090) when port == 0
        ...

# src/profiles/desktop/launcher.py — desktop entry point
def launch_desktop_window(
    config: AppConfig,
    port: int = 9090,  # line 65
    ...
\`\`\`

Locations of the default values (as of the current source tree):

| File | Line | Constant / default |
|---|---|---|
| \`src/profiles/app.py\` | 36 | \`_DEFAULT_PORT = 8088\` |
| \`src/profiles/desktop/lifecycle.py\` | 35 | \`find_available_port(start_port=8088)\` |
| \`src/profiles/desktop/lifecycle.py\` | 63 | \`BackgroundServer.__init__(..., port=8088)\` |
| \`src/profiles/desktop/launcher.py\` | 65 | \`launch_desktop_window(..., port=8088)\` |

Note that a busy port is never fatal: the server probes the next free port automatically (up to 50 attempts from the starting port, then falls back to an OS-assigned ephemeral port).

The CLI currently does **not** expose a \`--port\` option; changing the port requires editing the constants above.

### Static IP for the host PC

To prevent the IP address from changing on every reboot:

1. **Via the router**: Configure a DHCP reservation for the host PC
2. **Via Windows**: Configure a manual static IP

**Example static configuration**:

\`\`\`
IP Address: 192.168.1.100
Subnet Mask: 255.255.255.0
Gateway: 192.168.1.1
DNS: 8.8.8.8
\`\`\`

### Stopping the server

Press **Ctrl+C** in the terminal where the server is running.

---

## 🛡️ Security

### Best Practices

✅ **Do**:
- Use it on a trusted network (office, home)
- Configure Windows Firewall
- Limit access to authorized users
- Monitor the server logs

❌ **Avoid**:
- Do **NOT** set up port forwarding on the router
- Do **NOT** expose it to the Internet (public Wi-Fi, guest network)
- Do **NOT** share the URL outside the local network
- Do **NOT** use it for sensitive files without authentication

### Current Security Level

⚠️ **Warning**: This setup has **no authentication**. It is designed for trusted local networks.

**For stronger security**:
- Use a VPN to access the network
- Set up a reverse proxy with authentication (Nginx, Apache)
- Consider Option B (authentication) as a future evolution

---

## 🐛 Troubleshooting

### Problem: "Unable to connect" on the client PC

**Cause**: Firewall blocking port 8088

**Solution**:
\`\`\`powershell
# Check the firewall rule on the host PC
Get-NetFirewallRule -DisplayName "ProFiles Server"

# If it is missing, recreate it
New-NetFirewallRule -DisplayName "ProFiles Server" -Direction Inbound -Protocol TCP -LocalPort 8088 -Action Allow
\`\`\`

### Problem: "Connection refused"

**Cause**: Server not started or port already in use

**Solution**:
\`\`\`powershell
# Check whether the server is running
netstat -ano | findstr :8088

# If the port is taken, switch ports or stop the other process
taskkill /PID <PID> /F
\`\`\`

### Problem: The IP address changes on every reboot

**Cause**: DHCP assigns a different IP address

**Solution**:
- Configure a DHCP reservation on the router
- Or configure a static IP on the host PC

### Problem: "Network unreachable"

**Cause**: Client PCs on a different subnet

**Solution**:
- Make sure all PCs are on the same subnet (e.g. 192.168.1.x)
- Check the subnet mask (usually 255.255.255.0)

### Problem: Files do not launch

**Cause**: Incorrect file path or missing file

**Solution**:
- Make sure the files exist on the host PC
- Check the file access permissions
- Check the server logs for errors

---

## 📊 Performance

### Known Limitations

| Metric | Recommended Value |
|----------|-------------------|
| Number of files | < 10,000 |
| Directory depth | < 10 levels |
| Network latency | < 50 ms |
| Bandwidth | > 100 Mbps |

### Optimizations

- **Initial scan**: May take a few seconds for large directories
- **Filters**: Use the extension filters to shorten the list
- **Active directory**: Select a specific directory rather than the root

---

## 📝 Usage Example

### Scenario: Shared office

**Context**: 3 PCs in an office, files centralized on the main PC

**Setup**:
- **Host PC**: 192.168.1.100 (shared files)
- **Client PC 1**: 192.168.1.101
- **Client PC 2**: 192.168.1.102

**Workflow**:
1. Host PC: \`ProFiles --server-only\`
2. Client PC 1: Browser → \`http://192.168.1.100:8088\`
3. Client PC 2: Browser → \`http://192.168.1.100:8088\`
4. Everyone can scan and launch the files on the host PC

---

## 🔮 Future Evolutions

### Authentication (Option B)

Add an access token or basic authentication to secure access.

### Auto-discovery (Option C)

Use mDNS/Bonjour so that client PCs can discover the server automatically.

### HTTPS (Option D)

Encrypt communications with an SSL certificate. This is also the only way to
use the camera barcode scanner from mobile clients — see
[Camera Barcode Scanning from LAN Clients](#-camera-barcode-scanning-from-lan-clients-secure-context).

---

## 📚 Resources

- [Spec technique](../specs/2026-10-15-network-server-design.md)
- [README principal](../../README.md)
- [Guide d'installation](../installation-guide.en.md)

---

**Last updated**: 2026-11-06  
**Author**: ProFiles Team  
**Version**: 1.1
`},{path:"network-server-guide.fr.md",group:"guides",pairId:"network-server-guide",lang:"fr",title:"Guide: Serveur Réseau ProFiles",content:`# Guide: Serveur Réseau ProFiles

**Version** : 1.1  
**Date** : 2026-10-15  
**Fonctionnalité** : Partage réseau local - Accès depuis d'autres PC

---

## 📖 Introduction

Ce guide explique comment rendre ProFiles accessible depuis d'autres PC de votre réseau local, permettant à vos collègues ou autres machines d'accéder aux fichiers hébergés sur votre PC.

---

## 🎯 Prérequis

### Configuration Système

- **PC Hôte** : Windows avec ProFiles installé
- **PC Clients** : N'importe quel PC avec un navigateur web moderne
- **Réseau** : Tous les PC doivent être sur le même réseau local (même sous-réseau)

### Vérifications

1. **Même réseau** : Vérifiez que tous les PC sont sur le même réseau (ex: 192.168.1.x)
2. **Firewall** : Le pare-feu Windows doit être configuré pour autoriser le port 8088
3. **ProFiles installé** : Le PC hôte doit avoir ProFiles installé et fonctionnel

---

## 🚀 Configuration du PC Hôte

### Étape 1: Autoriser le port dans le Firewall

Ouvrez PowerShell en **administrateur** et exécutez :

\`\`\`powershell
New-NetFirewallRule -DisplayName "ProFiles Server" -Direction Inbound -Protocol TCP -LocalPort 8088 -Action Allow
\`\`\`

**Alternative via l'interface graphique** :

1. Ouvrez "Pare-feu Windows Defender avec sécurité avancée"
2. Cliquez sur "Règles de trafic entrant"
3. "Nouvelle règle..." → "Port" → "TCP" → "8088"
4. "Autoriser la connexion"
5. Nommez-la "ProFiles Server"

### Étape 2: Démarrer le serveur

Par défaut, ProFiles n'est accessible que **depuis la machine qui l'exécute**
(\`127.0.0.1\`). Pour servir le réseau local, ajoutez \`--host 0.0.0.0\` (ou
utilisez l'interrupteur **LAN** de la barre d'état de l'application) :

\`\`\`powershell
ProFiles --server-only --host 0.0.0.0
\`\`\`

**Sortie attendue** :

\`\`\`
ProFiles server running at:
  Local:  http://127.0.0.1:8088
  Network: http://192.168.1.100:8088
  Access from other PCs on your network (press Ctrl+C to stop)
\`\`\`

**Note importante** : Notez l'adresse **Network** (ex: \`192.168.1.100:8088\`) - c'est l'URL que les autres PC utiliseront.

### Étape 3: Vérifier que le serveur fonctionne

Ouvrez votre navigateur sur le PC hôte et accédez à :

\`\`\`
http://127.0.0.1:8088
\`\`\`

Vous devriez voir l'interface ProFiles.

---

## 💻 Accès depuis les PC Clients

### Étape 1: Ouvrir le navigateur

Sur un PC client (dans le même réseau), ouvrez n'importe quel navigateur moderne :

- Chrome, Edge, Firefox, Safari

### Étape 2: Accéder à l'URL du serveur

Dans la barre d'adresse, tapez l'URL affichée sur le PC hôte :

\`\`\`
http://192.168.1.100:8088
\`\`\`

**Remplacez** \`192.168.1.100\` par l'IP réelle affichée sur le PC hôte.

### Étape 3: Utiliser l'interface

L'interface ProFiles s'affiche exactement comme sur le PC hôte :

- ✅ **Scan des fichiers** : Cliquez sur "Scan" pour lister les fichiers
- ✅ **Filtrage** : Filtrez par extension (.txt, .py, etc.)
- ✅ **Lancement** : Cliquez sur un fichier pour le lancer **sur le PC hôte**
- ✅ **Configuration** : Chargez des configurations personnalisées

**Important** : Les fichiers sont lancés sur le **PC hôte**, pas sur le PC client.

---

## 👁️ Mode Watch (re-scan automatique)

L'**icône œil** à côté du timer de re-scan auto active le mode Watch : le
serveur surveille le répertoire actif et relance le scan de la liste dès
que le répertoire change — plus besoin de timer fixe. Le timer (\`Ctrl+T\`)
et le watch sont deux modes d'un même contrôle : activer l'un désactive
l'autre.

### Un watcher par serveur, partagé par tous les clients LAN

Le watcher est **global au serveur** : un seul polleur sert tous les
clients connectés. N'importe quel client (ou l'hôte) qui active le mode
Watch décide du répertoire surveillé, et chaque changement parvient à
tous les navigateurs via le flux SSE existant — aucun polling par client.

### La cadence s'adapte à la vitesse du partage

La sonde démarre à environ **1–2 s** en local et adapte sa cadence de
polling à la vitesse de réponse du partage surveillé : sur un partage
réseau chargé, comptez quelques secondes entre le changement et le
re-scan.

### Ce qui est détecté (et ce qui ne l'est pas)

La sonde surveille les **mtimes des répertoires** — création, suppression
et renommage modifient tous l'horodatage du répertoire parent :

- ✅ Fichiers créés, supprimés ou renommés dans l'arborescence surveillée —
  y compris les postes qui écrivent via un **fichier temporaire suivi
  d'un renommage**.
- ❌ Les **modifications sur place** ne sont **pas** détectées : un fichier
  dont seul le contenu change ne modifie pas le répertoire. Lancez un
  re-scan manuel (\`F5\`) si vous travaillez par modifications sur place.

### Si le partage surveillé disparaît

Un partage qui disparaît (disque débranché, montage perdu, dossier
renommé) **arrête le watch** et affiche un toast d'erreur dans
l'interface — le bouton se désactive tout seul au lieu de boucler sur
des erreurs. Réactivez le mode Watch une fois le chemin rétabli.

---

## 📷 Lecture des codes-barres par caméra depuis les clients LAN (contexte sécurisé)

Le **lecteur de codes-barres par caméra** (\`Ctrl+Shift+B\` dans l'interface web)
utilise l'API \`getUserMedia\` du navigateur, qui ne fonctionne que dans un
**contexte sécurisé** :

- ✅ \`http://localhost:8088\` sur le **PC hôte** — fonctionne directement.
- ❌ \`http://192.168.x.x:8088\` depuis un **client LAN** — le HTTP simple n'est
  pas un contexte sécurisé, le navigateur bloque donc l'accès à la caméra
  (la modale affiche une erreur caméra/permission alors que la caméra
  fonctionne parfaitement).

### Option A — Autoriser l'origine non sécurisée (navigateurs Chromium, desktop uniquement)

Si vous ne pouvez pas installer de certificat sur chaque client, ajoutez
l'origine ProFiles à la liste des origines « sécurisées » des navigateurs
Chromium :

1. Ouvrez \`chrome://flags/#unsafely-treat-insecure-origin-as-secure\`
   (\`edge://flags/…\` sur Edge).
2. Saisissez l'URL de ProFiles, par ex. \`http://192.168.1.100:8088\`
   (séparez par des virgules pour plusieurs origines).
3. Passez le sélecteur sur **Enabled** puis cliquez sur **Relaunch**.

Le lecteur par caméra fonctionne désormais dans ce navigateur, en HTTP simple.

**Remarques** :

- Le réglage est propre à chaque navigateur et à chaque machine — chaque
  client doit l'activer lui-même.
- Firefox et les navigateurs mobiles n'ont **aucun équivalent** : la lecture
  par caméra depuis un téléphone nécessite l'option B.
- Conservez le serveur limité au LAN lorsque ce flag est actif (voir
  [Sécurité](#️-sécurité)).

### Option B — Servir en HTTPS avec un certificat de confiance locale

L'autre voie est TLS avec un certificat réellement approuvé par les clients,
par ex. avec [mkcert](https://github.com/FiloSottile/mkcert) sur l'hôte :

\`\`\`bash
mkcert -install                                 # approuve l'autorité locale sur l'hôte
mkcert localhost 192.168.1.100 monhote.local    # SANs pour chaque URL client
\`\`\`

Démarrez ensuite le serveur avec \`--ssl-certfile\`/\`--ssl-keyfile\` (uvicorn
accepte les deux), ou placez ProFiles derrière un reverse proxy qui termine
le TLS. Chaque client LAN doit malgré tout importer le \`rootCA.pem\` de
mkcert **une fois** — ignorez cette option si vous ne pouvez pas toucher aux
clients.

### Vérifier la disponibilité de la caméra

Dans la console du navigateur client, vérifiez que \`window.isSecureContext\`
vaut \`true\` ; s'il vaut \`false\`, la caméra ne sera jamais disponible,
indépendamment des permissions du site.

---

## 🔧 Configuration Avancée

### Changer le port par défaut

Si le port 8088 est occupé, vous pouvez en utiliser un autre :

\`\`\`powershell
# Dans app.py, modifiez la constante _DEFAULT_PORT
_DEFAULT_PORT = 9090
\`\`\`

Ou lancez avec un port spécifique (si supporté par la CLI) :

\`\`\`powershell
# À vérifier selon l'implémentation
ProFiles --server-only --port 9090
\`\`\`

### IP statique pour le PC Hôte

Pour éviter que l'IP change à chaque redémarrage :

1. **Via le routeur** : Configurez une réservation DHCP pour le PC hôte
2. **Via Windows** : Configurez une IP statique manuelle

**Exemple de configuration statique** :

\`\`\`
IP Address: 192.168.1.100
Subnet Mask: 255.255.255.0
Gateway: 192.168.1.1
DNS: 8.8.8.8
\`\`\`

### Arrêter le serveur

Appuyez sur **Ctrl+C** dans le terminal où le serveur tourne.

---

## 🛡️ Sécurité

### Bonnes Pratiques

✅ **Faire** :
- Utiliser sur un réseau de confiance (bureau, domicile)
- Configurer le firewall Windows
- Limiter l'accès aux utilisateurs autorisés
- Surveiller les logs du serveur

❌ **Éviter** :
- **NE PAS** configurer de port forwarding sur le routeur
- **NE PAS** exposer sur Internet (WiFi public, réseau invité)
- **NE PAS** partager l'URL en dehors du réseau local
- **NE PAS** utiliser pour des fichiers sensibles sans authentification

### Niveau de Sécurité Actuel

⚠️ **Attention** : Cette configuration n'a **pas d'authentification**. Elle est conçue pour des réseaux locaux de confiance.

**Pour une sécurité renforcée** :
- Utilisez un VPN pour accéder au réseau
- Configurez un proxy inverse avec authentification (Nginx, Apache)
- Envisagez l'option B (authentification) pour une future évolution

---

## 🐛 Dépannage

### Problème: "Unable to connect" sur le PC client

**Cause** : Firewall bloquant le port 8088

**Solution** :
\`\`\`powershell
# Vérifier la règle firewall sur le PC hôte
Get-NetFirewallRule -DisplayName "ProFiles Server"

# Si absente, recréer la règle
New-NetFirewallRule -DisplayName "ProFiles Server" -Direction Inbound -Protocol TCP -LocalPort 8088 -Action Allow
\`\`\`

### Problème: "Connection refused"

**Cause** : Serveur non démarré ou port occupé

**Solution** :
\`\`\`powershell
# Vérifier si le serveur tourne
netstat -ano | findstr :8088

# Si le port est occupé, changez de port ou arrêtez l'autre processus
taskkill /PID <PID> /F
\`\`\`

### Problème: L'IP change à chaque redémarrage

**Cause** : DHCP attribue une IP différente

**Solution** :
- Configurez une réservation DHCP sur le routeur
- Ou configurez une IP statique sur le PC hôte

### Problème: "Network unreachable"

**Cause** : PC clients sur un sous-réseau différent

**Solution** :
- Vérifiez que tous les PC sont sur le même sous-réseau (ex: 192.168.1.x)
- Vérifiez le masque de sous-réseau (généralement 255.255.255.0)

### Problème: Les fichiers ne se lancent pas

**Cause** : Chemin de fichier incorrect ou fichier inexistant

**Solution** :
- Vérifiez que les fichiers existent sur le PC hôte
- Vérifiez les permissions d'accès aux fichiers
- Consultez les logs du serveur pour les erreurs

---

## 📊 Performance

### Limitations Connues

| Métrique | Valeur Recommandée |
|----------|-------------------|
| Nombre de fichiers | < 10 000 |
| Profondeur de répertoire | < 10 niveaux |
| Latence réseau | < 50 ms |
| Bande passante | > 100 Mbps |

### Optimisations

- **Scan initial** : Peut prendre quelques secondes pour de grands répertoires
- **Filtres** : Utilisez les filtres d'extension pour réduire la liste
- **Répertoire actif** : Sélectionnez un répertoire spécifique plutôt que le root

---

## 📝 Exemple d'Utilisation

### Scénario: Bureau partagé

**Contexte** : 3 PC dans un bureau, fichiers centralisés sur le PC principal

**Configuration** :
- **PC Hôte** : 192.168.1.100 (fichiers partagés)
- **PC Client 1** : 192.168.1.101
- **PC Client 2** : 192.168.1.102

**Workflow** :
1. PC Hôte : \`ProFiles --server-only\`
2. PC Client 1 : Navigateur → \`http://192.168.1.100:8088\`
3. PC Client 2 : Navigateur → \`http://192.168.1.100:8088\`
4. Tous peuvent scanner et lancer les fichiers du PC Hôte

---

## 🔮 Évolutions Futures

### Authentification (Option B)

Ajouter un token d'accès ou authentification basique pour sécuriser l'accès.

### Découverte Auto (Option C)

Utiliser mDNS/Bonjour pour que les PC clients trouvent automatiquement le serveur.

### HTTPS (Option D)

Chiffrer les communications avec un certificat SSL. C'est aussi le seul moyen
d'utiliser le lecteur de codes-barres par caméra depuis un client mobile —
voir [Lecture des codes-barres par caméra depuis les clients LAN](#-lecture-des-codes-barres-par-caméra-depuis-les-clients-lan-contexte-sécurisé).

---

## 📚 Ressources

- [Spec technique](../specs/2026-10-15-network-server-design.md)
- [README principal](../../README.md)
- [Guide d'installation](../installation-guide.fr.md)

---

**Dernière mise à jour** : 2026-11-06  
**Auteur** : Équipe ProFiles  
**Version** : 1.1
`},{path:"advanced/advanced-guide.en.md",group:"advanced",pairId:"advanced-guide",lang:"en",title:"ProFiles Advanced Guide",content:`# ProFiles Advanced Guide

> 🏠 **[Documentation Home](../README.md)** |
> 📦 **[Installation](../installation-guide.en.md)** |
> ⚙️ **[Configuration](../configuration-profile.en.md)** |
> 🔧 **[Hooks](../hooks-guide.en.md)** |
> 📊 **[Dynamic Columns](../columns-guide.en.md)** |
> � **[Barcode Scanner](../barcode-scanner.en.md)** |
> 🚀 **Advanced Guide** |
> 🇫🇷 **[Version Française](./guide-avance.fr.md)**

---

This guide covers advanced usage patterns, automation, and custom front-end development for ProFiles.

## Table of Contents

- [Headless Mode for Automation](#headless-mode-for-automation)
- [Barcode Scanner Mode](#barcode-scanner-mode)
- [Custom Front-Ends](#custom-front-ends)
- [Programmatic API Usage](#programmatic-api-usage)
- [Performance Tuning](#performance-tuning)
- [Integration Patterns](#integration-patterns)

---

## Headless Mode for Automation

ProFiles can run without a GUI for automated workflows and scripting.

### Basic Usage

\`\`\`bash
# Run in headless mode
python -m profiles --headless

# With specific configuration file
python -m profiles --headless --config /path/to/.profiles
\`\`\`

### Use Cases

- **CI/CD pipelines**: Automate file launching in build processes
- **Scheduled tasks**: Run periodic scans or launches
- **Batch processing**: Process multiple files programmatically
- **Remote execution**: Run on servers without display capabilities

---

## Barcode Scanner Mode

> 📖 **Full documentation**: [Barcode Scanner Mode](../barcode-scanner.en.md)

ProFiles supports USB HID barcode scanner input as a keyboard wedge device. When enabled (via the \`QrCode\` button in the SearchBar or \`Ctrl+B\`), barcode scans are parsed into \`key=value\` pairs and auto-applied to the scan controls, optionally triggering an immediate scan.

**Quick reference — payload format:**

\`\`\`
filter=.py;ext=toml;depth=3;dir=/path/to/scannedir;scan=1
\`\`\`

| Key | Aliases | Description |
|-----|---------|-------------|
| \`filter\` | \`query\`, \`search\` | Text filter for the file list |
| \`ext\` | \`extension\`, \`filetype\` | File extension filter |
| \`depth\` | — | Scan depth: 1 = selected directory only, N = N levels below it; absent = keep the current depth |
| \`dir\` | \`directory\`, \`path\` | Directory path (\`~\` expands to home) |
| \`scan\` | — | \`1\` to auto-trigger scan, \`0\` to apply only |

---

## Custom Front-Ends

ProFiles ships a web front-end by default: a **React + TypeScript PWA** under \`src/profiles/web/\`, served by the built-in **FastAPI** backend (\`src/profiles/server/\`) and shown in a PyWebView desktop shell — or in any browser with \`ProFiles --server-only\`. The architecture still separates core logic from the presentation layer, so you can build alternative front-ends (CLI, TUI, kiosk dashboards) on top of the same core.

### Architecture Overview

\`\`\`
┌─────────────────────────────────────────┐
│         Front-End Layer                 │
│  (GUI / CLI / TUI / Web / Custom)       │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│         Core Layer                      │
│  (profiles.core.*)                      │
│  ├── config/       # models, service,   │
│  │                 # loader, reader, io  │
│  ├── environment/  # system, execution  │
│  │                 # (launch hooks)     │
│  ├── processing/   # scanner,           │
│  │                 # column_extractor   │
│  ├── telemetry/    # diagnostics        │
│  └── actions.py                         │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│         Utils Layer                      │
│  (profiles.utils.*)                     │
│  - file_utils.py                        │
│  - network.py                           │
│  - search_parser.py                     │
│  - shortcut.py                          │
└─────────────────────────────────────────┘
\`\`\`

### Creating a CLI Front-End

\`\`\`python
#!/usr/bin/env python3
"""Simple CLI front-end for ProFiles."""

import argparse
import sys
from profiles.core import load_config, scan_and_process, launch_selected_file, ActionStatus
from profiles.core.config import auto_select_directory


def main():
    parser = argparse.ArgumentParser(description="ProFiles CLI")
    parser.add_argument("--directory", type=str, help="Directory to scan")
    parser.add_argument("--extension", type=str, default=".lnk", help="File extension")
    parser.add_argument("--filter", type=str, default="", help="Filter text")
    parser.add_argument("--recursive", action="store_true", help="Recursive scan")
    parser.add_argument("--launch", type=str, help="Launch specific file by name")
    parser.add_argument("--config", type=str, help="Configuration file path")

    args = parser.parse_args()

    # Load configuration (auto-searches folder tree if path is None)
    config = load_config(args.config)

    # Determine directory
    directory = args.directory or auto_select_directory(config, None)

    if args.launch:
        # Launch a specific file
        result = launch_selected_file(
            directory=directory,
            filename=args.launch,
            release=config.release,
            username="cli",
        )
        print(f"Launch result: {result.status}")
        return 0 if result.status == ActionStatus.SUCCESS else 1
    else:
        # Scan and display results
        results = scan_and_process(
            directory=directory,
            extension=args.extension,
            recursive=args.recursive,
            filter_text=args.filter,
        )

        print(f"Found {len(results)} files:")
        for file in results:
            print(f"  {file.filename} - {file.version}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
\`\`\`

> **Note**: \`profiles.core\` re-exports the public API. You can also import from the sub-packages directly: \`profiles.core.processing.scanner\`, \`profiles.core.config.service\`, \`profiles.core.actions\`, etc.

### Creating a Web Front-End (pedagogical example)

> **Note**: ProFiles already ships a complete web front-end (React PWA + integrated FastAPI server — see \`src/profiles/web/\` and \`src/profiles/server/\`). The example below simply shows how to build a minimal alternative front-end on top of the core Python API.

\`\`\`python
from flask import Flask, jsonify, request
from profiles.core import scan_and_process, launch_selected_file, ActionStatus

app = Flask(__name__)


@app.route("/scan", methods=["GET"])
def scan():
    """Scan directory and return results."""
    directory = request.args.get("directory", "/path/to/dir")
    extension = request.args.get("extension", ".lnk")
    recursive = request.args.get("recursive", "false").lower() == "true"

    results = scan_and_process(
        directory=directory,
        extension=extension,
        recursive=recursive,
        filter_text="",
    )

    return jsonify(
        [{"filename": f.filename, "version": f.version, "path": f.path} for f in results]
    )


@app.route("/launch", methods=["POST"])
def launch():
    """Launch a file."""
    data = request.json
    result = launch_selected_file(
        directory=data["directory"],
        filename=data["filename"],
        release=data.get("release", "v1.0"),
        username=data.get("username", "web"),
    )

    return jsonify(
        {
            "status": result.status.value,
            "message": result.message,
            "path": result.path,
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
\`\`\`

### Configuration Editor Endpoints

Alternative front-ends can reuse the \`/api/config\` endpoints that power the built-in YAML editor (one line each; see \`src/profiles/server/routes/config.py\` for the full contracts):

- \`GET /api/config/content\` — the active file's text as \`{filename, content, config_path, session_trial, content_hash}\`; \`content_hash\` is the SHA-256 of the served text, the staleness baseline to echo back on save (issue #116). A session trial answers an empty body with \`session_trial=True\`, a missing file answers 404.
- \`POST /api/config/validate\` — validate content in memory, never applied to the session; always answers 200 with \`{valid, issues[]}\` (invalid drafts come back as data, not as an HTTP error).
- \`POST /api/config/template\` — render the starter template in memory (nothing written, no state change); the same content \`--init\` puts on disk.
- \`POST /api/config/save\` — write the content to the active config file (atomically, via temp file + replace) and re-apply it; refuses a session trial (400) since there is no file to overwrite. With an optional \`baseline_hash\`, answers **409** when the on-disk file no longer matches the hash the client loaded — an external edit is refused instead of silently clobbered; \`overwrite_changes=true\` lifts the guard. The response carries \`content_hash\`, the next save's baseline.
- \`POST /api/config/save-as\` — write to a new file (extension whitelist \`.profiles\` / \`.profiles.yaml\`, overwrite guard answering 409 without \`overwrite=true\`) and anchor the session onto it; no baseline check (the editor's baseline describes the file it loaded, not the save-as target).

Note the error duality on \`save\`/\`save-as\`: validation failures answer **400 with a JSON issues list** (\`[{severity, message}, ...]\`), while every other refusal (session-trial save, bad filename, missing directory, 409 existing target, 409 stale baseline) answers with a **plain string** \`detail\` — clients must handle both shapes. The save endpoints also apply the freshly written file to the session, so a response's \`config\` object is the new live configuration.

---

## Programmatic API Usage

### Core Module Imports

The \`profiles.core\` package re-exports the full public API. You can import from it directly, or from the sub-packages for finer control:

\`\`\`python
# Top-level convenience (recommended for most use cases)
from profiles.core import (
    # Scanner
    scan_and_process,
    ScannedFile,
    ScannedFileDynamic,
    is_simple_extension,
    # Config
    AppConfig,
    MachineConfiguration,
    ColumnConfiguration,
    load_config,
    auto_select_directory,
    find_active_config,
    merge_config_overrides,
    get_unique_directories,
    # Actions
    launch_selected_file,
    open_config_file,
    open_log_file,
    ActionResult,
    ActionStatus,
    # System info
    SystemInfo,
    collect_system_info,
    # Launch hooks
    HookOutcome,
    parse_hook_entries,
    run_hooks_for_file,
)

# Direct sub-package imports (for fine-grained control)
from profiles.core.processing.scanner import scan_and_process, ScannedFile
from profiles.core.processing.column_extractor import ColumnExtractor, ColumnRule
from profiles.core.config.service import auto_select_directory, find_active_config
from profiles.core.config.models import AppConfig, MachineConfiguration
from profiles.core.config.loader import load_config
from profiles.core.actions import launch_selected_file, ActionStatus, ActionResult
from profiles.core.environment.system import collect_system_info, SystemInfo
from profiles.core.telemetry.diagnostics import get_logger, configure_logger
\`\`\`

### Example: Batch File Processing

\`\`\`python
from profiles.core import scan_and_process, launch_selected_file, ActionStatus


def process_all_files(directory, extension=".lnk"):
    """Scan and launch all matching files."""
    results = scan_and_process(
        directory=directory,
        extension=extension,
        recursive=True,
        filter_text="",
    )

    success_count = 0
    for file in results:
        result = launch_selected_file(
            directory=directory,
            filename=file.filename,
            release="v1.0",
            username="batch",
        )

        if result.status == ActionStatus.SUCCESS:
            success_count += 1
            print(f"✓ Launched: {file.filename}")
        else:
            print(f"✗ Failed: {file.filename} - {result.message}")

    print(f"\\nCompleted: {success_count}/{len(results)} successful")
    return success_count == len(results)
\`\`\`

### Example: Custom Filter Pipeline

\`\`\`python
from profiles.core import scan_and_process


def advanced_scan(directory, extension, min_version=None, exclude_patterns=None):
    """Scan with additional filtering logic."""
    results = scan_and_process(
        directory=directory,
        extension=extension,
        recursive=True,
        filter_text="",
    )

    filtered = []
    for file in results:
        # Filter by version
        if min_version and file.version < min_version:
            continue

        # Filter by exclusion patterns
        if exclude_patterns:
            if any(pattern in file.filename for pattern in exclude_patterns):
                continue

        filtered.append(file)

    return filtered


# Usage
files = advanced_scan(
    directory="/path/to/dir",
    extension=".lnk",
    min_version="v2.0",
    exclude_patterns=["backup", "temp", "old"],
)
\`\`\`

---

## Performance Tuning

### Optimizing Large Scans

For directories with >10,000 files:

1. **Use selective extensions**:
   \`\`\`python
   results = scan_and_process(
       directory="/large/directory",
       extension=".lnk",  # Specific extension
       recursive=True,
       filter_text="",
   )
   \`\`\`

2. **Exclude common large directories**:
   \`\`\`yaml
   defaults:
     search_exclude_dirs: [.git, node_modules, __pycache__, build, dist]
   \`\`\`

3. **Use non-recursive mode initially**:
   \`\`\`python
   # First pass: non-recursive
   results = scan_and_process(
       directory="/path",
       extension=".lnk",
       recursive=False,
       filter_text="",
   )

   # Second pass: recursive only if needed
   if len(results) < expected_min:
       results = scan_and_process(
           directory="/path",
           extension=".lnk",
           recursive=True,
           filter_text="",
       )
   \`\`\`

### Memory Management

ProFiles uses chunked insertion for large file lists. For custom front-ends:

\`\`\`python
from profiles.core import scan_and_process


def scan_with_pagination(directory, extension, page_size=100):
    """Scan with pagination support."""
    all_results = scan_and_process(
        directory=directory,
        extension=extension,
        recursive=True,
        filter_text="",
    )

    # Return paginated results
    total_pages = (len(all_results) + page_size - 1) // page_size

    def get_page(page_num):
        start = page_num * page_size
        end = start + page_size
        return all_results[start:end], total_pages

    return get_page
\`\`\`

---

## Integration Patterns

### CI/CD Integration

\`\`\`python
#!/usr/bin/env python3
"""CI/CD integration script."""

import sys
from profiles.core import scan_and_process


def ci_cd_validate(directory, extension, required_files):
    """Validate that required files exist in directory."""
    results = scan_and_process(
        directory=directory,
        extension=extension,
        recursive=False,
        filter_text="",
    )

    filenames = {f.filename for f in results}
    missing = set(required_files) - filenames

    if missing:
        print(f"ERROR: Missing required files: {missing}")
        return False

    print(f"✓ All {len(required_files)} required files present")
    return True


if __name__ == "__main__":
    # Example: Validate build artifacts
    required = ["build.exe", "config.json", "README.md"]
    success = ci_cd_validate("/build/output", ".exe", required)
    sys.exit(0 if success else 1)
\`\`\`

### Logging Integration

\`\`\`python
from profiles.core import collect_system_info
from profiles.core.telemetry.diagnostics import get_logger, configure_logger


def setup_audit_logging():
    """Setup audit logging for compliance."""
    info = collect_system_info()
    logger = configure_logger(
        log_path="audit.log",
        source=f"automation-{info.hostname}",
        level="INFO",
    )

    return logger


def log_launch_event(filename, username, success):
    """Log file launch event."""
    logger = setup_audit_logging()

    if success:
        logger.info(f"File launched: {filename} by {username}")
    else:
        logger.warning(f"Launch failed: {filename} by {username}")
\`\`\`

### Monitoring Integration

\`\`\`python
from profiles.core import scan_and_process
import time


def monitor_directory(directory, extension, interval=60):
    """Monitor directory for changes."""
    previous_files = set()

    while True:
        results = scan_and_process(
            directory=directory,
            extension=extension,
            recursive=False,
            filter_text="",
        )
        
        current_files = {f.filename for f in results}
        
        # Detect new files
        new_files = current_files - previous_files
        if new_files:
            print(f"New files detected: {new_files}")
        
        # Detect removed files
        removed_files = previous_files - current_files
        if removed_files:
            print(f"Files removed: {removed_files}")
        
        previous_files = current_files
        time.sleep(interval)
\`\`\`

---

## Best Practices

### Error Handling

\`\`\`python
from profiles.core import launch_selected_file, ActionStatus


def safe_launch(directory, filename):
    """Launch with comprehensive error handling."""
    try:
        result = launch_selected_file(
            directory=directory, filename=filename, release="v1.0", username="system"
        )

        if result.status == ActionStatus.SUCCESS:
            return True, "Success"
        elif result.status == ActionStatus.NOT_FOUND:
            return False, f"File not found: {filename}"
        elif result.status == ActionStatus.FAILED:
            return False, f"Launch failed: {result.message}"
        else:
            return False, f"Unknown status: {result.status}"

    except Exception as e:
        return False, f"Exception: {str(e)}"
\`\`\`

### Configuration Validation

\`\`\`python
from profiles.core import auto_select_directory


def validate_configuration(hostname, expected_directory):
    """Validate configuration before use."""
    selected = auto_select_directory(None, hostname)
    
    if not selected:
        return False, "No configuration found for hostname"
    
    if selected != expected_directory:
        return False, f"Directory mismatch: {selected} != {expected_directory}"
    
    return True, "Configuration valid"
\`\`\`

---

## Troubleshooting

### Issue: Headless mode not finding configuration

**Solution**: Explicitly specify configuration path:

\`\`\`bash
python -m profiles --headless --config /absolute/path/.profiles
\`\`\`

### Issue: Custom front-end import errors

**Solution**: Ensure \`src/\` is in Python path:

\`\`\`python
import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from profiles.core.scanner import scan_and_process
\`\`\`

### Issue: Performance degradation with large directories

**Solution**: Implement pagination or filtering:

\`\`\`python
# Use filter to reduce result set
results = scan_and_process(
    directory="/large/dir",
    extension=".lnk",
    recursive=True,
    filter_text="production",  # Narrow down results
)
\`\`\`

---

## Resources

- **Core API**: See \`src/profiles/core/\` for module documentation
- **Architecture**: See \`AGENTS.md\` for layered architecture details
- **Tests**: See \`tests/test_core_*\` for usage examples
- **Configuration**: See [configuration-profile.en.md](../configuration-profile.en.md)

---

*Last updated: 2026-07-13*
`},{path:"advanced/guide-avance.fr.md",group:"advanced",pairId:"advanced-guide",lang:"fr",title:"Guide Avancé ProFiles",content:`# Guide Avancé ProFiles

> 🏠 **[Documentation Home](../README.md)** |
> 📦 **[Installation](../installation-guide.fr.md)** |
> ⚙️ **[Configuration](../configuration-profile.fr.md)** |
> 🔧 **[Hooks](../hooks-guide.en.md)** |
> 📊 **[Colonnes Dynamiques](../columns-guide.fr.md)** |
> � **[Lecteur de Codes-barres](../barcode-scanner.fr.md)** |
> 🚀 **Guide Avancé** |
> 🇬🇧 **[English Version](./advanced-guide.en.md)**

---

Ce guide couvre les modèles d'utilisation avancés, l'automatisation et le développement d'interfaces personnalisées pour ProFiles.

## Table des Matières

- [Mode Headless pour l'Automatisation](#mode-headless-pour-lautomatisation)
- [Mode Lecteur de Codes-barres](#mode-lecteur-de-codes-barres)
- [Interfaces Personnalisées](#interfaces-personnalisées)
- [Utilisation de l'API Programmatique](#utilisation-de-lapi-programmatique)
- [Optimisation des Performances](#optimisation-des-performances)
- [Modèles d'Intégration](#modèles-dintégration)

---

## Mode Headless pour l'Automatisation

ProFiles peut s'exécuter sans interface graphique pour les flux de travail automatisés et le scripting.

### Utilisation de Base

\`\`\`bash
# Exécuter en mode headless
python -m profiles --headless

# Avec fichier de configuration spécifique
python -m profiles --headless --config /chemin/vers/.profiles
\`\`\`

### Cas d'Usage

- **Pipelines CI/CD** : Automatiser le lancement de fichiers dans les processus de construction
- **Tâches planifiées** : Exécuter des scans ou lancements périodiques
- **Traitement par lots** : Traiter plusieurs fichiers programmatiquement
- **Exécution distante** : Exécuter sur des serveurs sans capacités d'affichage

---

## Mode Lecteur de Codes-barres

> 📖 **Documentation complète** : [Mode Lecteur de Codes-barres](../barcode-scanner.fr.md)

ProFiles prend en charge la saisie par code-barres USB HID en tant que périphérique clavier *wedge*. Lorsqu'il est activé (via le bouton \`QrCode\` dans la Barre de Contrôle ou \`Ctrl+B\`), les codes-barres sont analysés en paires \`key=value\` et appliqués automatiquement aux contrôles de scan, déclenchant éventuellement un scan immédiat.

**Référence rapide — format de la donnée :**

\`\`\`
filter=.py;ext=toml;depth=3;dir=/path/to/scannedir;scan=1
\`\`\`

| Clé | Alias(es) | Description |
|-----|-----------|-------------|
| \`filter\` | \`query\`, \`search\` | Filtre texte pour la liste des fichiers |
| \`ext\` | \`extension\`, \`filetype\` | Filtre d'extension de fichier |
| \`depth\` | — | Profondeur de scan : 1 = répertoire sélectionné uniquement, N = N niveaux sous la racine ; absent = conserve la profondeur actuelle |
| \`dir\` | \`directory\`, \`path\` | Chemin du répertoire (\`~\` se développe en répertoire personnel) |
| \`scan\` | — | \`1\` pour déclencher automatiquement le scan, \`0\` pour appliquer uniquement |

---

## Interfaces Personnalisées

## Interfaces Personnalisées

ProFiles embarque par défaut une interface web : une **PWA React + TypeScript** sous \`src/profiles/web/\`, servie par le backend **FastAPI** intégré (\`src/profiles/server/\`) et affichée dans une fenêtre de bureau PyWebView — ou dans n'importe quel navigateur avec \`ProFiles --server-only\`. L'architecture sépare toujours la logique principale de la couche de présentation, ce qui permet de créer des interfaces alternatives (CLI, TUI, tableaux de bord) sur le même cœur.

### Aperçu de l'Architecture

\`\`\`
┌─────────────────────────────────────────┐
│         Couche Interface                │
│  (GUI / CLI / TUI / Web / Personnalisé) │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│         Couche Principale               │
│  (profiles.core.*)                      │
│  ├── config/       # models, service,   │
│  │                 # loader, reader, io  │
│  ├── environment/  # system, execution  │
│  │                 # (launch hooks)     │
│  ├── processing/   # scanner,           │
│  │                 # column_extractor   │
│  ├── telemetry/    # diagnostics        │
│  └── actions.py                         │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│         Couche Utilitaires              │
│  (profiles.utils.*)                   │
│  - file_utils.py                        │
│  - network.py                           │
│  - search_parser.py                     │
│  - shortcut.py                          │
└─────────────────────────────────────────┘
\`\`\`

### Créer une Interface CLI

\`\`\`python
#!/usr/bin/env python3
"""Interface CLI simple pour ProFiles."""

import argparse
import sys
from profiles.core import load_config, scan_and_process, launch_selected_file, ActionStatus
from profiles.core.config import auto_select_directory


def main():
    parser = argparse.ArgumentParser(description="ProFiles CLI")
    parser.add_argument("--directory", type=str, help="Répertoire à scanner")
    parser.add_argument("--extension", type=str, default=".lnk", help="Extension de fichier")
    parser.add_argument("--filter", type=str, default="", help="Texte de filtre")
    parser.add_argument("--recursive", action="store_true", help="Scan récursif")
    parser.add_argument("--launch", type=str, help="Lancer un fichier spécifique par nom")
    parser.add_argument("--config", type=str, help="Chemin du fichier de configuration")

    args = parser.parse_args()

    # Charger la configuration (recherche automatiquement dans l'arborescence si le chemin est None)
    config = load_config(args.config)

    # Déterminer le répertoire
    directory = args.directory or auto_select_directory(config, None)

    if args.launch:
        # Lancer un fichier spécifique
        result = launch_selected_file(
            directory=directory, filename=args.launch, release=config.release, username="cli"
        )
        print(f"Résultat du lancement : {result.status}")
        return 0 if result.status == ActionStatus.SUCCESS else 1
    else:
        # Scanner et afficher les résultats
        results = scan_and_process(
            directory=directory,
            extension=args.extension,
            recursive=args.recursive,
            filter_text=args.filter,
        )

        print(f"Trouvé {len(results)} fichiers :")
        for file in results:
            print(f"  {file.filename} - {file.version}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
\`\`\`

### Créer une Interface Web (exemple pédagogique)

> **Remarque** : ProFiles embarque déjà une interface web complète (React PWA + serveur FastAPI intégré, voir \`src/profiles/web/\` et \`src/profiles/server/\`). L'exemple ci-dessous montre simplement comment s'appuyer sur l'API Python du cœur pour créer une interface alternative minimaliste.

\`\`\`python
from flask import Flask, jsonify, request
from profiles.core import scan_and_process, launch_selected_file, ActionStatus

app = Flask(__name__)


@app.route("/scan", methods=["GET"])
def scan():
    """Scanner un répertoire et retourner les résultats."""
    directory = request.args.get("directory", "/chemin/vers/rep")
    extension = request.args.get("extension", ".lnk")
    recursive = request.args.get("recursive", "false").lower() == "true"

    results = scan_and_process(
        directory=directory, extension=extension, recursive=recursive, filter_text=""
    )

    return jsonify(
        [{"filename": f.filename, "version": f.version, "path": f.path} for f in results]
    )


@app.route("/launch", methods=["POST"])
def launch():
    """Lancer un fichier."""
    data = request.json
    result = launch_selected_file(
        directory=data["directory"],
        filename=data["filename"],
        release=data.get("release", "v1.0"),
        username=data.get("username", "web"),
    )

    return jsonify({"status": result.status.value, "message": result.message, "path": result.path})


if __name__ == "__main__":
    app.run(debug=True)
\`\`\`

### Endpoints de l'Éditeur de Configuration

Les interfaces alternatives peuvent réutiliser les endpoints \`/api/config\` qui alimentent l'éditeur YAML intégré (une ligne chacun ; voir \`src/profiles/server/routes/config.py\` pour les contrats complets) :

- \`GET /api/config/content\` — le texte du fichier actif sous \`{filename, content, config_path, session_trial, content_hash}\` ; \`content_hash\` est le SHA-256 du texte servi, la baseline d'obsolescence à renvoyer à la sauvegarde (issue #116). Une config d'essai répond un corps vide avec \`session_trial=True\`, un fichier manquant répond 404.
- \`POST /api/config/validate\` — valide le contenu en mémoire, jamais appliqué à la session ; répond toujours 200 avec \`{valid, issues[]}\` (les brouillons invalides reviennent sous forme de données, pas d'erreur HTTP).
- \`POST /api/config/template\` — rend le modèle starter en mémoire (rien n'est écrit, aucun changement d'état) ; le même contenu que \`--init\` pose sur disque.
- \`POST /api/config/save\` — écrit le contenu dans le fichier de config actif (de manière atomique, via fichier temporaire + replace) puis le ré-applique ; refuse une config d'essai (400) puisqu'il n'y a aucun fichier à écraser. Avec un \`baseline_hash\` optionnel, répond **409** quand le fichier sur disque ne correspond plus au hash chargé par le client — une édition externe est refusée au lieu d'être écrasée silencieusement ; \`overwrite_changes=true\` lève la garde. La réponse porte \`content_hash\`, la baseline de la prochaine sauvegarde.
- \`POST /api/config/save-as\` — écrit dans un nouveau fichier (liste blanche d'extensions \`.profiles\` / \`.profiles.yaml\`, garde d'existence répondant 409 sans \`overwrite=true\`) et ancre la session dessus ; pas de vérification de baseline (la baseline de l'éditeur décrit le fichier chargé, pas la cible du save-as).

Notez la dualité des erreurs sur \`save\`/\`save-as\` : un échec de validation répond **400 avec une liste JSON de problèmes** (\`[{severity, message}, ...]\`), tandis que tout autre refus (save d'une config d'essai, nom de fichier invalide, répertoire inexistant, cible existante en 409, baseline obsolète en 409) répond avec un \`detail\` **chaîne simple** — les clients doivent gérer les deux formes. Les endpoints de sauvegarde appliquent aussi le fichier fraîchement écrit à la session : le \`config\` de la réponse est donc la nouvelle configuration active.

---

## Utilisation de l'API Programmatique

### Imports des Modules Principaux

\`\`\`python
# Import de haut niveau (recommandé pour la plupart des cas d'usage)
from profiles.core import (
    # Scanner
    scan_and_process,
    ScannedFile,
    is_simple_extension,
    # Config
    auto_select_directory,
    find_active_config,
    merge_config_overrides,
    get_unique_directories,
    # Actions
    launch_selected_file,
    open_config_file,
    open_log_file,
    ActionResult,
    ActionStatus,
    # Infos système
    SystemInfo,
    collect_system_info,
)

# Imports directs de sous-paquets (pour un contrôle fin)
from profiles.core.processing.scanner import scan_and_process, ScannedFile
from profiles.core.config.service import auto_select_directory, find_active_config
from profiles.core.config.models import AppConfig, MachineConfiguration
from profiles.core.config.loader import load_config
from profiles.core.actions import launch_selected_file, ActionStatus, ActionResult
from profiles.core.environment.system import collect_system_info, SystemInfo
from profiles.core.telemetry.diagnostics import get_logger, configure_logger
\`\`\`

### Exemple : Traitement par Lots de Fichiers

\`\`\`python
from profiles.core import scan_and_process, launch_selected_file, ActionStatus


def traiter_tous_les_fichiers(directory, extension=".lnk"):
    """Scanner et lancer tous les fichiers correspondants."""
    results = scan_and_process(
        directory=directory, extension=extension, recursive=True, filter_text=""
    )

    success_count = 0
    for file in results:
        result = launch_selected_file(
            directory=directory, filename=file.filename, release="v1.0", username="lot"
        )

        if result.status == ActionStatus.SUCCESS:
            success_count += 1
            print(f"✓ Lancé : {file.filename}")
        else:
            print(f"✗ Échoué : {file.filename} - {result.message}")

    print(f"\\nTerminé : {success_count}/{len(results)} réussites")
    return success_count == len(results)
\`\`\`

### Exemple : Pipeline de Filtre Personnalisé

\`\`\`python
from profiles.core import scan_and_process


def scan_avance(directory, extension, version_min=None, motifs_exclusion=None):
    """Scanner avec logique de filtrage supplémentaire."""
    results = scan_and_process(
        directory=directory, extension=extension, recursive=True, filter_text=""
    )

    filtered = []
    for file in results:
        # Filtrer par version
        if version_min and file.version < version_min:
            continue

        # Filtrer par motifs d'exclusion
        if motifs_exclusion:
            if any(motif in file.filename for motif in motifs_exclusion):
                continue

        filtered.append(file)

    return filtered


# Utilisation
fichiers = scan_avance(
    directory="/chemin/vers/rep",
    extension=".lnk",
    version_min="v2.0",
    motifs_exclusion=["sauvegarde", "temporaire", "ancien"],
)
\`\`\`

---

## Optimisation des Performances

### Optimiser les Grands Scans

Pour les répertoires avec >10 000 fichiers :

1. **Utiliser des extensions sélectives** :
   \`\`\`python
   results = scan_and_process(
       directory="/grand/repertoire",
       extension=".lnk",  # Extension spécifique
       recursive=True,
       filter_text="",
   )
   \`\`\`

2. **Exclure les répertoires courants volumineux** :
   \`\`\`yaml
   defaults:
     search_exclude_dirs: [.git, node_modules, __pycache__, build, dist]
   \`\`\`

3. **Utiliser le mode non-récursif initialement** :
   \`\`\`python
   # Première passe : non-récursif
   results = scan_and_process(directory="/chemin", extension=".lnk", recursive=False, filter_text="")

   # Deuxième passe : récursif seulement si nécessaire
   if len(results) < expected_min:
       results = scan_and_process(
           directory="/chemin", extension=".lnk", recursive=True, filter_text=""
       )
   \`\`\`

### Gestion Mémoire

ProFiles utilise l'insertion par morceaux pour les grandes listes de fichiers. Pour les interfaces personnalisées :

\`\`\`python
from profiles.core import scan_and_process


def scan_avec_pagination(directory, extension, taille_page=100):
    """Scanner avec support de pagination."""
    all_results = scan_and_process(
        directory=directory, extension=extension, recursive=True, filter_text=""
    )

    # Retourner les résultats paginés
    total_pages = (len(all_results) + taille_page - 1) // taille_page

    def get_page(num_page):
        start = num_page * taille_page
        end = start + taille_page
        return all_results[start:end], total_pages

    return get_page
\`\`\`

---

## Modèles d'Intégration

### Intégration CI/CD

\`\`\`python
#!/usr/bin/env python3
"""Script d'intégration CI/CD."""

import sys
from profiles.core import scan_and_process


def ci_cd_valider(directory, extension, fichiers_requis):
    """Valider que les fichiers requis existent dans le répertoire."""
    results = scan_and_process(
        directory=directory, extension=extension, recursive=False, filter_text=""
    )

    filenames = {f.filename for f in results}
    missing = set(fichiers_requis) - filenames

    if missing:
        print(f"ERREUR : Fichiers requis manquants : {missing}")
        return False

    print(f"✓ Tous les {len(fichiers_requis)} fichiers requis présents")
    return True


if __name__ == "__main__":
    # Exemple : Valider les artefacts de construction
    requis = ["build.exe", "config.json", "README.md"]
    success = ci_cd_valider("/build/output", ".exe", requis)
    sys.exit(0 if success else 1)
\`\`\`

### Intégration de Journalisation

\`\`\`python
from profiles.core import collect_system_info
from profiles.core.telemetry.diagnostics import get_logger, configure_logger


def configurer_journalisation_audit():
    """Configurer la journalisation d'audit pour la conformité."""
    info = collect_system_info()
    logger = configure_logger(
        log_path="audit.log",
        source=f"automatisation-{info.hostname}",
        level="INFO",
    )
    
    return logger


def journaliser_evenement_lancement(nom_fichier, utilisateur, succes):
    """Journaliser l'événement de lancement de fichier."""
    logger = configurer_journalisation_audit()
    
    if succes:
        logger.info(f"Fichier lancé : {nom_fichier} par {utilisateur}")
    else:
        logger.warning(f"Lancement échoué : {nom_fichier} par {utilisateur}")
\`\`\`

### Intégration de Surveillance

\`\`\`python
from profiles.core import scan_and_process
import time


def surveiller_repertoire(directory, extension, intervalle=60):
    """Surveiller le répertoire pour les changements."""
    previous_files = set()

    while True:
        results = scan_and_process(
            directory=directory, extension=extension, recursive=False, filter_text=""
        )

        current_files = {f.filename for f in results}

        # Détecter les nouveaux fichiers
        new_files = current_files - previous_files
        if new_files:
            print(f"Nouveaux fichiers détectés : {new_files}")

        # Détecter les fichiers supprimés
        removed_files = previous_files - current_files
        if removed_files:
            print(f"Fichiers supprimés : {removed_files}")

        previous_files = current_files
        time.sleep(intervalle)
\`\`\`

---

## Meilleures Pratiques

### Gestion des Erreurs

\`\`\`python
from profiles.core import launch_selected_file, ActionStatus


def lancement_securise(directory, nom_fichier):
    """Lancer avec gestion d'erreur complète."""
    try:
        result = launch_selected_file(
            directory=directory, filename=nom_fichier, release="v1.0", username="system"
        )

        if result.status == ActionStatus.SUCCESS:
            return True, "Succès"
        elif result.status == ActionStatus.NOT_FOUND:
            return False, f"Fichier non trouvé : {nom_fichier}"
        elif result.status == ActionStatus.FAILED:
            return False, f"Lancement échoué : {result.message}"
        else:
            return False, f"Statut inconnu : {result.status}"

    except Exception as e:
        return False, f"Exception : {str(e)}"
\`\`\`

### Validation de Configuration

\`\`\`python
from profiles.core import auto_select_directory


def valider_configuration(nom_ordinateur, repertoire_attendu):
    """Valider la configuration avant utilisation."""
    selected = auto_select_directory(None, nom_ordinateur)
    
    if not selected:
        return False, "Aucune configuration trouvée pour le nom d'hôte"
    
    if selected != repertoire_attendu:
        return False, f"Discordance de répertoire : {selected} != {repertoire_attendu}"
    
    return True, "Configuration valide"
\`\`\`

---

## Dépannage

### Problème : Mode headless ne trouve pas la configuration

**Solution** : Spécifier explicitement le chemin de configuration :

\`\`\`bash
python -m profiles --headless --config /chemin/absolu/.profiles
\`\`\`

### Problème : Erreurs d'import dans interface personnalisée

**Solution** : S'assurer que \`src/\` est dans le chemin Python :

\`\`\`python
import sys
from pathlib import Path

# Ajouter le répertoire src au chemin
sys.path.insert(0, str(Path(__file__).parent / "src"))

from profiles.core import scan_and_process
\`\`\`

### Problème : Dégradation des performances avec les grands répertoires

**Solution** : Implémenter la pagination ou le filtrage :

\`\`\`python
# Utiliser un filtre pour réduire l'ensemble de résultats
results = scan_and_process(
    directory="/grand/rep",
    extension=".lnk",
    recursive=True,
    filter_text="production",  # Réduire les résultats
)
\`\`\`

---

## Ressources

- **API Principale** : Voir \`src/profiles/core/\` pour la documentation des modules
- **Architecture** : Voir \`AGENTS.md\` pour les détails de l'architecture en couches
- **Tests** : Voir \`tests/test_core_*\` pour des exemples d'utilisation
- **Configuration** : Voir [configuration-profile.fr.md](../configuration-profile.fr.md)

---

*Dernière mise à jour : 2026-08-02*
<<<<<<<< HEAD:src/profiles/web/dist/assets/_virtual_docs-bundle-C_HKE19W.js
`},{path:"operations/log-format.md",group:"operations",pairId:"log-format",lang:null,title:"Log Format",content:'# Log Format\n\nProFiles writes structured telemetry to `profiles.log` using a key=value grammar.\n\n## Grammar\n\nEvery line follows this shape:\n\n```\n<timestamp> - <LEVEL>  - <hostname>: <EVENT_NAME> key="value" key=value ...\n```\n\n| Token | Format | Example |\n|---|---|---|\n| `timestamp` | `YYYY-MM-DD HH:MM:SS` | `2026-08-29 13:01:15` |\n| `LEVEL` | `DEBUG` / `INFO` / `WARNING` / `ERROR` (4-char pad) | `INFO ` |\n| `hostname` | short machine name | `MACBOOKFA.LOCAL` |\n| `EVENT_NAME` | UPPER_SNAKE_CASE | `SCAN_COMPLETE` |\n| `key` | lowercase_snake_case | `dir` |\n| `value` | quoted if it contains spaces or `=`; bare otherwise | `"base"` / `284` |\n\n## Event Catalogue\n\n| Event | When emitted | Fields |\n|---|---|---|\n| `APP_STARTED` | App startup | `version`, `headless` |\n| `APP_CLOSED` | App shutdown | `uptime_s` |\n| `APP_RESTARTING` | About to spawn new instance | — |\n| `APP_LAUNCHED` | New process spawned | `command` |\n| `APP_GUI_FAILED` | Tk root creation or restart failed | `error` |\n| `CONFIG_LOADED` | Config file parsed successfully | `path`, `mode`, `release` |\n| `CONFIG_RELOADED` | Config reloaded after file change | `path` |\n| `CONFIG_CREATED` | Starter config written | `path` |\n| `CONFIG_INVALID` | YAML/validation error | `error` |\n| `CONFIG_RELOAD_FAILED` | Reload raised | `error` |\n| `CONFIG_CREATE_FAILED` | Starter write failed | `error` |\n| `SCAN_COMPLETE` | Directory scan finished (INFO) | `dir`, `roots` (multi-root scans only), `ext`, `filter`, `files`, `depth` (`1` = selected directory only, N = N levels below it) |\n| `SCAN_METRICS` | Same scan, DEBUG only | `dir`, `roots` (multi-root scans only), `duration_ms`, `rate`, `errors` |\n| `SLOW_SCAN` | Scan slower than 5 s (WARNING) | `dir`, `roots` (multi-root scans only), `duration_ms`, `files`, `errors` |\n| `SCAN_FAILED` | Scan exception | `dir`, `error` |\n| `SCAN_ROOT_SKIPPED` | A configured root missing on disk was excluded from the scan/watch set (DEBUG) | `root`, `reason` |\n| `WATCH_ENABLED` | Watcher set (re)built — user enable or scan re-target | `roots` |\n| `WATCH_DISABLED` | Watcher set stopped — INFO on user disable, WARNING with `reason` on degradation | `roots`, `reason` |\n| `WATCH_ERROR` | One root\'s watcher died; the others keep watching (WARNING) | `root`, `error`, `remaining` |\n| `THEME_SWITCHED` | User changed theme | `value`, `warnings` |\n| `LANG_SWITCHED` | User changed language | `value` |\n| `WCAG_CONTRAST_FAINT` | Theme pair below AA ratio | `pair`, `ratio`, `fg`, `bg` |\n| `FILE_OPEN_CONFIG` | User opened config file | `path` |\n| `FILE_OPEN_LOG` | User opened log file | `path` |\n| `FILE_NOT_FOUND` | Launch target missing | `path` |\n| `FILE_NOT_A_FILE` | Path is not a file | `path` |\n| `FILE_LAUNCHED` | User launched a file (audit) | `path`, `version`, `user`, `args` |\n| `FILE_LAUNCH_FAILED` | Launch raised | `path`, `error` |\n| `FILE_DELETED` | File removed | `path` |\n| `FILE_DELETE_FAILED` | Delete raised | `path`, `error` |\n| `WORKFLOW_STEP` | Workflow step ran | `index`, `total`, `action`, `result` |\n| `WORKFLOW_STEP_FAILED` | Step raised (failmode=warn/skip) | `failmode`, `action` |\n| `WORKFLOW_ABORTED` | Step raised (failmode=abort) | `reason` |\n| `PROCESSING_FAILED` | Per-file error | `path`, `error` |\n| `COMMAND_TIMEOUT` | Exec timeout | `timeout_s`, `command` |\n| `COMMAND_EXIT` | Exec finished (DEBUG) | `code`, `command` |\n| `COMMAND_FAILED` | Exec exception | `error`, `command` |\n| `COMMAND_OUTPUT` | Blocking command finished — captured stdout+stderr, INFO on success / WARNING otherwise | `code`, `command`, `output` (line breaks escaped as `\\n`) |\n| `FILE_REVEALED` | Right-click → Reveal | `path`, `status`, `error` |\n| `EXTERNAL_OPENED` | Right-click → Open folder / Open terminal | `kind`, `path`, `status`, `reason`, `error` |\n| `FILTER_CHANGED` | Right-click → Filter applied | `kind`, `value` |\n| `FILTER_REJECTED` | Right-click → Filter pre-check failed | `kind`, `reason`, `value` |\n| `HASH_COMPUTED` | Right-click → Hash computed | `algorithm`, `path`, `status`, `duration_ms`, `error`, `reason` |\n| `HASH_VERIFIED` | Right-click → Hash verified against clipboard | `algorithm`, `path`, `match`, `status`, `reason`, `error` |\n| `WEB_CLIENT` | Web UI client connected / reconnected after an idle gap / disconnected after going silent (dedup per client IP; idle threshold 120 s) | `event` (`connected` / `reconnected` / `disconnected`), `ip`, `path`, `ua`, `idle_s` |\n| `BIND_CHANGED` | Server rebound between LAN exposure and loopback (status-bar LAN toggle) | `host`, `lan` |\n| `BIND_CHANGE_FAILED` | Rebind request failed; the server reverted to the previous address | `host`, `error` |\n\n## Examples\n\n```\n2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: APP_STARTED version="0.11.0-rc.2" headless=false\n2026-08-29 13:01:15 - DEBUG - MACBOOKFA.LOCAL: SCAN_COMPLETE dir="base" ext="*" filter="" files=284 depth=10\n2026-08-29 13:01:15 - DEBUG - MACBOOKFA.LOCAL: SCAN_METRICS dir="base" duration_ms=25.657 rate=11082.31 errors=0\n2026-08-29 13:01:22 - INFO  - MACBOOKFA.LOCAL: THEME_SWITCHED value=dark warnings=2\n2026-08-29 13:01:22 - WARNING - MACBOOKFA.LOCAL: WCAG_CONTRAST_FAINT pair="border/surface" ratio=4.22 fg=#7A7680 bg=#121212\n2026-08-29 13:01:30 - INFO  - MACBOOKFA.LOCAL: FILE_LAUNCHED path="/Users/falbany/.../README.md" version="0.11.0-rc.2" user="falbany" args="-"\n2026-08-29 13:01:40 - INFO  - MACBOOKFA.LOCAL: COMMAND_OUTPUT code=0 command="run_tests.cmd" output="42 passed\\n0 failed"\n2026-08-29 13:01:51 - INFO  - MACBOOKFA.LOCAL: APP_CLOSED uptime_s=36\n```\n\n> The app emits SemVer versions (e.g. `0.11.0-rc.2`) since v0.9.0; older logs may\n> show CalVer strings such as `2026.8.0`.\n\n## Useful Grep Examples\n\n**All failed scans:**\n```bash\ngrep \'SCAN_FAILED\' profiles.log\n```\n\n**Themes that produced contrast warnings:**\n```bash\ngrep \'THEME_SWITCHED.*warnings=[1-9]\' profiles.log\n```\n\n**Largest scans by file count:**\n```bash\ngrep \'SCAN_COMPLETE\' profiles.log | awk -F\'files=\' \'{print $2 " " $0}\' | sort -nr | head\n```\n\n**Slowest scans (DEBUG only):**\n```bash\ngrep \'SCAN_METRICS\' profiles.log | awk -F\'duration_ms=\' \'{print $2}\' | sort -nr | head\n```\n\n**Audit trail (who launched what):**\n```bash\ngrep \'FILE_LAUNCHED\' profiles.log\n```\n\n**Client connections (who opened the web UI):**\n```bash\ngrep \'WEB_CLIENT\' profiles.log\n```\n\n**All right-click filter changes:**\n```bash\ngrep \'FILTER_CHANGED\' profiles.log\n```\n\n**All hash verifications that mismatched (WARNING):**\n```bash\ngrep \'HASH_VERIFIED.*match=false\' profiles.log\n```\n\n**Watch degradation post-mortem (which root dropped, what survived):**\n```bash\ngrep -E \'(WATCH_ERROR|WATCH_DISABLED.*reason=|SCAN_ROOT_SKIPPED)\' profiles.log\n```\n\n**All right-click reveal/launch failures:**\n```bash\ngrep -E \'(FILE_REVEALED.*status="failed"|FILE_LAUNCH_FAILED)\' profiles.log\n```\n\n## See Also\n\n- `src/profiles/core/telemetry/events.py` — event helper source of truth\n- `tests/core/telemetry/test_events.py` — one test per event\n'},{path:"performance-metrics-guide.md",group:"operations",pairId:"performance-metrics-guide",lang:null,title:"Performance Metrics Guide",content:`# Performance Metrics Guide
========
`},{path:"operations/log-format.md",group:"operations",pairId:"log-format",lang:null,title:"Log Format",content:'# Log Format\n\nProFiles writes structured telemetry to `profiles.log` using a key=value grammar.\n\n## Grammar\n\nEvery line follows this shape:\n\n```\n<timestamp> - <LEVEL>  - <hostname>: <EVENT_NAME> key="value" key=value ...\n```\n\n| Token | Format | Example |\n|---|---|---|\n| `timestamp` | `YYYY-MM-DD HH:MM:SS` | `2026-08-29 13:01:15` |\n| `LEVEL` | `DEBUG` / `INFO` / `WARNING` / `ERROR` (4-char pad) | `INFO ` |\n| `hostname` | short machine name | `MACBOOKFA.LOCAL` |\n| `EVENT_NAME` | UPPER_SNAKE_CASE | `SCAN_COMPLETE` |\n| `key` | lowercase_snake_case | `dir` |\n| `value` | quoted if it contains spaces or `=`; bare otherwise | `"base"` / `284` |\n\n## Event Catalogue\n\n| Event | When emitted | Fields |\n|---|---|---|\n| `APP_STARTED` | App startup | `version`, `headless` |\n| `APP_CLOSED` | App shutdown | `uptime_s` |\n| `APP_RESTARTING` | About to spawn new instance | — |\n| `APP_LAUNCHED` | New process spawned | `command` |\n| `APP_GUI_FAILED` | Tk root creation or restart failed | `error` |\n| `CONFIG_LOADED` | Config file parsed successfully | `path`, `mode`, `release` |\n| `CONFIG_RELOADED` | Config reloaded after file change | `path` |\n| `CONFIG_CREATED` | Starter config written | `path` |\n| `CONFIG_INVALID` | YAML/validation error | `error` |\n| `CONFIG_RELOAD_FAILED` | Reload raised | `error` |\n| `CONFIG_CREATE_FAILED` | Starter write failed | `error` |\n| `SCAN_COMPLETE` | Directory scan finished — exactly one line per scan (INFO, unconditional); `duration_ms`/`rate` appended only when `scan_metrics` is enabled | `dir`, `roots` (multi-root scans only), `filter`, `ext`, `depth` (`1` = selected directory only, N = N levels below it), `files`, `duration_ms` + `rate` (scan_metrics only), `errors` (always, even `0`) |\n| `SLOW_SCAN` | Timed scan slower than 5 s (WARNING) | `dir`, `roots` (multi-root scans only), `files`, `duration_ms`, `errors` |\n| `SCAN_FAILED` | Scan exception | `dir`, `error` |\n| `SCAN_ROOT_SKIPPED` | A configured root missing on disk was excluded from the scan/watch set (DEBUG) | `root`, `reason` |\n| `WATCH_ENABLED` | Watcher set (re)built — user enable or scan re-target | `roots` |\n| `WATCH_DISABLED` | Watcher set stopped — INFO on user disable, WARNING with `reason` on degradation | `roots`, `reason` |\n| `WATCH_ERROR` | One root\'s watcher died; the others keep watching (WARNING) | `root`, `error`, `remaining` |\n| `THEME_SWITCHED` | User changed theme | `value`, `warnings` |\n| `LANG_SWITCHED` | User changed language | `value` |\n| `WCAG_CONTRAST_FAINT` | Theme pair below AA ratio | `pair`, `ratio`, `fg`, `bg` |\n| `FILE_OPEN_CONFIG` | User opened config file | `path` |\n| `FILE_OPEN_LOG` | User opened log file | `path` |\n| `FILE_NOT_FOUND` | Launch target missing | `path` |\n| `FILE_NOT_A_FILE` | Path is not a file | `path` |\n| `FILE_LAUNCHED` | User launched a file (audit) | `path`, `version`, `user`, `args` |\n| `FILE_LAUNCH_FAILED` | Launch raised | `path`, `error` |\n| `FILE_DELETED` | File removed | `path` |\n| `FILE_DELETE_FAILED` | Delete raised | `path`, `error` |\n| `WORKFLOW_STEP` | Workflow step ran | `index`, `total`, `action`, `result` |\n| `WORKFLOW_STEP_FAILED` | Step raised (failmode=warn/skip) | `failmode`, `action` |\n| `WORKFLOW_ABORTED` | Step raised (failmode=abort) | `reason` |\n| `PROCESSING_FAILED` | Per-file error | `path`, `error` |\n| `COMMAND_TIMEOUT` | Exec timeout | `timeout_s`, `command` |\n| `COMMAND_EXIT` | Exec finished (DEBUG) | `code`, `command` |\n| `COMMAND_FAILED` | Exec exception | `error`, `command` |\n| `COMMAND_OUTPUT` | Blocking command finished — captured stdout+stderr, INFO on success / WARNING otherwise | `code`, `command`, `output` (line breaks escaped as `\\n`) |\n| `FILE_REVEALED` | Right-click → Reveal | `path`, `status`, `error` |\n| `EXTERNAL_OPENED` | Right-click → Open folder / Open terminal | `kind`, `path`, `status`, `reason`, `error` |\n| `FILTER_CHANGED` | Right-click → Filter applied | `kind`, `value` |\n| `FILTER_REJECTED` | Right-click → Filter pre-check failed | `kind`, `reason`, `value` |\n| `HASH_COMPUTED` | Right-click → Hash computed | `algorithm`, `path`, `status`, `duration_ms`, `error`, `reason` |\n| `HASH_VERIFIED` | Right-click → Hash verified against clipboard | `algorithm`, `path`, `match`, `status`, `reason`, `error` |\n| `WEB_CLIENT` | Web UI client connected / reconnected after an idle gap / disconnected after going silent (dedup per client IP; idle threshold 120 s) | `event` (`connected` / `reconnected` / `disconnected`), `ip`, `path`, `ua`, `idle_s` |\n| `BIND_CHANGED` | Server rebound between LAN exposure and loopback (status-bar LAN toggle) | `host`, `lan` |\n| `BIND_CHANGE_FAILED` | Rebind request failed; the server reverted to the previous address | `host`, `error` |\n\n## Examples\n\n```\n2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: APP_STARTED version="0.11.0-rc.2" headless=false\n2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: SCAN_COMPLETE dir="base" filter="" ext=* depth=10 files=284 duration_ms=25.657 rate=11069.10 errors=0\n2026-08-29 13:01:22 - INFO  - MACBOOKFA.LOCAL: THEME_SWITCHED value=dark warnings=2\n2026-08-29 13:01:22 - WARNING - MACBOOKFA.LOCAL: WCAG_CONTRAST_FAINT pair="border/surface" ratio=4.22 fg=#7A7680 bg=#121212\n2026-08-29 13:01:30 - INFO  - MACBOOKFA.LOCAL: FILE_LAUNCHED path="/Users/falbany/.../README.md" version="0.11.0-rc.2" user="falbany" args="-"\n2026-08-29 13:01:40 - INFO  - MACBOOKFA.LOCAL: COMMAND_OUTPUT code=0 command="run_tests.cmd" output="42 passed\\n0 failed"\n2026-08-29 13:01:51 - INFO  - MACBOOKFA.LOCAL: APP_CLOSED uptime_s=36\n```\n\n> With `scan_metrics: false` the `SCAN_COMPLETE` line is still emitted,\n> without the `duration_ms=`/`rate=` tail:\n> `SCAN_COMPLETE dir="base" filter="" ext=* depth=10 files=284 errors=0`.\n\n> The app emits SemVer versions (e.g. `0.11.0-rc.2`) since v0.9.0; older logs may\n> show CalVer strings such as `2026.8.0`.\n\n## Useful Grep Examples\n\n**All failed scans:**\n```bash\ngrep \'SCAN_FAILED\' profiles.log\n```\n\n**Themes that produced contrast warnings:**\n```bash\ngrep \'THEME_SWITCHED.*warnings=[1-9]\' profiles.log\n```\n\n**Largest scans by file count:**\n```bash\ngrep \'SCAN_COMPLETE\' profiles.log | awk -F\'files=\' \'{print $2 " " $0}\' | sort -nr | head\n```\n\n**Slowest scans (metrics-enabled sessions only):**\n```bash\ngrep \'SCAN_COMPLETE\' profiles.log | awk -F\'duration_ms=\' \'{print $2}\' | sort -nr | head\n```\n\n**Audit trail (who launched what):**\n```bash\ngrep \'FILE_LAUNCHED\' profiles.log\n```\n\n**Client connections (who opened the web UI):**\n```bash\ngrep \'WEB_CLIENT\' profiles.log\n```\n\n**All right-click filter changes:**\n```bash\ngrep \'FILTER_CHANGED\' profiles.log\n```\n\n**All hash verifications that mismatched (WARNING):**\n```bash\ngrep \'HASH_VERIFIED.*match=false\' profiles.log\n```\n\n**Watch degradation post-mortem (which root dropped, what survived):**\n```bash\ngrep -E \'(WATCH_ERROR|WATCH_DISABLED.*reason=|SCAN_ROOT_SKIPPED)\' profiles.log\n```\n\n**All right-click reveal/launch failures:**\n```bash\ngrep -E \'(FILE_REVEALED.*status="failed"|FILE_LAUNCH_FAILED)\' profiles.log\n```\n\n## See Also\n\n- `src/profiles/core/telemetry/events.py` — event helper source of truth\n- `tests/core/telemetry/test_events.py` — one test per event\n'},{path:"performance-metrics-guide.md",group:"operations",pairId:"performance-metrics-guide",lang:null,title:"Performance Metrics Guide",content:`# Performance Metrics Guide
>>>>>>>> 877b5a6 (feat(telemetry): attribute scan lines with trigger=user|watch|barcode|auto (#268 §2)):src/profiles/web/dist/assets/_virtual_docs-bundle-DqWf88i7.js

> 🏠 **[Documentation Home](./README.md)** | 
> ⚙️ **[Configuration](./configuration-profile.en.md)** | 
> 🔧 **[Hooks](./hooks-guide.en.md)** | 
> 📊 **[Dynamic Columns](./columns-guide.en.md)**

---

## 📊 Overview

ProFiles includes built-in performance monitoring for file scanning operations. When enabled, the application logs detailed metrics about each scan, helping you:

- **Monitor scan performance** over time
- **Identify bottlenecks** in large directory trees
- **Optimize configuration** (exclusions, recursive settings)
- **Track throughput** (files/second) for capacity planning

---

## 🔧 Enabling Performance Metrics

### Via Configuration File

Add the \`scan_metrics\` setting to your \`defaults\` section:

\`\`\`yaml
defaults:
  scan_metrics: true
  verbose: DEBUG
\`\`\`

**Available values**:
- \`true\` (or \`yes\`, \`1\`, \`on\`) - Enable metrics logging
- \`false\` (or \`no\`, \`0\`, \`off\`) - Disable metrics logging (default)

> **Note**: Metrics are logged at **DEBUG** level. You must set \`verbose: DEBUG\` to see them.

### Via Code (Programmatic API)

When using ProFiles programmatically:

\`\`\`python
from profiles.core.config.models import AppConfig
from profiles.core.processing.scanner import scan_and_process

# Create config with metrics enabled
config = AppConfig(
    search_dir="/path/to/scan",
    scan_metrics=True,  # Enable metrics
    verbose="DEBUG",
)

# Scan with automatic metrics logging
results = scan_and_process(
    directory=config.search_dir,
    extension=".mttl",
    recursive=True,
    config=config,  # Pass config for automatic metrics
)
\`\`\`

---

## 📈 Metrics Output

When enabled, ProFiles logs the following metrics after each scan operation:

\`\`\`
DEBUG Scan metrics: {'directory': '/path/to/scan', 
                     'file_count': 150, 
                     'duration_ms': 245.6, 
                     'files_per_second': 610.7, 
                     'depth': 10, 
                     'error_count': 0}
\`\`\`

### Metric Fields

| Field | Type | Description |
|-------|------|-------------|
| \`directory\` | string | Absolute path of the scanned directory |
| \`file_count\` | integer | Number of files found matching criteria |
| \`duration_ms\` | float | Total scan duration in milliseconds |
| \`files_per_second\` | float | Throughput (files processed per second) |
| \`depth\` | integer | Effective scan depth: 1 = selected directory only, N = N levels below it |
| \`error_count\` | integer | Number of errors encountered during scan |

---

## 🎯 Use Cases

### 1. **Performance Baseline**

Track scan performance over time to establish baselines:

\`\`\`yaml
defaults:
  scan_metrics: true
  verbose: DEBUG
\`\`\`

**Example log output**:
\`\`\`
2026-08-03 10:15:23 DEBUG Scan metrics: {'file_count': 150, 'duration_ms': 245.6, 'files_per_second': 610.7}
2026-08-03 10:20:45 DEBUG Scan metrics: {'file_count': 152, 'duration_ms': 251.3, 'files_per_second': 604.8}
2026-08-03 10:25:12 DEBUG Scan metrics: {'file_count': 148, 'duration_ms': 238.9, 'files_per_second': 619.5}
\`\`\`

**Analysis**: Consistent performance around 600-620 files/second.

### 2. **Optimization Testing**

Test different exclusion patterns to improve scan speed:

\`\`\`yaml
# Before optimization
defaults:
  search_exclude_dirs: [.git]
  scan_metrics: true

# After optimization - add more exclusions
defaults:
  search_exclude_dirs: [.git, __pycache__, bin, obj, tmp, Debug]
  scan_metrics: true
\`\`\`

**Compare metrics**:
- **Before**: 1500 files, 2500ms, 600 files/sec
- **After**: 800 files, 900ms, 889 files/sec (+48% improvement)

### 3. **Recursive vs Non-Recursive**

Evaluate the performance impact of recursive scanning:

\`\`\`yaml
# Shallow scan (Depth 1 — selected directory only)
defaults:
  max_search_depth: 1
  scan_metrics: true

# Recursive scan at the configured depth
defaults:
  max_search_depth: 10
  scan_metrics: true
\`\`\`

### 4. **Large Directory Monitoring**

Monitor scans of very large directory trees (10,000+ files):

\`\`\`
DEBUG Scan metrics: {'directory': 'D:\\\\Production\\\\Tests', 
                     'file_count': 15420, 
                     'duration_ms': 3245.8, 
                     'files_per_second': 4751.2, 
                     'depth': 10}
\`\`\`

**Insight**: ~4750 files/sec on large tree indicates healthy performance.

---

## 🔍 Troubleshooting

### Metrics Not Appearing

**Problem**: \`scan_metrics: true\` but no metrics in logs.

**Solutions**:
1. Verify \`verbose: DEBUG\` is set
2. Check log file path and permissions
3. Ensure you're scanning a directory (not an empty one)

\`\`\`yaml
defaults:
  verbose: DEBUG
  scan_metrics: true
\`\`\`

### Slow Scan Performance

**Symptoms**: \`files_per_second\` < 100

**Possible causes**:
1. **Network drive** - Scanning over network is slower
2. **Antivirus** - Real-time scanning adds overhead
3. **Too many files** - Consider exclusions
4. **Deep recursive scan** - A shallow scan (Depth 1) is faster

**Recommendations**:
\`\`\`yaml
defaults:
  # Add aggressive exclusions
  search_exclude_dirs: [.git, __pycache__, bin, obj, tmp, Debug, Release, .vs]
  search_exclude_files: ["*backup*", "*.tmp", "~$*", "*.log"]

  # Limit the scan depth if possible (1 = selected directory only)
  max_search_depth: 1

  # Enable metrics to verify improvement
  scan_metrics: true
\`\`\`

### High Error Count

**Problem**: \`error_count\` > 0 in metrics

**Possible causes**:
1. Permission denied on some directories
2. File system errors
3. Locked files

**Action**: Check logs for specific error messages and adjust permissions or exclusions.

---

## 📊 Performance Benchmarks

### Typical Performance Ranges

| Scenario | Files/Second | Notes |
|----------|--------------|-------|
| **Local SSD, small tree (<1000 files)** | 2000-5000 | Excellent performance |
| **Local SSD, medium tree (1000-10000 files)** | 1000-3000 | Good performance |
| **Local HDD, large tree (10000+ files)** | 500-1500 | Acceptable |
| **Network drive (LAN)** | 200-800 | Expected slowdown |
| **Network drive (WAN)** | 50-200 | Significant latency |

### Optimization Tips

1. **Use exclusions** - Skip unnecessary directories
2. **Non-recursive scans** - When subdirectories aren't needed
3. **Local storage** - Avoid network drives for frequent scans
4. **SSD over HDD** - Significant performance difference
5. **Close file explorers** - Prevents file locking issues

---

## 🛠️ Advanced Usage

### Programmatic Metrics Access

For custom applications, access metrics directly:

\`\`\`python
from profiles.core.telemetry.metrics import ScanTimer
import logging

logger = logging.getLogger(__name__)

timer = ScanTimer("/path/to/scan", depth=10)
timer.__enter__()

# Perform scan
results = perform_scan()

timer.record_files(len(results))
timer.__exit__(None, None, None)

# Access metrics programmatically
metrics = timer.get_metrics()
if metrics:
    logger.info(f"Scan completed: {metrics.file_count} files in {metrics.duration_ms:.2f}ms")
    logger.info(f"Throughput: {metrics.files_per_second:.2f} files/sec")
\`\`\`

### Custom Logging Format

Configure custom log format to include metrics:

\`\`\`python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s [%(source)s] %(message)s",
    handlers=[logging.FileHandler("profiles.log"), logging.StreamHandler()],
)
\`\`\`

---

## 🧪 Benchmark Script

The repo-root dev tool \`benchmark.py\` formalizes the manual A/B procedure
used for #227's performance gate (PR #235). It measures
\`scan_and_process_dynamic\` throughput (files/second) on a fixed tree across
three scenarios:

| Scenario    | Filter       | Columns           | Code path exercised |
|-------------|--------------|-------------------|---------------------|
| \`plain\`     | *(none)*     | none              | Zero-cost invariant — **the ±10% regression gate applies to this scenario** |
| \`operators\` | \`size:>10mb\` | none              | Collection-loop stat path |
| \`columns\`   | *(none)*     | template defaults | Worker-pool stat path |

Rate semantics: the \`operators\` scenario's rate is **matched** files per
scan-second — the numerator is the number of files passing the \`size:>10mb\`
filter (e.g. 4 on the current repo tree), not the whole tree — so use its
\`duration_ms\` for throughput comparisons. The ±10% regression gate applies
to the \`plain\` scenario only.

### Usage

\`\`\`bash
uv run python benchmark.py                    # run all scenarios + print the report
uv run python benchmark.py --runs 5           # more measured runs (default 3, min 1)
uv run python benchmark.py --save             # also write benchmark-baseline.json
uv run python benchmark.py --compare          # also compare vs the baseline (exit 1 on regression)
uv run python benchmark.py --directory /path  # measure a different tree
\`\`\`

- \`--save\` writes a machine-local baseline (path printed); \`--compare\`
  loads it, prints a verdict table and exits **1** if any scenario is a
  REGRESSION (baseline missing → exit 2).
- Verdicts: \`PASS\` (within ±10% of the baseline median rate; improvements
  pass), \`REGRESSION\` (slower by more than 10%), \`STALE-TREE\` (file count
  drifted >1% — warning only, delta still shown), \`NEW\` (scenario absent
  from the baseline).
- Baselines are machine-local: \`benchmark-baseline.json\` is **git-ignored**
  — only compare numbers recorded on the same machine, Python version and
  tree.
- PR #235's gate numbers (attribute columns at zero cost for \`plain\`) are
  reproducible with this script: save a baseline before a change, check out
  the change, re-run with \`--compare\`, and require \`plain\` to stay \`PASS\`.

---

## 📚 Related Documentation

- **[Configuration Reference](./configuration-profile.en.md)** - Full \`.profiles\` configuration guide
- **[Advanced Guide](./advanced/advanced-guide.en.md)** - CLI automation and programmatic API
- **[AGENTS.md](../AGENTS.md)** - Architecture and performance best practices

---

## 🔄 Version History

- **v2026.7.0** - Initial performance metrics implementation
- **v2026.8.0** - Added \`scan_metrics\` config option, integrated with GUI

---

*Last updated: 2026-08-03*
`},{path:"column-library.md",group:"operations",pairId:"column-library",lang:"fr",title:"Bibliothèque de Colonnes Dynamiques — Guide de Référence",content:`# Bibliothèque de Colonnes Dynamiques — Guide de Référence

> 🏠 **[Documentation Home](./README.md)** |
> 📦 **[Installation](./installation-guide.fr.md)** |
> ⚙️ **[Configuration](./configuration-profile.fr.md)** |
> 🔧 **[Hooks](./hooks-guide.en.md)** |
> 📊 **Colonnes Dynamiques** |
> 🚀 **[Guide Avancé](./advanced/guide-avance.fr.md)**

---

## Introduction

Cette bibliothèque fournit des configurations de colonnes **prêtes à l'emploi** pour ProFiles. Copiez-collez les blocs qui vous conviennent sous la section \`columns:\` de votre fichier \`.profiles\`.

---

## 🧠 Macros de Motifs Intégrés

Au lieu d'écrire une regex personnalisée, utilisez un mot-clé intégré comme valeur de \`match\`. Les mots-clés sont comparés sans tenir compte de la casse.

| Mot-clé       | Extrait                          |
| ------------- | --------------------------------- |
| \`version\`     | Numéro de version après \`_V\` ou \`-V\` |
| \`date\`        | Date ISO ou YYYYMMDD              |
| \`git_commit\`  | Hash court de commit git        |
| \`type\`        | Dernier tag de type d'environnement |
| \`filename\`    | Nom de fichier sans chemin      |
| \`extension\`   | Extension (sans le point)       |
| \`size\`        | Taille lisible, base binaire 1024 (ex. \`12.4 MB\` ; octets exacts sous 1 KB, ex. \`512 B\`) |
| \`size_bytes\`  | Nombre d'octets brut (entier, ex. \`13002394\`) |
| \`modified\`    | Date de dernière modification ; \`transform\` = motif strftime (défaut \`%Y-%m-%d %H:%M:%S\`, heure locale) |
| \`created\`     | Date de création (sur Linux : repli sur la date de changement d'inode) |
| \`path\`        | Répertoire contenant le fichier (« . » à la racine du scan) |

> **⚠️ Coût de scan** : les mots-clés \`size\`, \`size_bytes\`, \`modified\` et \`created\`
> lisent les attributs via un \`stat\` par fichier — exécuté en parallèle dans le pool
> de workers, et uniquement quand une telle colonne est configurée (ou que le filtre
> porte des opérateurs d'attributs). \`path\` ne déclenche jamais de \`stat\`.

Exemple :

\`\`\`yaml
columns:
  Version:
    name: Version
    width: 100
    stretch: false
    match: version           # mot-clé intégré
    transform: "{group:1}"
    priority: 10
\`\`\`

---

## 📊 Attributs Fichiers (Taille, Dates, Chemin)

Ces colonnes affichent les attributs du fichier (taille, horodatages, répertoire
parent). Copiez-les sous \`columns:\` — le modèle starter (\`--init\`) embarque déjà
File/Path/FileName/Size/Modified.

### Taille (lisible, base 1024)
\`\`\`yaml
  Size:
    name: Size
    width: 110
    stretch: false
    match: size                     # taille lisible, base 1024
    priority: 20
\`\`\`

Filtre d'exemple : \`size:>10mb\` — fichiers de plus de 10 MB.

### Date de Modification (motif strftime)
\`\`\`yaml
  Modified:
    name: Modified
    width: 150
    stretch: false
    match: modified
    transform: '%d/%m/%Y %H:%M'     # motif strftime (défaut : %Y-%m-%d %H:%M:%S)
    priority: 10
\`\`\`

Filtre d'exemple : \`modified:<7d\` — modifiés dans les 7 derniers jours.

### Répertoire Parent (mot-clé path)
\`\`\`yaml
  Path:
    name: Path
    width: 200
    stretch: false
    match: path                     # répertoire contenant ; "." à la racine du scan
    priority: 40
    default: "."
\`\`\`

Filtre d'exemple : \`Archives\` — un terme simple filtre déjà sur le chemin affiché
(aucun opérateur \`path:\` n'existe).

### Variantes brutes et requêtes par opérateur

| Mot-clé      | \`match\`       | Exemple de filtre       | Signification                                |
| ------------ | ------------- | ----------------------- | -------------------------------------------- |
| \`size\`       | \`size\`        | \`size:>10mb\`            | plus de 10 MB (base binaire)                 |
| \`size_bytes\` | \`size_bytes\`  | \`size_bytes:>1048576\`   | plus de 1 048 576 octets                     |
| \`modified\`   | \`modified\`    | \`modified:<7d\`          | modifiés dans les 7 derniers jours           |
| \`created\`    | \`created\`     | \`created:>2026-11-01\`   | créés à partir du 1er novembre 2026 (minuit local) |
| \`path\`       | \`path\`        | *(terme simple)*        | filtre déjà sur le chemin affiché            |

Les formes complètes (\`size:<500kb\`, \`size:1kb..1mb\`, \`modified:>7d\`,
\`modified:1d..7d\`, \`modified:today\`, …) sont documentées dans le
[Guide des Colonnes Dynamiques](./columns-guide.fr.md#filtrage-avec-les-opérateurs-dattributs).

---

## 📁 Colonnes de Base

### Nom de Fichier Complet (avec extension)
\`\`\`yaml
columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100
\`\`\`

### Nom de Fichier (sans extension)
\`\`\`yaml
  FileName:
    name: FileName
    width: 200
    stretch: false
    match: '([^/\\\\]+)\\.[^.]+$'
    transform: '{group:1}'
    priority: 100
\`\`\`

### Extension de Fichier
\`\`\`yaml
  Extension:
    name: Extension
    width: 80
    stretch: false
    match: '\\.([^.]+)$'
    transform: '{group:1}'
    priority: 50
\`\`\`

### Chemin Complet (répertoire)
\`\`\`yaml
  Path:
    name: Path
    width: 300
    stretch: false
    match: '(.+[\\\\/])'
    transform: '{group:1}'
    priority: 10
    default: "."
\`\`\`

> Astuce : le mot-clé intégré \`match: path\` (section [Attributs Fichiers](#-attributs-fichiers-taille-dates-chemin) ci-dessus) fait la même chose sans regex.

### Nom de Fichier Seulement (sans chemin)
\`\`\`yaml
  FileNameOnly:
    name: FileNameOnly
    width: 250
    stretch: false
    match: '([^/\\\\]+)$'
    transform: '{group:1}'
    priority: 90
\`\`\`

---

## 🔢 Versions et Révisions

### Version Simple (_Vxxx)
\`\`\`yaml
  Version:
    name: Version
    width: 100
    stretch: false
    match: '_V([^\\\\/]+)'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Version Numérique (_V01, _V02, etc.)
\`\`\`yaml
  VersionNum:
    name: VersionNum
    width: 60
    stretch: false
    match: '_V(\\d+)'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Version avec Release (_V01-Rel6.2.1)
\`\`\`yaml
  VersionFull:
    name: VersionFull
    width: 120
    stretch: false
    match: '_V([^-]+-Rel[^\\\\/]+)'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Date de Version (_V2026.7 ou _V20260715)
\`\`\`yaml
  VersionDate:
    name: VersionDate
    width: 100
    stretch: false
    match: '_V(\\d{4}\\.?\\d{2,4})'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Numéro de Build
\`\`\`yaml
  Build:
    name: Build
    width: 70
    stretch: false
    match: 'build(\\d+)'
    transform: '{group:1}'
    priority: 9
\`\`\`

### Numéro de Révision (_Rev01, _Rev02)
\`\`\`yaml
  Revision:
    name: Revision
    width: 70
    stretch: false
    match: '_Rev(\\d+)'
    transform: '{group:1}'
    priority: 18
\`\`\`

### Version Semantique (1.2.3)
\`\`\`yaml
  SemVer:
    name: SemVer
    width: 90
    stretch: false
    match: '(\\d+\\.\\d+\\.\\d+)'
    transform: '{group:1}'
    priority: 15
\`\`\`

---

## 🏭 Environnements et Types

### Type d'Environnement (PRO, DEV, TEST, TMP)
\`\`\`yaml
  Type:
    name: Type
    width: 70
    stretch: false
    match: '(PRO|ENG|DEV|TMP|DEBUG|TEST|PROD)'
    transform: '{group:1}'
    priority: 15
\`\`\`

### Type avec Priorité depuis la Fin (Dernier Match)
\`\`\`yaml
  TypeLast:
    name: TypeLast
    width: 70
    stretch: false
    match: '(PRO|ENG|DEV|TMP|DEBUG)(?!.*(PRO|ENG|DEV|TMP|DEBUG))'
    transform: '{group:1}'
    priority: 15
\`\`\`

### Statut de Version (Release, Beta, Alpha, RC)
\`\`\`yaml
  Status:
    name: Status
    width: 80
    stretch: false
    match: '(Release|Beta|Alpha|RC)'
    transform: '{group:1}'
    priority: 18
\`\`\`

### Niveau de Qualité (QTY_PRO, QTY_ENG, etc.)
\`\`\`yaml
  QualityLevel:
    name: QualityLevel
    width: 90
    stretch: false
    match: '(QTY_PRO|QTY_ENG|QTY_DEV|LOC_A|LOC_B|LOC_C)'
    transform: '{group:1}'
    priority: 12
\`\`\`

### Environnement (Prod, Dev, Test, Stage)
\`\`\`yaml
  Environment:
    name: Environment
    width: 90
    stretch: false
    match: '(Prod|Dev|Test|Stage|Preprod)'
    transform: '{group:1}'
    priority: 16
\`\`\`

### Mode de Debug (Debug, Release, Optimized)
\`\`\`yaml
  BuildMode:
    name: BuildMode
    width: 80
    stretch: false
    match: '(Debug|Release|Optimized|Profile)'
    transform: '{group:1}'
    priority: 17
\`\`\`

---

## 🏢 Projets et Équipements

### Code Projet
\`\`\`yaml
  Project:
    name: Project
    width: 100
    stretch: false
    match: '(PROJ|DEV|PRJ|EMBED|APP)'
    transform: '{group:1}'
    priority: 25
\`\`\`

### Nom de Périphérique Complet
\`\`\`yaml
  Device:
    name: Device
    width: 120
    stretch: false
    match: 'Device_([A-Za-z0-9_]+)'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Identifiant Périphérique (ABC123, XYZ789)
\`\`\`yaml
  DeviceID:
    name: DeviceID
    width: 100
    stretch: false
    match: 'Device_([A-Z0-9]+)'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Modèle ou Référence (MOD001A, MOD002B)
\`\`\`yaml
  Model:
    name: Model
    width: 110
    stretch: false
    match: '(MOD\\d+[A-Z]|DEV\\d+|TOOL\\d+|SYS\\d+)'
    transform: '{group:1}'
    priority: 18
\`\`\`

### Famille de Produit
\`\`\`yaml
  Family:
    name: Family
    width: 100
    stretch: false
    match: '(Family_[A-Z0-9]+|Fam_[A-Z]+)'
    transform: '{group:1}'
    priority: 22
\`\`\`

### Code Client
\`\`\`yaml
  Client:
    name: Client
    width: 90
    stretch: false
    match: '(Client_[A-Z0-9]+|C_[A-Z]{2,4})'
    transform: '{group:1}'
    priority: 24
\`\`\`

---

## 📍 Localisation et Sites

### Site ou Localisation
\`\`\`yaml
  Site:
    name: Site
    width: 100
    stretch: false
    match: '(SITE_A|SITE_B|SITE_C|SITE_NORTH|SITE_SOUTH)'
    transform: '{group:1}'
    priority: 14
\`\`\`

### Région ou Zone
\`\`\`yaml
  Region:
    name: Region
    width: 90
    stretch: false
    match: '(Region_[A-Z]+|Zone_[A-Z0-9]+)'
    transform: '{group:1}'
    priority: 13
\`\`\`

### Pays ou Code Pays
\`\`\`yaml
  Country:
    name: Country
    width: 70
    stretch: false
    match: '(FR|DE|EN|ES|IT|JP|CN|US)'
    transform: '{group:1}'
    priority: 11
\`\`\`

### Bureau ou Département
\`\`\`yaml
  Department:
    name: Department
    width: 110
    stretch: false
    match: '(DEPT_[A-Z0-9]+|Bureau_[A-Z]+)'
    transform: '{group:1}'
    priority: 12
\`\`\`

---

## 🔧 Configurations Techniques

### Architecture (x32, x64, ARM)
\`\`\`yaml
  Arch:
    name: Arch
    width: 60
    stretch: false
    match: '(AMD64|x64|x86|ARM|ARM64)'
    transform: '{group:1}'
    priority: 15
\`\`\`

### Langue ou Locale
\`\`\`yaml
  Language:
    name: Language
    width: 70
    stretch: false
    match: '(FR|EN|DE|ES|IT|JA|ZH|RU)'
    transform: '{group:1}'
    priority: 11
\`\`\`

### Plateforme (Windows, Linux, Mac)
\`\`\`yaml
  Platform:
    name: Platform
    width: 80
    stretch: false
    match: '(Win|Linux|Mac|Android|iOS)'
    transform: '{group:1}'
    priority: 16
\`\`\`

### Version de Runtime
\`\`\`yaml
  Runtime:
    name: Runtime
    width: 90
    stretch: false
    match: '(rt_\\d+\\.\\d+|runtime-\\d+\\.\\d+)'
    transform: '{group:1}'
    priority: 14
\`\`\`

### Configuration Spécifique
\`\`\`yaml
  Config:
    name: Config
    width: 100
    stretch: false
    match: '(cfg_[A-Z0-9]+|config-[a-z]+)'
    transform: '{group:1}'
    priority: 13
\`\`\`

---

## 📅 Dates et Timestamps

### Date de Création (YYYY.MM.DD)
\`\`\`yaml
  Date:
    name: Date
    width: 100
    stretch: false
    match: '(\\d{4}\\.\\d{2}\\.\\d{2})'
    transform: '{group:1}'
    priority: 8
\`\`\`

### Date ISO (YYYY-MM-DD)
\`\`\`yaml
  DateISO:
    name: DateISO
    width: 100
    stretch: false
    match: '(\\d{4}-\\d{2}-\\d{2})'
    transform: '{group:1}'
    priority: 8
\`\`\`

### Timestamp Unix
\`\`\`yaml
  Timestamp:
    name: Timestamp
    width: 110
    stretch: false
    match: '_t(\\d{10,13})'
    transform: '{group:1}'
    priority: 5
\`\`\`

### Semaine ISO (YYYY-Www)
\`\`\`yaml
  Week:
    name: Week
    width: 80
    stretch: false
    match: '(\\d{4}-W\\d{2})'
    transform: '{group:1}'
    priority: 7
\`\`\`

---

## 🎯 Métadonnées Spécifiques

### Auteur ou Créateur
\`\`\`yaml
  Author:
    name: Author
    width: 120
    stretch: false
    match: 'by_([A-Za-z0-9_]+)'
    transform: '{group:1}'
    priority: 6
\`\`\`

### Commit Hash (court - 7 caractères)
\`\`\`yaml
  Commit:
    name: Commit
    width: 90
    stretch: false
    match: '_g([a-f0-9]{7})'
    transform: '{group:2}'
    priority: 7
\`\`\`

### Nom de Branche
\`\`\`yaml
  Branch:
    name: Branch
    width: 100
    stretch: false
    match: '_branch_([A-Za-z0-9-_]+)'
    transform: '{group:2}'
    priority: 7
\`\`\`

### Tag ou Label
\`\`\`yaml
  Tag:
    name: Tag
    width: 100
    stretch: false
    match: '\\[([A-Z_]+)\\]'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Numéro de Ticket/Issue
\`\`\`yaml
  Ticket:
    name: Ticket
    width: 90
    stretch: false
    match: '(PROJ-\\d+|ISSUE-\\d+|#\\d+)'
    transform: '{group:1}'
    priority: 19
\`\`\`

### Catégorie
\`\`\`yaml
  Category:
    name: Category
    width: 100
    stretch: false
    match: 'cat_([A-Za-z0-9_]+)'
    transform: '{group:1}'
    priority: 10
\`\`\`

---

## 🔄 Configurations Avancées

### Extraction avec Séparateurs Multiples
\`\`\`yaml
  Separator:
    name: Separator
    width: 100
    stretch: false
    match: '[._-]([A-Z0-9]+)[._-]'
    transform: '{group:1}'
    priority: 12
\`\`\`

### Multiple Tags (Premier Match)
\`\`\`yaml
  MultiTag:
    name: MultiTag
    width: 100
    stretch: false
    match: '([A-Z]{2,5})_(\\d+)'
    transform: '{group:1}'
    priority: 15
\`\`\`

### Extraction Conditionnelle avec Default
\`\`\`yaml
  Optional:
    name: Optional
    width: 100
    stretch: false
    match: '_opt_([^_]+)_'
    transform: '{group:1}'
    priority: 5
    default: "Standard"
\`\`\`

### Version avec Suffixe (_V1.0.2-beta, _V01-alpha)
\`\`\`yaml
  VersionWithSuffix:
    name: VersionWithSuffix
    width: 120
    stretch: false
    match: '_V(\\d+)-?(beta|alpha|rc)?'
    transform: '{group:1}'
    priority: 20
\`\`\`

### Code Mixte (Lettres + Chiffres)
\`\`\`yaml
  Alphanumeric:
    name: Alphanumeric
    width: 100
    stretch: false
    match: '([A-Z]{2,4}\\d{3,6})'
    transform: '{group:1}'
    priority: 16
\`\`\`

### Extraction depuis la Fin (Priorité Dernière Occurrence)
\`\`\`yaml
  LastOccurrence:
    name: LastOccurrence
    width: 100
    stretch: false
    match: '.*?(TAG_[A-Z]+)'
    transform: '{group:1}'
    priority: 10
\`\`\`

---

## 📊 Combinaisons Courantes

### Configuration Complète — Fichiers de Production
\`\`\`yaml
defaults:
  title: Project Launcher
  theme: light
  extensions: [mttl OR mttx -backup, mttl, mttx]
  filters: ["", QTY_PRO, QTY_ENG]

columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100

  FileName:
    name: FileName
    width: 200
    stretch: false
    match: '([^/\\\\]+)\\.[^.]+$'
    transform: '{group:1}'
    priority: 90

  Type:
    name: Type
    width: 70
    stretch: false
    match: '(PRO|ENG|DEV|TMP|DEBUG)(?!.*(PRO|ENG|DEV|TMP|DEBUG))'
    transform: '{group:1}'
    priority: 15

  QualityLevel:
    name: QualityLevel
    width: 90
    stretch: false
    match: '(_PRO|_ENG|_DEV)'
    transform: '{group:1}'
    priority: 12

  VersionFull:
    name: VersionFull
    width: 120
    stretch: false
    match: '_V([^-]+-Rel[^\\\\/]+)'
    transform: '{group:1}'
    priority: 20

  BuildMode:
    name: BuildMode
    width: 80
    stretch: false
    match: '(Debug|Release|Optimized)'
    transform: '{group:1}'
    priority: 17
\`\`\`

### Configuration — Fichiers de Développement
\`\`\`yaml
columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100

  Project:
    name: Project
    width: 100
    stretch: false
    match: '(PROJ|DEV|PRJ)'
    transform: '{group:1}'
    priority: 25

  DeviceID:
    name: DeviceID
    width: 100
    stretch: false
    match: 'Device_([A-Z0-9]+)'
    transform: '{group:1}'
    priority: 20

  VersionNum:
    name: VersionNum
    width: 60
    stretch: false
    match: '_V(\\d+)'
    transform: '{group:1}'
    priority: 20

  Environment:
    name: Environment
    width: 90
    stretch: false
    match: '(Prod|Dev|Test|Stage)'
    transform: '{group:1}'
    priority: 16

  Build:
    name: Build
    width: 70
    stretch: false
    match: 'build(\\d+)'
    transform: '{group:1}'
    priority: 9

  Arch:
    name: Arch
    width: 60
    stretch: false
    match: '(AMD64|x86|ARM)'
    transform: '{group:1}'
    priority: 15

  Commit:
    name: Commit
    width: 90
    stretch: false
    match: '_g([a-f0-9]{7})'
    transform: '{group:2}'
    priority: 7
\`\`\`

### Configuration — Fichiers Multi-Sites
\`\`\`yaml
columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100

  Site:
    name: Site
    width: 100
    stretch: false
    match: '(SITE_A|SITE_B|SITE_C)'
    transform: '{group:1}'
    priority: 14

  Type:
    name: Type
    width: 70
    stretch: false
    match: '(PRO|ENG|DEV|TMP)'
    transform: '{group:1}'
    priority: 15

  Version:
    name: Version
    width: 100
    stretch: false
    match: '_V([^\\\\/]+)'
    transform: '{group:1}'
    priority: 20

  QualityLevel:
    name: QualityLevel
    width: 90
    stretch: false
    match: '(QTY_PRO|QTY_ENG|QTY_DEV)'
    transform: '{group:1}'
    priority: 12
\`\`\`

### Configuration Minimaliste
\`\`\`yaml
columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100

  Version:
    name: Version
    width: 100
    stretch: false
    match: '_V([^\\\\/]+)'
    transform: '{group:1}'
    priority: 20

  Type:
    name: Type
    width: 70
    stretch: false
    match: '(PRO|ENG|DEV|TMP)'
    transform: '{group:1}'
    priority: 15
\`\`\`

### Configuration — Fichiers avec Métadonnées Git
\`\`\`yaml
columns:
  File:
    name: File
    width: 60
    stretch: false
    match: '.*'
    transform: '{group:0}'
    priority: 100

  Project:
    name: Project
    width: 100
    stretch: false
    match: '(PROJ|DEV|PRJ)'
    transform: '{group:1}'
    priority: 25

  Version:
    name: Version
    width: 100
    stretch: false
    match: '_V([^\\\\/]+)'
    transform: '{group:1}'
    priority: 20

  Commit:
    name: Commit
    width: 90
    stretch: false
    match: '_g([a-f0-9]{7})'
    transform: '{group:2}'
    priority: 7

  Branch:
    name: Branch
    width: 100
    stretch: false
    match: '_branch_([A-Za-z0-9-_]+)'
    transform: '{group:2}'
    priority: 7

  Build:
    name: Build
    width: 70
    stretch: false
    match: 'build(\\d+)'
    transform: '{group:1}'
    priority: 9
\`\`\`

---

## 🛠️ Guide de Sélection

### Comment Choisir une Colonne

1. **Identifiez le motif** dans vos noms de fichiers
2. **Choisissez** la colonne correspondante dans cette bibliothèque
3. **Ajustez** \`width\` selon la longueur moyenne des valeurs
4. **Ajustez** \`priority\` si plusieurs colonnes peuvent matcher le même texte
5. **Testez** avec quelques fichiers avant déploiement

### Ordre de Priorité Recommandé

| Priorité | Type de Colonne | Exemple |
|----------|-----------------|---------|
| 100 | File (chemin/nom) | \`[COLUMN_File]\` |
| 90-80 | Identifiants uniques | \`[COLUMN_FileName]\` |
| 25-20 | Versions, Projets, Devices | \`[COLUMN_Version]\`, \`[COLUMN_Project]\` |
| 18-15 | Types, Environnements, Arch | \`[COLUMN_Type]\`, \`[COLUMN_Arch]\` |
| 14-10 | Sites, Qualité, Langue | \`[COLUMN_Site]\`, \`[COLUMN_QualityLevel]\` |
| 9-5 | Build, Date, Commit | \`[COLUMN_Build]\`, \`[COLUMN_Commit]\` |

### Astuces d'Optimisation

1. **Priorité inversée** : Utilisez \`(?!.*PATTERN)\` pour capturer la dernière occurrence
2. **Groupes de capture** : \`group = 1\` pour extraire seulement le contenu entre \`()\`
3. **Valeurs par défaut** : Ajoutez \`default = ...\` pour éviter les cellules vides
4. **Largeurs adaptées** : \`width = 60-80\` pour codes courts, \`150-300\` pour chemins

---

## 📝 Exemples de Fichiers Cibles

### Exemple 1 : Fichiers de Production
\`\`\`
QTY_PRO_Device_ABC123_MOD001A_V1.0.2-beta_Prod_x64.mttl
QTY_ENG_Device_XYZ789_MOD001B_V02-alpha_Dev_x64.mttl
\`\`\`

**Colonnes recommandées :**
- \`QualityLevel\` → \`QTY_PRO\`, \`QTY_ENG\`
- \`DeviceID\` → \`ABC123\`, \`XYZ789\`
- \`Model\` → \`MOD001A\`, \`MOD001B\`
- \`VersionFull\` → \`1.0.2-beta\`, \`02-alpha\`
- \`Environment\` → \`Prod\`, \`Dev\`
- \`Arch\` → \`x64\`

### Exemple 2 : Fichiers de Développement avec Git
\`\`\`
PROJ_Device_TEST_V03_build1234_gabc1234_branch-feature.mttl
DEV_Simulator_XY123_V04_build1235_gdef5678_branch-develop.mttl
\`\`\`

**Colonnes recommandées :**
- \`Project\` → \`PROJ\`, \`DEV\`
- \`DeviceID\` → \`TEST\`, \`XY123\`
- \`VersionNum\` → \`03\`, \`04\`
- \`Build\` → \`1234\`, \`1235\`
- \`Commit\` → \`abc1234\`, \`def5678\`
- \`Branch\` → \`feature\`, \`develop\`

### Exemple 3 : Fichiers Multi-Sites
\`\`\`
SITE_A_Program_PRO_V01.mttl
SITE_B_Program_DEV_V02.mttl
SITE_C_Program_TMP_V03.mttl
\`\`\`

**Colonnes recommandées :**
- \`Site\` → \`SITE_A\`, \`SITE_B\`, \`SITE_C\`
- \`Type\` → \`PRO\`, \`DEV\`, \`TMP\`
- \`VersionNum\` → \`01\`, \`02\`, \`03\`

---

## 🔗 Ressources Complémentaires

- [Guide d'Utilisation : Colonnes Dynamiques](./columns-guide.fr.md)
- [Guide Technique : Architecture des Colonnes](./columns-guide.en.md)
- [Guide Avancé : Expressions Régulières](./advanced/advanced-guide.en.md)

---

## 📄 Licence

Cette configuration est fournie avec ProFiles. Libre d'utilisation et de modification selon les termes de la licence du projet.
`}];export{e as default};
