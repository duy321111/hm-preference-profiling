"""Tạo SparkSession dùng chung cho notebook và script."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession


def _fix_java_home() -> None:
    """Nếu JAVA_HOME trỏ tới thư mục không tồn tại (biến cũ còn sót), tìm JDK đã cài để thay.

    Thứ tự: JAVA_HOME hiện tại → JAVA_HOME trong registry (Windows) → các thư mục JDK phổ biến.
    """
    def valid(p: str | None) -> bool:
        return bool(p) and Path(p, "bin", "java.exe" if os.name == "nt" else "java").exists()

    if valid(os.environ.get("JAVA_HOME")):
        return

    candidates: list[str] = []
    if os.name == "nt":
        import winreg

        for root, key in [
            (winreg.HKEY_CURRENT_USER, r"Environment"),
            (winreg.HKEY_LOCAL_MACHINE,
             r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        ]:
            try:
                with winreg.OpenKey(root, key) as k:
                    candidates.append(winreg.QueryValueEx(k, "JAVA_HOME")[0])
            except OSError:
                pass
        for base in [r"C:\Program Files\Eclipse Adoptium", r"C:\Program Files\Java",
                     r"C:\Program Files\Microsoft"]:
            if Path(base).is_dir():
                candidates += sorted((str(p) for p in Path(base).glob("jdk-*")), reverse=True)

    for c in candidates:
        if valid(c):
            os.environ["JAVA_HOME"] = c.rstrip("\\/")
            os.environ["PATH"] = str(Path(c, "bin")) + os.pathsep + os.environ.get("PATH", "")
            return
    raise RuntimeError(
        f"Không tìm thấy Java hợp lệ (JAVA_HOME={os.environ.get('JAVA_HOME')!r}). "
        "Cài JDK 17/21 và đặt JAVA_HOME"
    )


def get_spark(app_name: str = "hm", master: str = "local[*]",
              driver_memory: str = "2g") -> SparkSession:
    """Trả về SparkSession (tạo mới nếu chưa có).

    Đặt PYSPARK_PYTHON để worker dùng cùng interpreter với driver, tránh lỗi
    "Python worker failed to connect back" trên Windows.
    """
    _fix_java_home()
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    spark = (
        SparkSession.builder.appName(app_name)
        .master(master)
        .config("spark.driver.memory", driver_memory)
        .config("spark.sql.shuffle.partitions", "8")  # local: ít partition cho nhanh
        .config("spark.sql.session.timeZone", "Asia/Ho_Chi_Minh")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


if __name__ == "__main__":
    spark = get_spark("smoke-test")
    print(f"Spark version: {spark.version}")
    spark.createDataFrame(
        [("Vinhomes", "Bất động sản"), ("VinFast", "Xe điện"), ("Vinpearl", "Du lịch")],
        ["company", "sector"],
    ).show()
    spark.stop()
