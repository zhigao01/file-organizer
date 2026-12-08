文件整理器桌面版
适用于 Windows 和 Linux。解压后，在这个文件夹里运行：

    python file-organizer.py

可选依赖：

    python -m pip install -r requirements.txt

Linux 还需要系统里的 Tk。Fedora 用 python3-tkinter，Debian 和 Ubuntu 用 python3-tk。

界面只用本目录 font 文件夹里的字体，不读取系统中文字体。把 SimHei.ttf 放进 font/ 后再启动。

检查逻辑、不打开窗口：

    python file-organizer.py --self-test
