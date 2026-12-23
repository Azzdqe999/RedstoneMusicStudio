# 红石乐匣 · Redstone Music Studio

在 Windows 上将 MIDI、MP3 或 WAV 转换为 **Minecraft Java 26.1.2** 原版音符盒投影。生成过程在本地运行。可选原木、石英或深板岩控制室，以及整曲循环电路。

## 快速开始 · Windows x64

1. 用自己的 Minecraft Java 26.1.2 启动一次游戏，确认资源已下载。
2. 在 [Releases](https://github.com/Azzdqe999/RedstoneMusicStudio/releases/latest) 下载 Windows ZIP，完整解压到较短的可写目录。
3. 双击 **start.cmd**。第一次联网准备约 500 MB 依赖，请等窗口完成，建议预留 2 GB 空间。之后可以离线启动。

不需要管理员权限或手动安装 Python、Java、Node.js、FFmpeg。依赖只写入本目录，版本和 SHA-256 记录在 [packages.json](packages.json)。首次启动连接 Python.org、PyPI 文件服务、Node.js 及 Adoptium GitHub Releases。安装失败时检查网络，再次双击 start.cmd 即可重试。删除 runtime 目录可重建环境。

如未自动识别游戏，选择 .minecraft 或版本目录。更换游戏时，在解压目录运行 `start.cmd --configure`。环境准备完毕后，整个文件夹可在自己的 Windows x64 电脑之间复制，记得避免复制不需要的作品及个人设置。

### 游戏目录

使用标准的 `.minecraft/versions/版本名/版本名.jar` 和同名 JSON。要求实例根目录含 `assets/indexes/30.json`、已下载的音色、语言资源和 `libraries`。依赖继承其他版本的启动器配置可能缺库。已在 26.1.2 Fabric 实例验证。生成的红石结构本身不需要模组，投影加载需要兼容的工具。

## 使用

- 拖入一个文件，确认作品名、控制室风格与是否重复。选择「生成并验证投影」或单独导出 MIDI 与试听。
- 生成器使用本机游戏的测试服务器执行两轮按键验证。选择重复时还会验证自动续播。按中央按钮播放，循环拉杆抬起开启、扳下本轮结束后停止。
- 在作品历史中加载已生成的结果。三维预览支持旋转、缩放、分层和 PNG 导出；生存清单支持备料勾选和 CSV 导出。清单统计直接放置物品，不拆解配方。
- `exports/` 保存本机作品，`var/` 保存环境路径、用户设置和日志。提交问题时请移除个人路径和媒体文件。

## 限制

混音音频的自动转谱可能产生误差，推荐优先使用 MIDI。公开版使用通用转谱，不附带任何歌曲或指定曲目的专用乐谱。投影单边最长 50 格，部分高密度或过长作品可能无法布局。验证针对服务端音符事件，试听为离线渲染。请在游戏中确认实际听感。

此仓库不含游戏客户端、游戏素材、歌曲或预装的第三方二进制文件。三维预览由 Qt 直接读取投影绘制，以简化方块表现结构和线路，材质与非完整方块形状不等同于游戏实景。无需外部渲染器。

运行环境来自 [Python](https://www.python.org/)、[NumPy](https://numpy.org/)、[Qt for Python](https://www.qt.io/qt-for-python)、[Node.js](https://nodejs.org/)、[Eclipse Temurin](https://adoptium.net/) 和 [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)。使用和分发第三方组件请遵循各自许可证。
