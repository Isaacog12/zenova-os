import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
REPORT = load("zenova_perf_report", "scripts/zenova-performance-report.py")
BENCH = load("zenova_launch_bench", "scripts/zenova-app-launch-bench.py")

class PerformanceToolsTests(unittest.TestCase):
    def test_memory_parser(self):
        original = REPORT.read
        try:
            REPORT.read = lambda path: "MemTotal: 8192000 kB\nMemAvailable: 4096000 kB" if path == "/proc/meminfo" else ""
            parsed = REPORT.meminfo()
            self.assertEqual(parsed["MemTotal"], 8192000)
            self.assertEqual(parsed["MemAvailable"], 4096000)
        finally:
            REPORT.read = original

    def test_report_has_memory_boot_thermal_and_zram_metrics(self):
        report = REPORT.build_report()
        for section in ("[BOOT TIME]", "[MEMORY]", "[SLOWEST SYSTEMD UNITS]",
                        "[ACTIVE SERVICES]", "[CPU FREQUENCY POLICIES]",
                        "[THERMAL ZONES]", "[ZRAM DEVICES]"):
            self.assertIn(section, report)
        self.assertIn("not a controlled benchmark", report)

    def test_installed_performance_reporter_matches_source(self):
        installed = ROOT / "config/includes.chroot/usr/lib/zenova/zenova-performance-report.py"
        self.assertEqual(
            REPORT.__file__ and pathlib.Path(REPORT.__file__).read_text(),
            installed.read_text()
        )

    def test_launch_benchmark(self):
        samples = BENCH.measure(["/bin/true"], 2, 0)
        self.assertEqual(len(samples), 2)
        self.assertTrue(all(x >= 0 for x in samples))

if __name__ == "__main__": unittest.main()
