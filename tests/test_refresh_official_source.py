import inspect
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh_official_source as refresh


def valid_csv():
    columns = [
        "考試年度", "考試代碼", "考試名稱", "等級分類", "類科代碼",
        "類科組別", "節次", "科目全名", "試題型態", "試題網址",
        "測驗式試題答案網址",
    ]
    rows = []
    for year in range(101, 116):
        rows.append(
            f"{year},x,exam,level,1,group,1,subject,測驗題,q-url,a-url"
        )
    return (",".join(columns) + "\n" + "\n".join(rows) + "\n").encode("utf-8")


class RefreshOfficialSourceTests(unittest.TestCase):
    def test_validates_all_required_years(self):
        count, eligible, years = refresh.validate_csv(valid_csv())
        self.assertEqual(count, 15)
        self.assertEqual(eligible, 15)
        self.assertEqual(len(years), 15)

    def test_retries_then_succeeds(self):
        calls = []
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return valid_csv()

        def opener(*args, **kwargs):
            calls.append(1)
            if len(calls) < 3:
                raise OSError("network unavailable")
            return Response()

        result = refresh.download_with_retries(
            opener, retries=3, sleep=lambda _: None
        )
        self.assertEqual(result, valid_csv())
        self.assertEqual(len(calls), 3)

    def test_committed_snapshot_is_used_when_refresh_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ExamQandA_Csv.csv"
            snapshot = valid_csv()
            output.write_bytes(snapshot)
            with patch.object(
                refresh, "download_with_retries", side_effect=OSError("offline")
            ):
                with patch("sys.argv", ["refresh_official_source.py", "--output", str(output)]):
                    self.assertEqual(refresh.main(), 0)
            self.assertEqual(output.read_bytes(), snapshot)

    def test_invalid_snapshot_stops_instead_of_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ExamQandA_Csv.csv"
            output.write_text("bad,csv\n", encoding="utf-8")
            original = output.read_bytes()
            with patch.object(
                refresh, "download_with_retries", side_effect=OSError("offline")
            ):
                with patch("sys.argv", ["refresh_official_source.py", "--output", str(output)]):
                    with self.assertRaises(RuntimeError):
                        refresh.main()
            self.assertEqual(output.read_bytes(), original)


    def test_default_refresh_attempts_are_bounded(self):
        parameters = inspect.signature(refresh.download_with_retries).parameters
        self.assertEqual(parameters["retries"].default, 2)
        self.assertEqual(parameters["timeout"].default, 30)

    def test_cli_uses_bounded_refresh_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ExamQandA_Csv.csv"
            with patch.object(refresh, "download_with_retries", return_value=valid_csv()) as download:
                with patch("sys.argv", ["refresh_official_source.py", "--output", str(output)]):
                    self.assertEqual(refresh.main(), 0)
            self.assertEqual(download.call_args.kwargs["retries"], 2)
            self.assertEqual(download.call_args.kwargs["timeout"], 30)


    def test_snapshot_only_validates_committed_inventory_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ExamQandA_Csv.csv"
            snapshot = valid_csv()
            output.write_bytes(snapshot)
            with patch.object(refresh, "download_with_retries") as download:
                with patch("sys.argv", [
                    "refresh_official_source.py", "--output", str(output), "--snapshot-only"
                ]):
                    self.assertEqual(refresh.main(), 0)
                download.assert_not_called()
            self.assertEqual(output.read_bytes(), snapshot)


if __name__ == "__main__":
    unittest.main()
