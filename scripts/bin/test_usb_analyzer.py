import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import usb_analyzer


class TestUSBAnalyzer(unittest.TestCase):

    def test_discover_usb_devices(self):
        mock_data = {
            "blockdevices": [
                {
                    "name": "sda",
                    "tran": "sata",
                    "children": [{"name": "sda1", "tran": None, "fstype": "ext4", "size": 500 * usb_analyzer.GiB}],
                },
                {
                    "name": "sdb",
                    "tran": "usb",
                    "vendor": "SanDisk ",
                    "model": "Ultra Fit",
                    "pttype": "gpt",
                    "rota": False,
                    "children": [
                        {
                            "name": "sdb1",
                            "tran": None,
                            "mountpoint": "/run/media/user/USBSTICK",
                            "fstype": "vfat",
                            "fsver": "FAT32",
                            "label": "USBSTICK",
                            "size": 32 * usb_analyzer.GiB,
                            "ro": False,
                            "rm": True,
                        }
                    ],
                },
            ]
        }

        devices = usb_analyzer.discover_usb_devices(mock_data, enrich_live=False)
        self.assertEqual(len(devices), 1)
        dev = devices[0]
        self.assertEqual(dev["name"], "sdb1")
        self.assertEqual(dev["parent_disk"], "sdb")
        self.assertEqual(dev["vendor"], "SanDisk")
        self.assertEqual(dev["model"], "Ultra Fit")
        self.assertEqual(dev["fstype"], "vfat")
        self.assertEqual(dev["fsver"], "FAT32")
        self.assertEqual(dev["pttype"], "gpt")

        all_devs = usb_analyzer.discover_usb_devices(mock_data, include_all=True, enrich_live=False)
        self.assertEqual({d["name"] for d in all_devs}, {"sda1", "sdb1"})

    def test_filesystem_limits_and_alerts(self):
        # FAT32 on a 32 GiB drive with 20 GiB free -> capped at 4 GiB - 1 B!
        fat32 = usb_analyzer.resolve_filesystem_info("vfat", fsver="FAT32", part_size=32 * usb_analyzer.GiB, free_bytes=20 * usb_analyzer.GiB)
        self.assertEqual(fat32["name"], "FAT32")
        self.assertEqual(fat32["max_file_bytes"], 4 * usb_analyzer.GiB - 1)
        self.assertTrue(fat32["restricted"])
        self.assertTrue(fat32["limited_by_fs"])
        self.assertEqual(fat32["effective_max_file_bytes"], 4 * usb_analyzer.GiB - 1)

        # FAT16 detection
        fat16 = usb_analyzer.resolve_filesystem_info("vfat", fsver="FAT16", part_size=2 * usb_analyzer.GiB)
        self.assertEqual(fat16["name"], "FAT16")
        self.assertEqual(fat16["max_file_bytes"], 2 * usb_analyzer.GiB - 1)

        # exFAT on 64 GiB drive with 12 GiB free -> unlimited FS, effective limited only by free space
        exfat = usb_analyzer.resolve_filesystem_info("exfat", part_size=64 * usb_analyzer.GiB, free_bytes=12 * usb_analyzer.GiB)
        self.assertEqual(exfat["name"], "exFAT")
        self.assertFalse(exfat["restricted"])
        self.assertFalse(exfat["limited_by_fs"])
        self.assertEqual(exfat["effective_max_file_bytes"], 12 * usb_analyzer.GiB)

        # Btrfs / ext4 / NTFS / F2FS
        self.assertEqual(usb_analyzer.resolve_filesystem_info("ext4")["max_file_bytes"], 16 * usb_analyzer.TiB)
        self.assertEqual(usb_analyzer.resolve_filesystem_info("btrfs")["max_file_bytes"], 16 * usb_analyzer.EiB - 1)
        self.assertEqual(usb_analyzer.resolve_filesystem_info("ntfs3")["name"], "NTFS")
        self.assertEqual(usb_analyzer.resolve_filesystem_info("f2fs")["name"], "F2FS")

        # USB 2.0 bottleneck detection
        self.assertIsNotNone(usb_analyzer.detect_usb_bottleneck({"usb_version": "3.20", "usb_speed_mbps": "480"}))
        self.assertIsNone(usb_analyzer.detect_usb_bottleneck({"usb_version": "3.20", "usb_speed_mbps": "5000"}))

        # Alerts include FAT32 4 GiB warning
        alerts = usb_analyzer.build_device_alerts(
            {"size": 32 * usb_analyzer.GiB, "ro": False, "usb_info": {"usb_version": "3.00", "usb_speed_mbps": "480"}},
            fat32,
            None,
            {"total": 32 * usb_analyzer.GiB, "used": 12 * usb_analyzer.GiB, "free": 20 * usb_analyzer.GiB},
            None,
        )
        msgs = " ".join(m for _, m in alerts)
        self.assertIn("4 GiB - 1 B", msgs)
        self.assertIn("480 Mbps", msgs)

    def test_analyze_directory_integration(self):
        test_dir = tempfile.mkdtemp()
        try:
            Path(test_dir, "script.py").write_bytes(b"a" * 500)
            Path(test_dir, "app.js").write_bytes(b"b" * 1000)
            Path(test_dir, "photo.jpg").write_bytes(b"c" * 2048)
            Path(test_dir, "empty.txt").touch()
            sub = Path(test_dir, "sub")
            sub.mkdir()
            Path(sub, "dup1.bin").write_bytes(b"X" * 4096)
            Path(sub, "dup2.bin").write_bytes(b"X" * 4096)
            trash = Path(test_dir, ".Trash-1000")
            trash.mkdir()
            Path(trash, "old.dat").write_bytes(b"T" * 1024)

            stats = usb_analyzer.analyze_directory(
                test_dir,
                top_n=5,
                find_dupes=True,
                min_dupe_bytes=1024,
                cluster_size=4096,
                quiet=True,
            )

            self.assertEqual(stats["file_count"], 7)
            self.assertEqual(stats["empty_file_count"], 1)
            self.assertEqual(stats["skipped_count"], 0)
            self.assertEqual(stats["categories"]["Python"]["count"], 1)
            self.assertEqual(stats["categories"]["JavaScript"]["count"], 1)
            self.assertEqual(stats["categories"]["Image"]["count"], 1)
            self.assertEqual(stats["trash_files"], 1)
            self.assertEqual(stats["trash_bytes"], 1024)
            self.assertGreater(stats["slack_bytes"], 0)
            self.assertEqual(stats["duplicates"]["total_groups"], 1)
            self.assertEqual(stats["duplicates"]["reclaimable_bytes"], 4096)
            self.assertEqual(len(stats["largest_files"]), 5)
        finally:
            shutil.rmtree(test_dir)


if __name__ == "__main__":
    unittest.main()
