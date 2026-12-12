"""Regression checks for lead-time generalization and misleading quantities."""
import csv
from pathlib import Path

import pytest

from app.ml import PriorityClassifier
from app.text_features import prepare_order_text
from scripts.build_dataset import build_rows


@pytest.fixture(scope="module")
def classifier():
    return PriorityClassifier()


@pytest.mark.parametrize("time, expected", [
    ("18 giờ", "High"), ("45 phút", "High"), ("24 giờ", "High"),
    ("2 ngày", "Medium"), ("6 ngày", "Medium"), ("7 ngày", "Medium"),
    ("8 ngày", "Low"), ("100 ngày", "Low"), ("137 ngày", "Low"),
    ("999 ngày", "Low"), ("một trăm ngày", "Low"), ("4 tháng", "Low"),
    ("8 tuần", "Low"), ("1,5 tháng", "Low"), ("một năm", "Low"),
])
def test_delivery_times_generalize(classifier, time, expected):
    for template in ["Nhận hàng sau {}", "Tôi muốn nhận hàng trong {}", "{} nữa nhận hàng"]:
        assert classifier.predict(template.format(time))["priority"] == expected


@pytest.mark.parametrize("text, expected", [
    ("nhận hàng trong 100 ngày nữa thì sao", "Low"),
    ("nhan hang sau 137 ngay", "Low"),
    ("Không cần giao gấp, tháng sau mới dùng", "Low"),
    ("Đã trễ 100 ngày, cần hỗ trợ ngay", "High"),
    ("Nhận sau 100 ngày nhưng cần xác nhận đơn ngay hôm nay", "High"),
    ("Mua 100 cuốn vở giao theo lịch tiêu chuẩn", "Medium"),
    ("Bảo hành 100 ngày, giao theo tiến độ thông thường", "Medium"),
    ("Cần 100 hộp thuốc giao hỏa tốc ngay hôm nay", "High"),
])
def test_context_matters(classifier, text, expected):
    assert classifier.predict(text)["priority"] == expected


def test_preprocessing_scopes_relative_durations():
    assert prepare_order_text("Nhận sau một trăm ngày") == prepare_order_text("Nhan sau 137 ngay")
    for text in ["Đặt 100 sản phẩm", "Bảo hành 100 ngày", "Đã chờ 100 ngày",
                 "Trễ 100 ngày", "Hạn sử dụng còn 100 ngày"]:
        # Historical delays, quantities and shelf life without relative wording
        # must not turn into future-delivery features.
        assert "deadline_" not in prepare_order_text(text)


def test_dataset_reproducible_and_holdout_separate():
    rows = build_rows()
    path = Path(__file__).resolve().parent.parent / "data" / "orders.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        saved = list(csv.reader(stream))[1:]
    assert saved == [list(row) for row in rows]
    # Raw normalized sentences are disjoint; bucket features may intentionally
    # coincide so unseen durations share the same learned representation.
    from app.text_features import fold_text
    raw_train = {fold_text(text) for text, _, split in rows if split == "train"}
    raw_test = {fold_text(text) for text, _, split in rows if split == "test"}
    assert not raw_train & raw_test
