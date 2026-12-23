# 红石乐匣 · Redstone Music Studio

在 Windows 上将 MIDI、MP3 或 WAV 转换为 **Minecraft Java 26.1.2** 原版音符盒投影。生成过程在本地运行。可选原木、石英或深板岩控制室，以及整曲循环电路。

## 快速开始

1. 下载 [Releases](https://github.com/Azzdqe999/RedstoneMusicStudio/releases) 中的源码包，解压到可写目录，建议使用较短路径。请勿直接在压缩包中启动。
2. 准备 Windows x64、[Python 3.12 x64](https://www.python.org/downloads/windows/)（含 py 启动器）、[JDK 25](https://adoptium.net/)、[Node.js 24](https://nodejs.org/) 和 [FFmpeg](https://ffmpeg.org/download.html)。使用自己的 Minecraft Java 26.1.2，先启动一次客户端以下载资源和依赖。
3. 双击 `setup.cmd` 创建本地虚拟环境并安装 NumPy 和 PySide6。以后直接运行 `start.cmd`。首次启动可选择是否下载 [Tuff v1.0.0](https://github.com/Melationin/Tuff-DDA-Renderer/releases/tag/v1.0.0) 渲染器，程序校验下载文件的 SHA-256。
4. 未自动检测到环境时，按提示选择游戏客户端 JAR、JDK 中的 javac.exe、node.exe、ffmpeg.exe。更换路径时运行 `start.cmd --configure`。如果先前跳过 Tuff，可删除本机的 `var/skip-renderer` 再次启动。

### 游戏目录

使用标准的 `.minecraft/versions/版本名/版本名.jar` 和同名 JSON。要求实例根目录含 `assets/indexes/30.json`、已下载的音色、语言资源和 `libraries`。依赖继承其他版本的启动器配置可能缺库。已在 26.1.2 Fabric 实例验证。生成的红石结构本身不需要模组，投影加载需要兼容的工具。

## 使用

- 拖入一个文件，确认作品名、控制室风格与是否重复。选择「生成并验证投影」或单独导出 MIDI 与试听。
- 生成器使用本机游戏的测试服务器执行两轮按键验证。选择重复时还会验证自动续播。按中央按钮播放，循环拉杆抬起开启、扳下本轮结束后停止。
- 在作品历史中加载已生成的结果。三维预览支持旋转、缩放、分层和 PNG 导出；生存清单支持备料勾选和 CSV 导出。清单统计直接放置物品，不拆解配方。
- `exports/` 保存本机作品，`var/` 保存环境路径、用户设置和日志。提交问题时请移除个人路径和媒体文件。

## 限制

混音音频的自动转谱可能产生误差，推荐优先使用 MIDI。公开版使用通用转谱，不附带任何歌曲或指定曲目的专用乐谱。投影单边最长 50 格，部分高密度或过长作品可能无法布局。验证针对服务端音符事件，试听为离线渲染。请在游戏中确认实际听感。

此仓库不包含 Minecraft 客户端、游戏素材、商业歌曲或第三方可执行文件。Tuff 通过独立命令行调用，使用 CPU 后端。第三方软件的授权及使用条件请参见各自项目。