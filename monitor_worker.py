import os
import time
from PyQt5.QtCore import QThread, pyqtSignal
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# CSV文件路径
DATA_FILE = r"C:\Users\27770\Desktop\data.csv"


class CSVFileHandler(FileSystemEventHandler):
    """
    watchdog 文件监听器
    """

    def __init__(self, worker):
        super().__init__()
        self.worker = worker

    def on_modified(self, event):

        # 统一Windows路径
        if os.path.abspath(event.src_path) == os.path.abspath(DATA_FILE):
            self.worker.read_incremental_data()


class MonitorWorker(QThread):
    """
    水位监控线程

    功能：
    1. watchdog监听CSV
    2. 增量读取新增数据
    3. DataSignal跨线程发送
    4. PermissionError指数退避重试
    """

    # 时间、水位、状态码
    DataSignal = pyqtSignal(str, float, int)

    def __init__(self, file_path):
        super().__init__()

        self._file_path = file_path

        # 增量读取偏移量
        self._last_offset = 0

        self._is_running = True

        self._observer = None

    def run(self):
        """
        QThread主线程
        """

        try:

            # 初始化偏移量
            if os.path.exists(self._file_path):

                with open(
                    self._file_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    file.seek(0, os.SEEK_END)

                    self._last_offset = file.tell()

            # 创建watchdog监听
            event_handler = CSVFileHandler(self)

            self._observer = Observer()

            watch_dir = os.path.dirname(
                os.path.abspath(self._file_path)
            )

            self._observer.schedule(
                event_handler,
                path=watch_dir,
                recursive=False
            )

            self._observer.start()

            print("开始监听 data.csv ...")

            while self._is_running:
                time.sleep(0.2)

        except Exception as e:

            print(f"[运行异常] {e}")

        finally:

            if self._observer:
                self._observer.stop()
                self._observer.join()

    def read_incremental_data(self):
        """
        增量读取核心逻辑

        功能：
        1. seek()增量读取
        2. PermissionError重试
        3. 指数退避机制
        """

        # 指数退避等待时间
        retry_delays = [0.05, 0.1, 0.2]

        for attempt, delay in enumerate(retry_delays, start=1):

            try:

                with open(
                    self._file_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    # 跳转到上次读取位置
                    file.seek(self._last_offset)

                    # 仅读取新增内容
                    new_lines = file.readlines()

                    # 更新偏移量
                    self._last_offset = file.tell()

                # 数据解析
                for line in new_lines:

                    line = line.strip()

                    if not line:
                        continue

                    try:

                        parts = line.split(",")

                        if len(parts) < 2:
                            continue

                        timestamp = parts[0].strip()

                        level = float(parts[1].strip())

                        # 状态码
                        status = self.check_alert_status(level)

                        # 跨线程发送
                        self.DataSignal.emit(
                            timestamp,
                            level,
                            status
                        )

                    except ValueError:

                        print(
                            f"[数据格式错误] {line}"
                        )

                # 成功读取
                return

            except PermissionError:

                print(
                    f"[文件被占用] "
                    f"第{attempt}次重试..."
                )

                # 等待后重试
                time.sleep(delay)

            except Exception as e:

                print(f"[读取异常] {e}")

                return

        # 三次失败后报错
        print(
            "[严重错误] CSV文件持续被占用，读取失败"
        )

    def check_alert_status(self, level):
        """
        水位状态判断

        0 -> 正常
        1 -> 预警
        2 -> 报警
        """

        WARNING_LEVEL = 40
        DANGER_LEVEL = 45.0

        if level >= DANGER_LEVEL:
            return 2

        elif level >= WARNING_LEVEL:
            return 1

        return 0

    def stop(self):
        """
        安全停止线程
        """

        self._is_running = False

        if self._observer:
            self._observer.stop()
            self._observer.join()

        self.quit()
        self.wait()


# ==========================
# 测试入口
# ==========================
if __name__ == "__main__":

    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)

    worker = MonitorWorker(DATA_FILE)

    # 接收跨线程信号
    worker.DataSignal.connect(
        lambda t, l, s:
        print(
            f"时间:{t} "
            f"水位:{l} "
            f"状态:{s}"
        )
    )

    worker.start()

    sys.exit(app.exec_())