文件整理器桌面版
适用于 Windows 和 Linux。在这个文件夹里运行：

    python file-organizer.py

可选依赖：

    python -m pip install -r requirements.txt

- pypinyin：中文按拼音排序
- xxhash：内容比对更快
- send2trash：删除进回收站

Linux 还需要系统里的 Tk。Fedora 用 python3-tkinter，Debian 和 Ubuntu 用 python3-tk。
若用 conda，安装带 Xft 的 Tk，否则中文会变成方框：

    conda install "tk=*=xft_*"

把 SimHei.ttf 放进 font/ 后再启动。文件名不要有空格。

不打开窗口的自测：

    python file-organizer.py --self-test
